package com.example.recommend.chat.client;

import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.service.ChatException;
import java.time.Duration;

/** One synchronous turn, including classification, retrieval and every provider/tool round. */
public final class TurnBudget {
    private ResponsePresentation presentation = ResponsePresentation.DEFAULT;
    public ResponsePresentation presentation() { return presentation; }
    public void presentation(ResponsePresentation value) { presentation = value == null ? ResponsePresentation.DEFAULT : value; }
    private final long deadline;
    private final int maxOutput;
    private long input, output;
    private boolean webSearchClaimed;
    private final java.util.Set<String> tmdbRequests = new java.util.HashSet<>();

    public TurnBudget(AiProperties properties) {
        deadline = System.nanoTime() + Duration.ofSeconds(properties.getTimeoutSeconds()).toNanos();
        maxOutput = properties.getMaxOutputTokens();
    }

    public Duration remainingTime() {
        com.example.recommend.chat.service.ChatTurnControl.checkCurrent();
        if (Thread.currentThread().isInterrupted()) throw new java.util.concurrent.CancellationException();
        long remaining = deadline - System.nanoTime();
        if (remaining <= 0) throw ChatException.timeout();
        return Duration.ofNanos(remaining);
    }

    public int remainingTokens() {
        remainingTime();
        int remaining = maxOutput - (int) output;
        if (remaining < 16) throw ChatException.invalidResponse();
        return remaining;
    }

    /** Classification gets room for eight conditions while reserving tokens for the answer.
     * This is a per-call ceiling, never an increase of the total turn budget. */
    public int classificationTokens() {
        int remaining = remainingTokens();
        int reserved = Math.min(256, remaining / 3);
        return Math.min(1024, Math.max(16, remaining - reserved));
    }

    /** Reserve before dispatch; a failed/unknown search cannot be retried in this turn. */
    public void claimWebSearch() {
        remainingTokens();
        if (webSearchClaimed) throw ChatException.invalidResponse();
        webSearchClaimed = true;
    }

    /** At most three distinct remote metadata reads; failed/unknown requests are not retried. */
    public void claimTmdbRequest(String key) {
        remainingTime();
        if (key == null || !key.matches("(MOVIE|TV):[1-9][0-9]{0,9}")
                || tmdbRequests.size() >= 3 || !tmdbRequests.add(key)) throw ChatException.invalidResponse();
    }
    public void claimTmdbSearch(){
        remainingTime();if(tmdbRequests.size()>=3||!tmdbRequests.add("SEARCH:PUBLIC"))throw ChatException.invalidResponse();
    }
    public void claimTmdbCompanySearch() {
        remainingTime();
        if (tmdbRequests.size() >= 3 || !tmdbRequests.add("SEARCH:COMPANY")) throw ChatException.invalidResponse();
    }
    public void claimTmdbCollection() {
        remainingTime();
        if (tmdbRequests.size() >= 3 || !tmdbRequests.add("COLLECTION:DETAIL")) throw ChatException.invalidResponse();
    }
    public void claimTmdbTrending(){
        remainingTime();if(tmdbRequests.size()>=3||!tmdbRequests.add("TRENDING:PUBLIC"))throw ChatException.invalidResponse();
    }

    public void consume(ChatResponse.Usage usage) {
        remainingTime();
        if (usage == null || usage.inputTokens() < 0 || usage.inputTokens() > 1_000_000
                || usage.outputTokens() < 0 || usage.outputTokens() > maxOutput - output
                || usage.totalTokens() != usage.inputTokens() + usage.outputTokens())
            throw ChatException.invalidResponse();
        input += usage.inputTokens(); output += usage.outputTokens();
    }

    public ChatResponse.Usage usage() { return new ChatResponse.Usage(input, output, input + output); }
}
