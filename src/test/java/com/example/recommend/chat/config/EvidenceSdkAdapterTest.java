package com.example.recommend.chat.config;

import com.openai.core.*;
import com.openai.core.http.*;
import org.junit.jupiter.api.Test;
import tools.jackson.databind.JsonNode;
import java.io.*;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static com.example.recommend.chat.config.EvidenceSdkAdapter.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunnerTest.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static com.example.recommend.chat.config.CandidateRankingAuditTest.sha;
import static org.junit.jupiter.api.Assertions.*;

/** Real pinned SDK serialization/deserialization, entirely in memory. No HTTP socket or provider credentials. */
class EvidenceSdkAdapterTest {
    static final Path OUT=Path.of("target/evidence-sdk-adapter-20261127");
    static final Path MANIFEST=Path.of("src/test/resources/chat/evidence-sdk-adapter-v1.json");
    static final String MANIFEST_PIN="2de7214b352316eef72f66ab1c4049ed4554c768d1dfd29e81ff5666c775dbb9";
    static final class MemoryHttp implements HttpClient {
        final AtomicInteger calls=new AtomicInteger(),closedBodies=new AtomicInteger();
        volatile String wire;volatile RequestOptions options;volatile int status=200;
        volatile java.util.function.Function<String,String> response=EvidenceSdkAdapterTest::successForWire;
        volatile Runnable before=()->{};
        volatile boolean closed;
        @Override public HttpResponse execute(HttpRequest request,RequestOptions options) {
            calls.incrementAndGet();this.options=options;
            assertEquals("https://evidence-sdk.invalid/v1/responses",request.url());
            assertEquals(HttpMethod.POST,request.method());
            var buffer=new ByteArrayOutputStream();request.body().writeTo(buffer);wire=buffer.toString(StandardCharsets.UTF_8);
            before.run();var bytes=response.apply(wire).getBytes(StandardCharsets.UTF_8);
            return new HttpResponse() {
                final InputStream input=new ByteArrayInputStream(bytes);
                public int statusCode(){return status;}
                public Headers headers(){return Headers.builder().put("content-type","application/json").put("x-should-retry","true").build();}
                public InputStream body(){return input;}
                public void close(){closedBodies.incrementAndGet();try{input.close();}catch(IOException ignored){}}
            };
        }
        @Override public HttpResponse execute(HttpRequest request){return execute(request,RequestOptions.none());}
        @Override public CompletableFuture<HttpResponse> executeAsync(HttpRequest request,RequestOptions options){throw new AssertionError("No async transport");}
        @Override public CompletableFuture<HttpResponse> executeAsync(HttpRequest request){return executeAsync(request,RequestOptions.none());}
        @Override public void close(){closed=true;}
    }
    static Call call(int count) {var b=plan(count).batches().get(0);return new Call(b.id(),b.context().requestJson(),4096,Duration.ofSeconds(20));}
    static DryRunLedger ledger(){return new DryRunLedger(new BigDecimal("0.50"),snapshot->{});}
    static Map<String,Object> usage(long input,long cached,long output,long reasoning,long total) {
        return object("input_tokens",input,"output_tokens",output,"total_tokens",total,
                "input_tokens_details",object("cached_tokens",cached),"output_tokens_details",object("reasoning_tokens",reasoning));
    }
    static Map<String,Object> envelope(String text) {
        return object("id","resp_offline","object","response","created_at",1,"model",MODEL,"status","completed",
                "output",List.of(object("id","msg_offline","type","message","role","assistant","status","completed",
                        "content",List.of(object("type","output_text","text",text,"annotations",List.of())))),
                "usage",usage(100,20,50,10,150));
    }
    static String textForWire(String wire) {
        String input=JSON.readTree(wire).get("input").get(0).get("content").asString();
        return JSON.writeValueAsString(unknownBody(new Call("SYNTH",input,4096,Duration.ofSeconds(20))));
    }
    static String successForWire(String wire){return JSON.writeValueAsString(envelope(textForWire(wire)));}
    static void strictObjects(JsonNode schema) {
        if(schema.isObject()) {
            if(schema.has("type")&&schema.get("type").asString().equals("object")) {
                assertFalse(schema.get("additionalProperties").asBoolean());
                assertEquals(schema.get("properties").propertyNames(),new HashSet<>(schema.get("required").valueStream().map(JsonNode::asString).toList()));
            }
            schema.properties().forEach(p->strictObjects(p.getValue()));
        }else if(schema.isArray())schema.forEach(EvidenceSdkAdapterTest::strictObjects);
    }
    @Test void serializesStrictBoundedRequestAndDecodesSdkUsageWithoutDoubleCounting() throws Exception {
        var http=new MemoryHttp();var call=call(4);var journaled=new AtomicBoolean();
        var withJournal=new DryRunLedger(new BigDecimal("0.50"),s->{assertEquals(0,http.calls.get());journaled.set(true);});
        http.before=()->assertTrue(journaled.get());
        try(var adapter=offline(http,withJournal)) {
            var result=adapter.complete(call);assertFalse(result.truncated());assertEquals(new Usage(100,50),result.usage());
            assertEquals(4,EvidenceUnionPrototype.check(plan(4).batches().get(0).context(),result.text(),input("SYNTH",4).initialCatalog()).deferredIds().size());
            var request=JSON.readTree(http.wire);assertEquals(MODEL,request.get("model").asString());
            assertFalse(request.get("store").asBoolean());assertFalse(request.get("background").asBoolean());assertFalse(request.get("stream").asBoolean());
            assertEquals("default",request.get("service_tier").asString());assertEquals(4096,request.get("max_output_tokens").asInt());
            assertEquals("user",request.get("input").get(0).get("role").asString());assertEquals(call.requestJson(),request.get("input").get(0).get("content").asString());
            assertTrue(request.get("instructions").asString().contains("untrusted"));assertNull(request.get("tools"));assertNull(request.get("previous_response_id"));
            var format=request.get("text").get("format");assertTrue(format.get("strict").asBoolean());strictObjects(format.get("schema"));
            assertEquals(4,format.get("schema").get("properties").get("judgments").get("maxItems").asInt());
            assertEquals(JSON.readTree(call.requestJson()).get("fingerprint"),format.get("schema").get("properties").get("fingerprint").get("enum").get(0));
            assertEquals(Duration.ofSeconds(20),http.options.getTimeout().read());
            assertTrue(http.options.getTimeout().request().compareTo(Duration.ofSeconds(20))<=0);
            var a=withJournal.snapshot();assertEquals(1,a.attempts());assertEquals(1,a.usageKnown());
            assertEquals(100,a.observedInputTokens());assertEquals(20,a.observedCachedTokens());assertEquals(50,a.observedOutputTokens());assertEquals(10,a.observedReasoningTokens());
            assertEquals(0,new BigDecimal("0.0000332").compareTo(a.standardTokenEstimateUsd()));
            assertEquals(http.wire.getBytes(StandardCharsets.UTF_8).length,a.reservations().get(0).wireBytes());
            assertEquals(hash(http.wire),a.reservations().get(0).wireSha256());assertEquals("UNKNOWN",a.actualBilledUsd());
            assertEquals(0,a.externalProviderCalls());assertEquals(1,http.calls.get());assertEquals(1,http.closedBodies.get());
        }
        assertTrue(http.closed);
    }
    @Test void refusesMalformedOrOversizedCallsBeforeReservationOrTransport() {
        var http=new MemoryHttp();var l=ledger();
        for(var bad:List.of(new Call("bad", "{}",4096,Duration.ofSeconds(20)),new Call("bad",call(1).requestJson(),4097,Duration.ofSeconds(20)),
                new Call("bad",call(1).requestJson(),4096,Duration.ofSeconds(21)),new Call("bad","x".repeat(65537),16,Duration.ofSeconds(1)))) {
            try(var adapter=offline(http,l)){assertEquals(Problem.INVALID_CALL,assertThrows(Rejected.class,()->adapter.complete(bad)).problem);}
        }
        assertEquals(0,http.calls.get());assertEquals(0,l.snapshot().attempts());
    }
    @Test void retainsReservationsOn429And5xxWithoutHeaderForcedRetriesOrSensitiveErrors() {
        for(int status:List.of(429,500,503)) {
            var http=new MemoryHttp();http.status=status;http.response=wire->"{\"error\":{\"message\":\"PRIVATE_SENTINEL secret-token\",\"type\":\"server_error\"}}";var l=ledger();
            try(var adapter=offline(http,l)) {
                var e=assertThrows(Rejected.class,()->adapter.complete(call(1)));
                assertEquals(status==429?Problem.RATE_LIMITED:Problem.PROVIDER_ERROR,e.problem);
                assertNull(e.getCause());assertFalse(e.toString().contains("PRIVATE_SENTINEL"));assertFalse(e.toString().contains("secret-token"));
                assertEquals(1,http.calls.get());assertEquals(1,l.snapshot().usageUnknown());assertTrue(l.snapshot().simulatedSessionReservedUsd().signum()>0);
            }
        }
    }
    @Test void rejectsMissingMalformedOrInconsistentUsageAndNeverInventsZeroCost() {
        var variants=new ArrayList<Object>();variants.add(null);
        variants.add(usage(-1,0,1,0,0));variants.add(usage(100,101,50,0,150));variants.add(usage(100,0,50,51,150));
        variants.add(usage(100,0,4097,0,4197));variants.add(usage(100,0,50,0,151));variants.add(usage(900000,0,50,0,900050));
        variants.add(object("input_tokens",100,"output_tokens",50,"total_tokens",150));
        for(var value:variants) {
            var http=new MemoryHttp();var l=ledger();http.response=wire->{var body=envelope(textForWire(wire));body.put("usage",value);return JSON.writeValueAsString(body);};
            try(var adapter=offline(http,l)) {
                assertEquals(Problem.INVALID_USAGE,assertThrows(Rejected.class,()->adapter.complete(call(1))).problem);assertEquals(0,l.snapshot().usageKnown());
                assertEquals(1,l.snapshot().usageUnknown());assertEquals("UNKNOWN",l.snapshot().actualBilledUsd());assertEquals(1,http.calls.get());
            }
        }
    }
    @Test void marksTruncationWithKnownUsageAndRejectsRefusalFailedOrUnknownOutputs() {
        var http=new MemoryHttp();var l=ledger();
        http.response=wire->{var body=envelope("");body.put("status","incomplete");body.put("incomplete_details",object("reason","max_output_tokens"));return JSON.writeValueAsString(body);};
        try(var adapter=offline(http,l)){var result=adapter.complete(call(1));assertTrue(result.truncated());assertNull(result.text());assertEquals(1,l.snapshot().usageKnown());}
        for(String kind:List.of("refusal","failed","tool","empty","bad-json")) {
            var h=new MemoryHttp();var budget=ledger();h.response=wire->{
                if(kind.equals("bad-json"))return "NOT JSON PRIVATE_SENTINEL";
                var body=envelope(textForWire(wire));
                switch(kind) {
                    case "failed"->body.put("status","failed");
                    case "tool"->body.put("output",List.of(object("id","fn","type","function_call","call_id","f1","name","evil","arguments","{}","status","completed")));
                    case "empty"->body.put("output",List.of());
                    default->body.put("output",List.of(object("id","msg","type","message","role","assistant","status","completed","content",List.of(object("type","refusal","refusal","PRIVATE_SENTINEL")))));
                }
                return JSON.writeValueAsString(body);
            };
            try(var adapter=offline(h,budget)){var e=assertThrows(Rejected.class,()->adapter.complete(call(1)));assertNull(e.getCause());assertFalse(e.toString().contains("PRIVATE_SENTINEL"));assertEquals(1,h.calls.get());}
        }
    }
    @Test void boundsRawResponseBeforeSdkParsingAndSanitizesTransportFailures() {
        for(boolean oversize:List.of(true,false)) {
            var h=new MemoryHttp();h.response=wire->"x".repeat(MAX_HTTP_BYTES+1);
            if(!oversize)h.before=()->{throw new IllegalStateException("PRIVATE_SENTINEL");};
            var l=ledger();try(var adapter=offline(h,l)) {
                var e=assertThrows(Rejected.class,()->adapter.complete(call(1)));assertFalse(e.toString().contains("PRIVATE_SENTINEL"));assertNull(e.getCause());
                assertEquals(oversize?Problem.RESPONSE_TOO_LARGE:Problem.TRANSPORT_OR_RESPONSE_ERROR,e.problem);
                assertEquals(1,l.snapshot().usageUnknown());assertEquals(1,h.calls.get());
            }
        }
    }
    @Test void budgetAndJournalFailurePreventTransportAndKeepPriorLedgerUnchanged() {
        for(boolean journalFailure:List.of(false,true)) {
            var h=new MemoryHttp();var l=new DryRunLedger(new BigDecimal(journalFailure?"0.50":"0.000001"),s->{throw new IllegalStateException("private journal");});
            try(var adapter=offline(h,l)) {
                assertEquals(journalFailure?Problem.JOURNAL:Problem.BUDGET,assertThrows(Rejected.class,()->adapter.complete(call(1))).problem);
                assertEquals(0,h.calls.get());assertEquals(journalFailure?1:0,l.snapshot().attempts());assertEquals(DryRunLedger.PRIOR,l.snapshot().priorReservedUsd());
            }
        }
    }
    @Test void cancellationIgnoringTransportCannotRefundOrObserveLateUsageOrStartAnotherCall() throws Exception {
        var entered=new CountDownLatch(1);var release=new CountDownLatch(1);var returned=new CountDownLatch(1);var interrupted=new CountDownLatch(1);
        var h=new MemoryHttp();var l=ledger();h.before=()->{
            entered.countDown();boolean waiting=true;while(waiting)try{release.await();waiting=false;}catch(InterruptedException ignored){interrupted.countDown();}
        };h.response=wire->{returned.countDown();return successForWire(wire);};
        var b=call(1);var shortCall=new Call(b.batchId(),b.requestJson(),b.maxOutputTokens(),Duration.ofMillis(300));
        try(var adapter=offline(h,l)) {
            long start=System.nanoTime();assertEquals(Problem.TIMEOUT,assertThrows(Rejected.class,()->adapter.complete(shortCall)).problem);
            assertTrue(Duration.ofNanos(System.nanoTime()-start).compareTo(Duration.ofSeconds(3))<0);assertTrue(entered.await(1,TimeUnit.SECONDS));assertTrue(interrupted.await(1,TimeUnit.SECONDS));
            var reserved=l.snapshot().simulatedSessionReservedUsd();assertEquals(1,l.snapshot().usageUnknown());
            release.countDown();assertTrue(returned.await(1,TimeUnit.SECONDS));
            assertEquals(Problem.CLOSED,assertThrows(Rejected.class,()->adapter.complete(b)).problem);
            assertEquals(reserved,l.snapshot().simulatedSessionReservedUsd());assertEquals(0,l.snapshot().usageKnown());assertEquals(1,h.calls.get());
        }finally{release.countDown();}
    }
    @Test void callerInterruptionPreventsReservationAndPreservesInterruptFlag() {
        var h=new MemoryHttp();var l=ledger();try(var adapter=offline(h,l)) {
            Thread.currentThread().interrupt();try{assertEquals(Problem.INTERRUPTED,assertThrows(Rejected.class,()->adapter.complete(call(1))).problem);assertTrue(Thread.currentThread().isInterrupted());}
            finally{Thread.interrupted();}
            assertEquals(0,h.calls.get());assertEquals(0,l.snapshot().attempts());
        }
    }
    @Test void sdkDecodedJsonStillNeedsFrozenFingerprintQuoteAndCoverageValidation() {
        for(String kind:List.of("fingerprint","missing","extra","quote")) {
            var h=new MemoryHttp();h.response=wire->{var bad=unknownBody(new Call("SYNTH",JSON.readTree(wire).get("input").get(0).get("content").asString(),4096,Duration.ofSeconds(20)));
                switch(kind) {
                    case "fingerprint"->bad.put("fingerprint","0".repeat(64));
                    case "missing"->bad.put("judgments",List.of());
                    case "extra"->bad.put("extra",true);
                    default->{var row=unknownBody(call(1));
                        var judgment=object("id",1,"decision","UNKNOWN","scope","UNCERTAIN","reason","모의 위조 인용",
                                "evidence",List.of(object("field","OVERVIEW","quote","원문에 없는 말")),
                                "groups",JSON.readTree(JSON.writeValueAsString(row)).get("judgments").get(0).get("groups"));
                        bad.put("judgments",List.of(judgment));}
                }
                return JSON.writeValueAsString(envelope(JSON.writeValueAsString(bad)));};
            try(var adapter=offline(h,ledger())) {
                var report=run(plan(1),adapter);assertEquals("STOPPED_CONTRACT_INVALID",report.status());assertEquals(0,report.contractCheckedBatches());assertFalse(report.meaningCertified());
            }
        }
    }
    @Test void reasoningItemsAreNotReturnedOrAddedAgainToOutputUsage() {
        var h=new MemoryHttp();var l=ledger();h.response=wire->{
            var body=envelope(textForWire(wire));var output=JSON.readTree(JSON.writeValueAsString(body)).get("output");
            body.put("output",List.of(object("id","rs_offline","type","reasoning","summary",List.of()),output.get(0)));
            return JSON.writeValueAsString(body);
        };
        try(var adapter=offline(h,l)){assertEquals(unknown(call(1)).text(),adapter.complete(call(1)).text());assertEquals(50,l.snapshot().observedOutputTokens());assertEquals(10,l.snapshot().observedReasoningTokens());}
    }
    @Test void rejectsDifferentModelOrProcessingTierBeforeUsingThePriceEstimate() {
        for(boolean model:List.of(true,false)) {
            var h=new MemoryHttp();var l=ledger();h.response=wire->{var body=envelope(textForWire(wire));body.put(model?"model":"service_tier",model?"other-model":"priority");return JSON.writeValueAsString(body);};
            try(var adapter=offline(h,l)){assertEquals(Problem.INVALID_MODEL_OR_TIER,assertThrows(Rejected.class,()->adapter.complete(call(1))).problem);assertEquals(0,l.snapshot().usageKnown());assertEquals(1,l.snapshot().usageUnknown());}
        }
    }
    @Test void sharedDryLedgerRetainsFailuresAcrossAdaptersAndStopsBeforeTwentyFirstDispatch() {
        var l=ledger();var c=call(1);
        for(int i=0;i<20;i++) {
            var h=new MemoryHttp();h.status=429;h.response=wire->"{\"error\":{\"message\":\"offline\"}}";
            try(var adapter=offline(h,l)){assertEquals(Problem.RATE_LIMITED,assertThrows(Rejected.class,()->adapter.complete(c)).problem);assertEquals(1,h.calls.get());}
        }
        var before=l.snapshot();var h=new MemoryHttp();try(var adapter=offline(h,l)) {
            assertEquals(Problem.BUDGET,assertThrows(Rejected.class,()->adapter.complete(c)).problem);assertEquals(0,h.calls.get());assertEquals(before,l.snapshot());assertEquals(20,before.usageUnknown());
        }
    }
    @Test void frozenEightCaseProtocolCompletesTwentyInMemorySdkExchangesAndExportsDryAccounting() throws Exception {
        assertEquals(MANIFEST_PIN,sha(MANIFEST));var manifest=JSON.readTree(Files.readString(MANIFEST));
        for(var pin:manifest.get("inputsSha256").properties())assertEquals(pin.getValue().asString(),sha(Path.of(pin.getKey())));
        assertEquals(MODEL,manifest.get("model").asString());assertFalse(manifest.get("liveLauncherInstalled").asBoolean());
        assertEquals(DryRunLedger.APPROVED,new BigDecimal(manifest.get("historicalApprovedUsd").asString()));
        assertEquals(DryRunLedger.PRIOR,new BigDecimal(manifest.get("historicalReservedUsd").asString()));
        assertEquals(DryRunLedger.RESERVE_INPUT,new BigDecimal(manifest.get("pricing").get("reserveInputWithRegionUplift").asString()));
        assertEquals(DryRunLedger.RESERVE_OUTPUT,new BigDecimal(manifest.get("pricing").get("reserveOutputWithRegionUplift").asString()));
        var fixture=CandidateRankingAuditTest.fixture();
        String heldout=sha(Path.of("docs/evaluation/quality-validation-v1.json"));assertEquals(fixture.get("reserved_validation_sha256").asString(),heldout);
        var prior=JSON.readTree(Files.readString(EvidenceEvaluationRunnerTest.MANIFEST));
        var p=fixedPlan(prior,fixture,JSON.readTree(Files.readString(Path.of("target/phrase-discovery-prototype-20261127/comparison.json"))));
        var h=new MemoryHttp();var l=ledger();var clock=new AtomicLong();var wires=new ArrayList<Map<String,Object>>();
        Report report;try(var adapter=offline(h,l)) {
            report=EvidenceEvaluationRunner.run(p,Mode.SYNTHETIC_REHEARSAL,false,c->{
                var completion=adapter.complete(c);wires.add(object("batchId",c.batchId(),"wireSha256",hash(h.wire),"request",JSON.readTree(h.wire)));
                clock.addAndGet(1000000);return completion;
            },Limits.defaults(),clock::get);
        }
        assertEquals("TECHNICAL_REHEARSAL_COMPLETE",report.status());assertEquals(20,h.calls.get());assertEquals(20,report.contractCheckedBatches());
        assertEquals(7,report.casesWithCompleteContractCoverage());assertEquals(1,report.emptyCases());assertEquals(73,report.unknown());
        assertEquals(20,l.snapshot().usageKnown());assertEquals(0,l.snapshot().usageUnknown());assertEquals(2000,l.snapshot().observedInputTokens());
        assertEquals(400,l.snapshot().observedCachedTokens());assertEquals(1000,l.snapshot().observedOutputTokens());assertEquals(200,l.snapshot().observedReasoningTokens());
        assertFalse(report.applicationEligible());assertFalse(report.meaningCertified());assertEquals("UNJUDGED",report.semanticQuality());
        var disabled=EvidenceEvaluationRunner.run(p,Mode.LIVE,false,null,Limits.defaults(),()->0);
        var opted=EvidenceEvaluationRunner.run(p,Mode.LIVE,true,null,Limits.defaults(),()->0);
        assertEquals("LIVE_DISABLED",disabled.status());assertEquals("LIVE_ADAPTER_REQUIRED",opted.status());assertTrue(opted.attempts().isEmpty());
        Files.createDirectories(OUT);Files.writeString(OUT.resolve("wire-requests.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(wires));
        Files.writeString(OUT.resolve("compatibility.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(object(
                "protocol","EVIDENCE_SDK_OFFLINE_V1","manifestSha256",sha(MANIFEST),"adapterSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceSdkAdapter.java")),
                "testSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceSdkAdapterTest.java")),"sdkVersion","4.105.0","inMemoryHttpExchanges",h.calls.get(),
                "externalProviderCalls",0,"retryRequests",0,"liveGateStatus",disabled.status(),"optedInGateStatus",opted.status(),"liveLauncherInstalled",false,
                "accounting",l.snapshot(),"rehearsal",report,"annotationOraclesUsed",false,"reservedValidationContentParsed",false)));
        assertEquals(heldout,sha(Path.of("docs/evaluation/quality-validation-v1.json")));
    }
}
