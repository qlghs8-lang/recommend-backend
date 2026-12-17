package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.tmdb.TmdbHttpClient;
import io.micrometer.observation.*;
import org.slf4j.LoggerFactory;
import tools.jackson.databind.json.JsonMapper;
import java.util.*;
import java.util.concurrent.CancellationException;
import java.util.function.Supplier;

/** Local, bounded diagnostics. Never accepts request text, identities, tool arguments or exceptions as tags. */
public final class ChatDiagnostics {
    public enum Stage { LIMIT, CLASSIFY, PLAN_VALIDATION, REFERENCES, RETRIEVAL, DETAIL, SELECTION, GROUNDING,
        RENDER, TMDB, WEB, FINAL_VALIDATION, PERSIST, MODEL, TOOL }
    public enum Reason { NONE, NO_CANDIDATES, NO_SELECTION, WORK_TARGET, CONDITION_CLARIFICATION,
        TV_DURATION_UNIT, TITLE_BOUNDARY, QUALITATIVE_COMPARISON, LATEST_DISCOVERY, REQUEST_LIMIT, REQUEST_GOAL,
        UNSUPPORTED, OUT_OF_SCOPE, DENIED, DETAIL_NOT_FOUND, DETAIL_TITLE_MISSING, DETAIL_MEDIA_MISMATCH,
        DETAIL_YEAR_MISMATCH, DETAIL_FILTER_CONFLICT, AMBIGUOUS_WORK }
    public enum Tool { SEARCH_CATALOG, GET_CONTENT, GET_MY_INTERACTIONS, UNKNOWN, TMDB_METADATA, TMDB_TRENDING, TMDB_TITLE, TMDB_DISCOVERY, TMDB_EXTERNAL, TMDB_COLLECTION, WEB }
    public enum Failure { NONE, AI_BUSY, AI_TIMEOUT, AI_UNAVAILABLE, AI_INVALID_RESPONSE, CHAT_CHANGED,
        CHAT_ROOM_NOT_FOUND, CHAT_LIMIT, CANCELLED, INTERNAL_ERROR }
    public record Event(Stage stage, String kind, long elapsedMicros, Failure failure) { }
    public record ToolEvent(Tool tool, String status, Boolean cacheHit) { }
    public record Summary(int version, String trace, String outcome, Failure failure, Stage failedStage, Failure firstFailure, Stage firstFailureStage,
        long elapsedMicros, List<ChatIntent.Route> routes, List<Reason> reasons, int retrievals, int queryGroups,
        int queryTerms, int candidates, int selected, int providerAttempts, int usageReports, long inputTokens,
        long outputTokens, String tokenUsage, List<ToolEvent> tools, List<Event> stages, int droppedEvents) { }
    private static final int MAX_EVENTS = 96;
    private static final ThreadLocal<Turn> CURRENT = new ThreadLocal<>();
    private static final org.slf4j.Logger LOG = LoggerFactory.getLogger(ChatDiagnostics.class);
    private static final JsonMapper JSON = JsonMapper.builder().build();
    // Reuse the existing transitive Micrometer API, without installing exporters or changing Boot dependencies.
    private static final ObservationRegistry REGISTRY = ObservationRegistry.create();
    static {
        REGISTRY.observationConfig().observationHandler(new ObservationHandler<StageContext>() {
            @Override public boolean supportsContext(Observation.Context context) { return context instanceof StageContext; }
            @Override public void onStart(StageContext context) { context.started = System.nanoTime(); }
            @Override public void onStop(StageContext context) {
                context.turn.event(new Event(context.stage, context.kind, micros(context.started), context.failure));
            }
        });
    }
    private ChatDiagnostics() { }

    enum Signal { ACCEPTED, STARTED_SENT, TURN, AI_TIMEOUT, SERVER_DEADLINE, EMITTER_TIMEOUT,
        DISCONNECTED, DELETE_RECEIVED, SAVE_STARTED, SAVE_OK, SAVE_FAILED,
        COMPLETED_SENT, COMPLETED_FAILED, COMPLETED_SKIPPED, TERMINAL_FAILED }

