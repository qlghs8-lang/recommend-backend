package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.tmdb.*;
import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.core.AppenderBase;
import org.slf4j.LoggerFactory;
import org.junit.jupiter.api.Test;
import tools.jackson.databind.json.JsonMapper;
import java.util.*;
import java.util.concurrent.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ChatDiagnosticsTest {
    /** Test-local log capture; never reads the application's log files or private conversations. */
    static final class Recording implements AutoCloseable {
        final Logger logger = (Logger) LoggerFactory.getLogger(ChatDiagnostics.class);
        final Queue<String> lines = new ConcurrentLinkedQueue<>();
        final AppenderBase<ILoggingEvent> appender = new AppenderBase<>() {
            @Override protected void append(ILoggingEvent event) { lines.add(event.getFormattedMessage()); }
        };
        Recording() { appender.start(); logger.addAppender(appender); }
        List<ChatDiagnostics.Summary> summaries() {
            var json = JsonMapper.builder().build();
            return lines.stream().filter(s -> s.startsWith("CHAT_DIAGNOSTIC "))
                .map(s -> json.readValue(s.substring("CHAT_DIAGNOSTIC ".length()), ChatDiagnostics.Summary.class)).toList();
        }
        @Override public void close() { logger.detachAppender(appender); appender.stop(); }
    }

    @Test void defaultStreamAllowsFiveSecondsAfterProcessingDeadline() {
        var properties = new AiProperties();
        assertEquals(45, properties.getTimeoutSeconds());
        var streams = new ConversationStreams(null, null, properties);
        try {
            assertEquals(50_000L, streams.newEmitter().getTimeout().longValue());
        } finally {
            streams.close();
        }
    }

    @Test void classifierFailurePreservesExceptionAndNeverLogsItsMessageOrInput() {
        var client = mock(AiClient.class);
        var router = new ChatRouter(client, mock(CatalogRecommendations.class), mock(ChatInteractionReader.class), mock(CatalogDetails.class), new AiProperties());
        var error = new IllegalStateException("PRIVATE_EXCEPTION sk-test-secret");
        when(client.classify(anyList(), any())).thenThrow(error);
        try (var logs = new Recording()) {
            assertSame(error, assertThrows(IllegalStateException.class, () -> router.reply(918273, List.of(new AiMessage(AiMessage.Role.USER, "PRIVATE_QUESTION")))));
            var report = logs.summaries().get(0);
            assertEquals("FAILED", report.outcome()); assertEquals(ChatDiagnostics.Stage.CLASSIFY, report.failedStage());
            assertEquals(ChatDiagnostics.Failure.INTERNAL_ERROR, report.failure());
            assertFalse(logs.lines.toString().contains("PRIVATE_")); assertFalse(logs.lines.toString().contains("sk-test-secret"));
            assertFalse(logs.lines.toString().contains("918273"));
        }
    }

    @Test void clarificationReasonUsesValidatedEnumAndHasNoRetrievalOrExtraGeneration() {
        var client=mock(AiClient.class); var recommendations=mock(CatalogRecommendations.class);
        var router=new ChatRouter(client,recommendations,mock(ChatInteractionReader.class),mock(CatalogDetails.class),new AiProperties());
        when(client.classify(anyList(),any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.CLARIFY,ChatIntent.Media.ANY)),false,
                List.of(),new Clarification(Clarification.Reason.REQUEST_LIMIT,"세 가지")));
        try(var logs=new Recording()) {
            router.reply(1,List.of(new AiMessage(AiMessage.Role.USER,"PRIVATE_QUESTION 세 가지 부탁해")));
            var report=logs.summaries().get(0); assertEquals(List.of(ChatDiagnostics.Reason.REQUEST_LIMIT),report.reasons());
            assertEquals(0,report.retrievals()); verifyNoInteractions(recommendations);
            verify(client).classify(anyList(),any()); verifyNoMoreInteractions(client);
            assertFalse(logs.lines.toString().contains("PRIVATE_"));
        }
    }

    @Test void caughtToolFailureIsDistinctFromSuccessfulFallbackAndKnownTokensAreNotInvented() {
        try (var logs = new Recording()) {
            assertEquals("fallback", ChatDiagnostics.turn(() -> {
                ChatDiagnostics.phase(ChatDiagnostics.Stage.SELECTION);
                ChatDiagnostics.providerAttempt();
                try { ChatDiagnostics.span(ChatDiagnostics.Stage.MODEL, () -> { throw ChatException.timeout(); }); }
                catch (ChatException ignored) { }
                ChatDiagnostics.tmdb(ChatDiagnostics.Tool.TMDB_METADATA, TmdbHttpClient.Status.TIMEOUT, false);
                ChatDiagnostics.reason(ChatDiagnostics.Reason.NO_SELECTION);
                return "fallback";
            }));
            var report = logs.summaries().get(0);
            assertEquals("COMPLETED", report.outcome()); assertEquals(ChatDiagnostics.Failure.NONE, report.failure());
            assertNull(report.failedStage()); assertEquals(ChatDiagnostics.Stage.MODEL, report.firstFailureStage()); assertEquals("PARTIAL_UNKNOWN", report.tokenUsage());
            assertEquals(0, report.inputTokens()); assertEquals(1, report.providerAttempts());
            assertEquals("TIMEOUT", report.tools().get(0).status());
            assertTrue(report.stages().stream().anyMatch(e -> e.failure() == ChatDiagnostics.Failure.AI_TIMEOUT));
        }
    }

    @Test void boundedEventsUnknownToolNamesAndNestedTurnsDoNotLeakOrDuplicateLogs() {
        try (var logs = new Recording()) {
            ChatDiagnostics.turn(() -> ChatDiagnostics.turn(() -> {
                for (int i=0;i<120;i++) {
                    ChatDiagnostics.phase(ChatDiagnostics.Stage.RETRIEVAL);
                    ChatDiagnostics.tool(ChatDiagnostics.catalogTool("PRIVATE_INJECTED_NAME"), false);
                }
                ChatDiagnostics.providerAttempt(); ChatDiagnostics.usage(new ChatResponse.Usage(10,3,13));
                return 7;
            }));
            var report = logs.summaries().get(0);
            assertEquals(1, logs.summaries().size()); assertEquals(96, report.stages().size()); assertEquals(96, report.tools().size());
            assertEquals(48, report.droppedEvents()); assertEquals("KNOWN", report.tokenUsage());
            assertEquals(10, report.inputTokens()); assertEquals(3, report.outputTokens());
            assertFalse(logs.lines.toString().contains("PRIVATE_"));
        }
    }

    @Test void workerIsolationCleanupAfterCancellationAndNestedExecution() throws Exception {
        var executor = Executors.newFixedThreadPool(2);
        try (var logs = new Recording()) {
            var barrier = new CyclicBarrier(2);
            var futures = new ArrayList<Future<?>>();
            for (int i=0;i<2;i++) { final int count=i+1; futures.add(executor.submit(() -> ChatDiagnostics.turn(() -> {
                ChatDiagnostics.phase(ChatDiagnostics.Stage.RETRIEVAL);
                try { barrier.await(5,TimeUnit.SECONDS); } catch(Exception error) { throw new IllegalStateException(error); }
                ChatDiagnostics.retrieval(count,count,count); return count;
            }))); }
            for (var future:futures) future.get(10,TimeUnit.SECONDS);
            assertThrows(CancellationException.class, () -> ChatDiagnostics.turn(() -> { ChatDiagnostics.phase(ChatDiagnostics.Stage.PERSIST); throw new CancellationException("PRIVATE_CANCEL"); }));
            ChatDiagnostics.turn(() -> 1);
            var reports=logs.summaries(); assertEquals(4,reports.size());
            assertEquals(4,reports.stream().map(ChatDiagnostics.Summary::trace).distinct().count());
            assertEquals(Set.of(1,2),new HashSet<>(reports.subList(0,2).stream().map(ChatDiagnostics.Summary::candidates).toList()));
            assertEquals("CANCELLED",reports.get(2).outcome()); assertEquals(0,reports.get(3).candidates());
            assertEquals("NOT_OBSERVED",reports.get(3).tokenUsage()); assertFalse(logs.lines.toString().contains("PRIVATE_CANCEL"));
        } finally { executor.shutdownNow(); }
    }

    @Test void persistenceFailureAndQuotaRejectionKeepExistingReleaseAndCommitSemantics() {
        var history=mock(ChatHistoryStore.class); var router=mock(ChatRouter.class); var limiter=mock(ChatRequestLimiter.class);
        var service=new ConversationService(history,router,new AiProperties(),limiter);
        var snapshot=mock(ChatHistoryStore.Snapshot.class);
        when(snapshot.provenance()).thenReturn(Map.of()); when(snapshot.context()).thenReturn(List.of(new AiMessage(AiMessage.Role.USER,"PRIVATE_PREPARED")));
        var response=new ChatResponse("PRIVATE_RESPONSE",new ChatResponse.Usage(0,0,0),false);
        when(router.reply(anyLong(),anyList())).thenReturn(response);
        var error=ChatException.conflict(); when(history.complete(anyLong(),anyLong(),any(),anyString(),any())).thenThrow(error);
        var prepared=new ConversationService.Prepared("PRIVATE_PREPARED",snapshot);
        try (var logs=new Recording()) {
            assertSame(error,assertThrows(ChatException.class,()->service.replyPrepared(1,2,prepared,new ChatTurnControl())));
            var report=logs.summaries().get(0); assertEquals(ChatDiagnostics.Stage.PERSIST,report.failedStage()); assertEquals(ChatDiagnostics.Failure.CHAT_CHANGED,report.failure());
            verify(limiter).release(); reset(limiter,history,router);
            doThrow(ChatException.busy()).when(limiter).acquire(1);
            assertThrows(ChatException.class,()->service.replyPrepared(1,2,prepared,new ChatTurnControl()));
            assertEquals(ChatDiagnostics.Stage.LIMIT,logs.summaries().get(1).failedStage());
            verify(limiter,never()).release(); verifyNoInteractions(history,router);
            assertFalse(logs.lines.toString().contains("PRIVATE_"));
        }
    }

    @Test void disabledTmdbIsReportedWithoutChangingCacheBudgetOrFetching() {
        var properties=new TmdbProperties(); var http=mock(TmdbHttpClient.class); var mappings=mock(TmdbSourceRepository.class);
        var tool=new TmdbCatalogTool(properties,http,mappings); var budget=new TurnBudget(new AiProperties());
        try (var logs=new Recording()) {
            ChatDiagnostics.turn(()->{
                tool.discover("PRIVATE_TERM",budget,java.time.Duration.ZERO);
                return tool.session(List.of(1L),budget).getMetadata(1);
            });
            var report=logs.summaries().get(0); assertEquals("DISABLED",report.tools().get(0).status());
            assertEquals(ChatDiagnostics.Tool.TMDB_DISCOVERY,report.tools().get(0).tool());
            assertNull(report.tools().get(0).cacheHit());
            assertEquals(ChatDiagnostics.Tool.TMDB_METADATA,report.tools().get(1).tool()); assertEquals(0,report.providerAttempts());
            assertFalse(logs.lines.toString().contains("PRIVATE_TERM"));
            assertTrue(report.stages().stream().anyMatch(e->e.stage()==ChatDiagnostics.Stage.TMDB));
            verifyNoInteractions(http,mappings);
            for(int i=1;i<=3;i++)budget.claimTmdbRequest("MOVIE:"+i);
            assertThrows(ChatException.class,()->budget.claimTmdbRequest("MOVIE:4"));
        }
    }
    @Test void persistenceFailureAndCancellationAreDistinct() {
        try (var logs = new Recording()) {
            var probe = new ChatDiagnostics.Stream(UUID.randomUUID());
            var control = new ChatTurnControl(() -> {}, probe);
            assertThrows(IllegalStateException.class, () -> control.commit(() -> {
                throw new IllegalStateException("PRIVATE_STORAGE");
            }));
            assertTrue(logs.lines.toString().contains("SAVE_FAILED"));
            assertFalse(logs.lines.toString().contains("PRIVATE"));
            logs.lines.clear();
            control.cancel();
            assertThrows(CancellationException.class, () -> control.commit(() -> 1));
            assertTrue(logs.lines.isEmpty());
        }
    }

    @Test void completedWriteFailureAfterCommitKeepsTraceAndSaveOutcome() throws Exception {
        var service = mock(ConversationService.class);
        var emitter = mock(org.springframework.web.servlet.mvc.method.annotation.SseEmitter.class);
        var id = UUID.randomUUID().toString();
        var writes = new java.util.concurrent.atomic.AtomicInteger();
        doAnswer(call -> {
            if (writes.incrementAndGet() == 4) throw new java.io.IOException("PRIVATE_SOCKET");
            return null;
        }).when(emitter).send(any(org.springframework.web.servlet.mvc.method.annotation.SseEmitter.SseEventBuilder.class));
        when(service.replyPrepared(anyLong(), anyLong(), any(), any())).thenAnswer(call -> {
            ChatTurnControl control = call.getArgument(3);
            return ChatDiagnostics.turn(() -> {
                control.mark(ChatDiagnostics.Signal.TURN);
                return control.commit(() -> null);
            });
        });
        var streams = new ConversationStreams(service, null, new AiProperties()) {
            @Override org.springframework.web.servlet.mvc.method.annotation.SseEmitter newEmitter() { return emitter; }
        };
        try (var logs = new Recording()) {
            streams.start(918273, 817263, id, "PRIVATE_INPUT");
            verify(emitter, timeout(3000).times(4)).send(any(org.springframework.web.servlet.mvc.method.annotation.SseEmitter.SseEventBuilder.class));
            for (int i = 0; i < 200 && !logs.lines.toString().contains("COMPLETED_FAILED"); i++) Thread.sleep(10);
            String events = logs.lines.toString();
            assertTrue(events.contains("requestId=" + id + " event=TURN"));
            assertTrue(events.contains("trace=" + logs.summaries().get(0).trace()));
            assertTrue(events.contains("SAVE_OK") && events.contains("COMPLETED_FAILED"));
            assertFalse(events.contains("PRIVATE") || events.contains("918273") || events.contains("SAVE_FAILED"));
        } finally { streams.close(); }
    }
}
