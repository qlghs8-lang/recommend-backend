package com.example.recommend.chat.service;

import com.example.recommend.chat.config.AiProperties;
import jakarta.annotation.PreDestroy;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;
import java.io.IOException;
import java.util.LinkedHashSet;
import static com.example.recommend.chat.service.ChatDiagnostics.Signal.*;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Single-instance, no queued generation. Never exposes unvalidated provider output. */
@Service
public class ConversationStreams {
    private record Key(long user, long room, UUID request) { }
    public record CancelResult(boolean cancelled) { }
    private final ConversationService service;
    private final ChatHistoryStore history;
    private final AiProperties properties;
    private final ConcurrentMap<Key, Session> active = new ConcurrentHashMap<>();
    // Single-instance replay window. Keep identifiers only, even if completed delivery fails.
    private static final int REPLAY_WINDOW = 4096;
    private final LinkedHashSet<Key> committed = new LinkedHashSet<>();

    private synchronized void rememberCommit(Key key) {
        committed.add(key);
        if (committed.size() > REPLAY_WINDOW) committed.remove(committed.iterator().next());
    }
    private final ThreadPoolExecutor workers;
    private final ScheduledExecutorService timer;

    public ConversationStreams(ConversationService service, ChatHistoryStore history, AiProperties properties) {
        this.service = service; this.history = history; this.properties = properties;
        workers = new ThreadPoolExecutor(properties.getMaxConcurrent(), properties.getMaxConcurrent(),
                30, TimeUnit.SECONDS, new SynchronousQueue<>(), task -> daemon(task, "chat-stream"));
        workers.allowCoreThreadTimeOut(true);
        timer = Executors.newSingleThreadScheduledExecutor(task -> daemon(task, "chat-stream-heartbeat"));
    }
    private static Thread daemon(Runnable task, String name) {
        var thread = new Thread(task, name); thread.setDaemon(true); return thread;
    }
    private static UUID requestId(String value) {
        if (value == null || !value.matches("[a-fA-F0-9]{8}(-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}"))
            throw new IllegalArgumentException("Invalid request ID");
        return UUID.fromString(value);
    }

    public synchronized SseEmitter start(long user, long room, String id, String message) {
        var key = new Key(user, room, requestId(id));
        var diagnostics = new ChatDiagnostics.Stream(key.request);
        var prepared = service.prepare(user, room, message); // Auth/ownership/input before SSE headers.
        if (committed.contains(key)) throw ChatException.conflict();
        if (active.size() >= properties.getMaxConcurrent()
                || active.keySet().stream().anyMatch(k -> k.user == user && k.room == room)) throw ChatException.busy();
        var session = new Session(key, diagnostics);
        active.put(key, session);
        try { workers.execute(() -> session.run(prepared)); }
        catch (RejectedExecutionException error) { active.remove(key, session); throw ChatException.busy(); }
        return session.emitter;
    }

    public CancelResult cancel(long user, long room, String id) {
        var key = new Key(user, room, requestId(id));
        history.history(user, room, null); // Same 404 for missing and foreign rooms/requests.
        var session = active.get(key);
        if (session == null) throw ChatException.notFound();
        session.diagnostics.mark(DELETE_RECEIVED);
        boolean cancelled = session.control.cancel();
        if (cancelled) session.finish("cancelled", Map.of("code", "CHAT_CANCELLED"));
        return new CancelResult(cancelled);
    }

    SseEmitter newEmitter() { return new SseEmitter((properties.getTimeoutSeconds() + 5L) * 1000); }

    private final class Session {
        final Key key;
        final SseEmitter emitter = newEmitter();
        final ChatDiagnostics.Stream diagnostics;
        final AtomicBoolean ended = new AtomicBoolean();
        volatile ChatException cancellationError;
        final ChatTurnControl control;
        Session(Key key, ChatDiagnostics.Stream diagnostics) {
            this.diagnostics = diagnostics;
            diagnostics.mark(ACCEPTED);
            control = new ChatTurnControl(() -> send("progress", Map.of("stage", "saving")), diagnostics);
            this.key = key;
            emitter.onCompletion(this::disconnect);
            emitter.onError(error -> disconnect());
            emitter.onTimeout(() -> timeout(ChatDiagnostics.Signal.EMITTER_TIMEOUT));
        }
        void disconnect() {
            if (!ended.getAndSet(true)) diagnostics.mark(DISCONNECTED);
            control.cancel();
        }
        void timeout(ChatDiagnostics.Signal source) {
            if (!ended.get()) diagnostics.mark(source);
            cancellationError = ChatException.timeout();
            if (control.cancel()) finish("error", failure(cancellationError));
        }
        void send(String event, Object data) {
            if (ended.get()) throw new CancellationException();
            try { emitter.send(SseEmitter.event().name(event).data(data, MediaType.APPLICATION_JSON)); }
            catch (IOException | IllegalStateException error) { disconnect(); throw new CancellationException(); }
        }
        void finish(String event, Object data) {
            boolean completed = "completed".equals(event);
            if (!ended.compareAndSet(false, true)) {
                if (completed) diagnostics.mark(COMPLETED_SKIPPED);
                return;
            }
            boolean sent = false;
            try {
                emitter.send(SseEmitter.event().name(event).data(data, MediaType.APPLICATION_JSON));
                emitter.complete();
                sent = true;
            } catch (IOException | IllegalStateException error) { control.cancel(); }
            finally {
                if (completed) diagnostics.mark(sent ? COMPLETED_SENT : COMPLETED_FAILED);
                else if (!sent) diagnostics.mark(TERMINAL_FAILED);
            }
        }
        void run(ConversationService.Prepared prepared) {
            ScheduledFuture<?> heartbeat = null;
            try {
                control.attach();
                send("started", Map.of("requestId", key.request.toString()));
                diagnostics.mark(STARTED_SENT);
                send("progress", Map.of("stage", "generating"));
                long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(properties.getTimeoutSeconds());
                heartbeat = timer.scheduleAtFixedRate(() -> {
                    if (ended.get()) return;
                    if (System.nanoTime() >= deadline) {
                        timeout(SERVER_DEADLINE);
                    } else try { send("heartbeat", Map.of()); } catch (CancellationException ignored) { }
                }, 1, 1, TimeUnit.SECONDS);
                var turn = service.replyPrepared(key.user, key.room, prepared, control);
                rememberCommit(key);
                finish("completed", turn);
            } catch (CancellationException error) {
                var reason = cancellationError;
                if (reason == null) finish("cancelled", Map.of("code", "CHAT_CANCELLED"));
                else finish("error", failure(reason));
            } catch (ChatException error) {
                if ("AI_TIMEOUT".equals(error.code())) diagnostics.mark(AI_TIMEOUT);
                finish("error", failure(error));
            } catch (RuntimeException error) {
                // Never send persistence exceptions, upstream bodies or private request data.
                finish("error", Map.of("status", 500, "code", "CHAT_STORAGE_ERROR"));
            } finally {
                if (heartbeat != null) heartbeat.cancel(false);
                control.detach(); active.remove(key, this); Thread.interrupted();
            }
        }
    }
    private static Map<String, Object> failure(ChatException error) {
        return Map.of("status", error.status(), "code", error.code());
    }
    @PreDestroy public void close() {
        active.values().forEach(session -> { session.control.cancel(); session.emitter.complete(); });
        workers.shutdownNow(); timer.shutdownNow();
    }
}