    // Shared by the servlet, worker and deadline callbacks. Never use the client UUID as a trusted trace.
    static final class Stream {
        private final UUID requestId;
        private final long start = System.nanoTime();
        Stream(UUID requestId) { this.requestId = requestId; }

        void mark(Signal signal) {
            try {
                LOG.info("CHAT_STREAM requestId={} event={} elapsedMs={} trace={}", requestId, signal,
                        micros(start) / 1000, signal == Signal.TURN ? trace() : "NONE");
            } catch (RuntimeException ignored) { /* Observability cannot change the turn. */ }
        }
    }

    public static <T> T turn(Supplier<T> work) {
        if (CURRENT.get() != null || !LOG.isInfoEnabled()) return work.get();
        var turn = new Turn(); CURRENT.set(turn);
        Failure failure = Failure.NONE;
        try { return work.get(); }
        catch (RuntimeException error) { failure = safe(error); turn.failed(turn.phase, failure); turn.terminalStage = turn.phase == null ? turn.failedStage : turn.phase; throw error; }
        catch (Error error) { failure = Failure.INTERNAL_ERROR; turn.failed(turn.phase, failure); turn.terminalStage = turn.phase == null ? turn.failedStage : turn.phase; throw error; }
        finally {
            try {
                turn.finishPhase(failure);
                LOG.info("CHAT_DIAGNOSTIC {}", JSON.writeValueAsString(turn.summary(failure)));
            } catch (RuntimeException ignored) { /* Diagnostics must not replace a response or storage error. */ }
            finally { CURRENT.remove(); }
        }
    }

