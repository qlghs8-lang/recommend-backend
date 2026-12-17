package com.example.recommend.chat.service;

import java.util.concurrent.CancellationException;
import java.util.function.Supplier;

/** Cancellation wins until the atomic persistence operation starts. A committed turn wins after it. */
public final class ChatTurnControl {
    private static final ThreadLocal<ChatTurnControl> CURRENT = new ThreadLocal<>();
    private volatile boolean cancelled;
    private boolean committed;
    private Thread worker;
    private final Runnable saving;

    private final ChatDiagnostics.Stream diagnostics;

    void mark(ChatDiagnostics.Signal signal) {
        if (diagnostics != null) diagnostics.mark(signal);
    }

    public ChatTurnControl() { this(() -> {}); }
    public ChatTurnControl(Runnable saving) { this(saving, null); }
    ChatTurnControl(Runnable saving, ChatDiagnostics.Stream diagnostics) {
        this.saving = saving;
        this.diagnostics = diagnostics;
    }

    public synchronized void attach() { worker = Thread.currentThread(); CURRENT.set(this); check(); }
    public synchronized void detach() { worker = null; CURRENT.remove(); }
    public static void checkCurrent() {
        var control = CURRENT.get();
        if (control != null) control.check();
    }
    public void check() {
        if (cancelled || Thread.currentThread().isInterrupted()) throw new CancellationException();
    }
    public synchronized boolean cancel() {
        if (committed) return false;
        cancelled = true;
        if (worker != null) worker.interrupt();
        return true;
    }
    public <T> T commit(Supplier<T> persistence) {
        check(); saving.run();
        synchronized (this) {
            check();
            mark(ChatDiagnostics.Signal.SAVE_STARTED);
            try {
                T result = persistence.get(); // Includes the proxied transaction's commit.
                committed = true;
                mark(ChatDiagnostics.Signal.SAVE_OK);
                return result;
            } catch (RuntimeException error) {
                mark(ChatDiagnostics.Signal.SAVE_FAILED);
                throw error;
            }
        }
    }
}