    /** Non-overlapping phase timeline; nested MODEL/TOOL spans are measured separately. */
    public static void phase(Stage stage) {
        var turn = CURRENT.get(); if (turn == null) return;
        try { turn.finishPhase(Failure.NONE); turn.phase = stage;
            turn.observation = start(stage, "PHASE"); } catch (RuntimeException ignored) { }
    }
    public static <T> T span(Stage stage, Supplier<T> work) {
        var turn = CURRENT.get(); if (turn == null) return work.get();
        Observation observation = null; Failure failure = Failure.NONE;
        try { observation = start(stage, "SPAN"); } catch (RuntimeException ignored) { }
        try { return work.get(); }
        catch (RuntimeException error) { failure = safe(error); turn.failed(stage, failure); throw error; }
        catch (Error error) { failure = Failure.INTERNAL_ERROR; turn.failed(stage, failure); throw error; }
        finally {
            try { stop(observation, failure); }
            catch (RuntimeException ignored) { }
        }
    }
    private static Observation start(Stage stage, String kind) {
        return Observation.createNotStarted("recommend.chat.stage", () -> new StageContext(CURRENT.get(), stage, kind), REGISTRY)
                .lowCardinalityKeyValue("stage", stage.name()).start();
    }
    private static void stop(Observation observation, Failure failure) {
        if (observation != null) {
            ((StageContext) observation.getContext()).failure = failure;
            observation.lowCardinalityKeyValue("outcome", failure == Failure.NONE ? "SUCCESS" : "ERROR"); observation.stop();
        }
    }
    public static void plan(ChatPlan plan) {
        var t = CURRENT.get(); if (t != null && plan != null)
            plan.requests().stream().limit(2).map(ChatIntent::route).forEach(r -> { if (!t.routes.contains(r)) t.routes.add(r); });
    }
    public static void reason(Reason reason) {
        var t = CURRENT.get(); if (t != null && reason != null && t.reasons.size() < 8 && !t.reasons.contains(reason)) t.reasons.add(reason);
    }
    public static void clarification(Clarification.Reason reason) {
        if (reason != null) reason(Reason.valueOf(reason.name()));
    }
    public static void retrieval(int groups, int terms, int candidates) {
        var t = CURRENT.get(); if (t != null) { t.retrievals++; t.groups += bounded(groups); t.terms += bounded(terms); t.candidates += bounded(candidates); }
    }
    public static void selected(int count) { var t = CURRENT.get(); if (t != null) t.selected = bounded(count); }
    public static String trace() { var t = CURRENT.get(); return t == null ? "NONE" : t.trace; }
    public static void providerAttempt() { var t = CURRENT.get(); if (t != null) t.attempts++; }
    public static void usage(ChatResponse.Usage usage) {
        var t = CURRENT.get(); if (t != null) { t.reports++; t.input += usage.inputTokens(); t.output += usage.outputTokens(); }
    }
    public static void tmdb(Tool tool, TmdbHttpClient.Status status, Boolean hit) { tool(tool, status.name(), hit); }
    public static void web(WebSearchEvidence.Reason reason) { tool(Tool.WEB, reason.name(), null); }
    public static void tool(Tool tool, boolean success) { tool(tool, success ? "SUCCESS" : "REJECTED", null); }
    private static void tool(Tool tool, String status, Boolean hit) {
        var t = CURRENT.get(); if (t != null) { if (t.tools.size() < MAX_EVENTS) t.tools.add(new ToolEvent(tool, status, hit)); else t.dropped++; }
    }
    public static Tool catalogTool(String name) {
        if (name == null) return Tool.UNKNOWN;
        return switch(name) { case "search_catalog" -> Tool.SEARCH_CATALOG; case "get_content" -> Tool.GET_CONTENT;
            case "get_my_interactions" -> Tool.GET_MY_INTERACTIONS; default -> Tool.UNKNOWN; };
    }
    private static Failure safe(RuntimeException error) {
        if (error instanceof CancellationException) return Failure.CANCELLED;
        if (error instanceof ChatException chat) return Failure.valueOf(chat.code());
        return Failure.INTERNAL_ERROR;
    }
    private static long micros(long started) { return Math.max(0, (System.nanoTime() - started) / 1000); }
    private static int bounded(int count) { return Math.max(0, Math.min(1000, count)); }
    private static final class StageContext extends Observation.Context {
        final Turn turn; final Stage stage; final String kind; long started; Failure failure = Failure.NONE;
        StageContext(Turn turn, Stage stage, String kind) { this.turn = turn; this.stage = stage; this.kind = kind; }
    }
    private static final class Turn {
        final String trace = UUID.randomUUID().toString(); final long start = System.nanoTime();
        Stage phase, failedStage, terminalStage; Failure firstFailure = Failure.NONE; Observation observation;
        int retrievals, groups, terms, candidates, selected, attempts, reports, dropped; long input, output;
        final List<ChatIntent.Route> routes = new ArrayList<>(); final List<Reason> reasons = new ArrayList<>();
        final List<ToolEvent> tools = new ArrayList<>(); final List<Event> events = new ArrayList<>();
        void failed(Stage stage, Failure failure) { if (firstFailure == Failure.NONE) { failedStage = stage; firstFailure = failure; } }
        void event(Event event) { if (events.size() < MAX_EVENTS) events.add(event); else dropped++; }
        void finishPhase(Failure failure) {
            if (phase == null) return;
            stop(observation, failure); phase = null; observation = null;
        }
        Summary summary(Failure terminal) {
            return new Summary(1, trace, terminal == Failure.NONE ? "COMPLETED" : terminal == Failure.CANCELLED ? "CANCELLED" : "FAILED",
                terminal, terminalStage, firstFailure, failedStage, micros(start), List.copyOf(routes), List.copyOf(reasons), retrievals, groups, terms, candidates,
                selected, attempts, reports, input, output, attempts == 0 ? "NOT_OBSERVED" : reports == attempts ? "KNOWN" : "PARTIAL_UNKNOWN",
                List.copyOf(tools), List.copyOf(events), dropped);
        }
    }
}
