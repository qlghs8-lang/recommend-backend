package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.Consumer;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static com.example.recommend.chat.config.EvidenceEvaluationRunnerTest.object;
import static com.example.recommend.chat.config.SemanticBoundaryMemorySdk.*;
import static org.junit.jupiter.api.Assertions.*;

/** Pinned SDK codec and owned memory transport only; all reply text is synthetic. */
class SemanticBoundaryMemorySdkTest {
    static final Duration TIMEOUT=Duration.ofSeconds(20);
    static final Data DATA=load();
    static String first(){return DATA.requests().keySet().iterator().next();}
    static String second(){return DATA.requests().keySet().stream().skip(1).findFirst().orElseThrow();}
    static String fixture(String wire) {
        String fp=JSON.readTree(JSON.readTree(wire).get("input").get(0).get("content").asString()).get("fingerprint").asString();
        return DATA.fixtures().values().stream().filter(s->JSON.readTree(s).get("fingerprint").asString().equals(fp)).findFirst().orElseThrow();
    }
    static Map<String,Object> envelope(String raw){return EvidenceSdkAdapterTest.envelope(raw);}
    static Reply success(String wire){return new Reply(200,JSON.writeValueAsString(envelope(fixture(wire))));}
    static void fails(Problem problem,Consumer<Map<String,Object>> mutate) {
        var calls=new AtomicInteger();
        try(var sdk=offline(w->{calls.incrementAndGet();var body=envelope(fixture(w));mutate.accept(body);return new Reply(200,JSON.writeValueAsString(body));})) {
            var e=assertThrows(Rejected.class,()->sdk.evaluate(first(),TIMEOUT));assertEquals(problem,e.problem);
            assertNull(e.getCause());assertFalse(e.toString().contains("PRIVATE_SENTINEL"));
            assertEquals(1,calls.get());assertEquals(1,sdk.accounting().attempts());assertEquals(0,sdk.accounting().known());
            assertEquals(Problem.CLOSED,assertThrows(Rejected.class,()->sdk.evaluate(first(),TIMEOUT)).problem);
        }
    }
    static void writeImmutable(String name,Object value) throws Exception {
        Files.createDirectories(BASE);Path path=BASE.resolve(name);String raw=JSON.writeValueAsString(value);
        if(Files.exists(path))assertEquals(raw,Files.readString(path),"Existing SDK evidence preserved");
        else Files.writeString(path,raw,StandardOpenOption.CREATE_NEW);
    }

    @Test void fixedSeventeenRequestsUseActualSdkCodecAndBoundedSyntheticMemoryResponses() throws Exception {
        var captured=new ArrayList<String>();var results=new ArrayList<Map<String,Object>>();Accounting accounting;
        try(var sdk=offline(w->{captured.add(w);return success(w);})) {
            for(String batch:DATA.requests().keySet()) {
                var r=sdk.evaluate(batch,TIMEOUT);assertEquals("MEMORY_SDK_DECODED_BOUND_NOT_ENTAILED",r.state());
                String wire=captured.get(captured.size()-1);assertEquals(JSON.readTree(DATA.requests().get(batch)),JSON.readTree(wire));
                assertEquals(JSON.readTree(DATA.fixtures().get(batch)),JSON.readTree(r.raw()));
                results.add(object("batchId",batch,"origin","TEST_SYNTHETIC_MEMORY_SDK","wire",wire,"raw",r.raw(),"usage",r.usage()));
            }
            accounting=sdk.accounting();
        }
        assertEquals(17,captured.size());assertEquals(17,accounting.attempts());assertEquals(1,accounting.clients());
        assertEquals(17,accounting.known());assertEquals(0,accounting.unknown());assertEquals(166725,accounting.contextUtf16());
        assertTrue(accounting.contextUtf16()<=MAX_CONTEXT_UTF16);assertTrue(accounting.wireBytes()<=2097152);
        assertTrue(accounting.simulatedInputProxy()+2*accounting.simulatedOutputAllowance()<=2000000);
        assertEquals(1700,accounting.input());assertEquals(340,accounting.cached());assertEquals(850,accounting.output());
        assertEquals(170,accounting.reasoning());assertEquals(0,accounting.providerCalls());assertFalse(accounting.meaningCertified());
        writeImmutable("sdk-replay.json",results);
        writeImmutable("sdk-accounting.json",object("protocol",PROTOCOL,"sdkVersion","4.105.0","origin","TEST_SYNTHETIC_MEMORY_ONLY",
                "accounting",accounting,"fullDeclarationValidation","PYTHON_POST_SDK_REQUIRED","providerCalls",0,
                "semanticQuality","UNJUDGED","accuracy",null,"applicationEligible",false,"meaningCertified",false,"wholeRequestVerified",false));
    }
    @Test void strictWireKeepsAllContextSchemaAndTransportFlags() throws Exception {
        var p=parameters(DATA.requests().get(first()));
        var actual=JSON.readTree(com.openai.core.ObjectMappers.jsonMapper().writeValueAsBytes(p._body()));
        assertEquals(JSON.readTree(DATA.requests().get(first())),actual);
        EvidenceSdkAdapterTest.strictObjects(actual.get("text").get("format").get("schema"));
        for(var field:List.of("store","background","stream"))assertFalse(actual.get(field).asBoolean());
        assertFalse(actual.has("tools"));assertFalse(actual.has("previous_response_id"));assertEquals(4096,actual.get("max_output_tokens").asInt());
    }
    @Test void tamperedFlagsOrSchemaFailTypedWireEquality() {
        var body=JSON.convertValue(JSON.readTree(DATA.requests().get(first())),Map.class);
        body.put("store",true);assertThrows(Rejected.class,()->parameters(JSON.writeValueAsString(body)));
    }
    @Test void invalidBatchTimeoutAndClosedCallsNeverConstructSdk() {
        for(var timeout:List.of(Duration.ZERO,Duration.ofSeconds(-1),Duration.ofSeconds(21))) {
            try(var sdk=offline(w->{fail("No memory dispatch");return null;})) {
                assertEquals(Problem.INPUT,assertThrows(Rejected.class,()->sdk.evaluate(first(),timeout)).problem);
                assertEquals(0,sdk.accounting().clients());assertEquals(0,sdk.accounting().attempts());
            }
        }
        try(var sdk=offline(w->{fail("No memory dispatch");return null;})) {
            assertEquals(Problem.INPUT,assertThrows(Rejected.class,()->sdk.evaluate("D15-B01",TIMEOUT)).problem);
            assertEquals(0,sdk.accounting().clients());
        }
        var sdk=offline(SemanticBoundaryMemorySdkTest::success);sdk.close();
        assertEquals(Problem.CLOSED,assertThrows(Rejected.class,()->sdk.evaluate(first(),TIMEOUT)).problem);
    }
    @Test void successfulBatchCannotBeReplayedOrCountedTwice() {
        var calls=new AtomicInteger();try(var sdk=offline(w->{calls.incrementAndGet();return success(w);})) {
            sdk.evaluate(first(),TIMEOUT);var before=sdk.accounting();
            assertEquals(Problem.LIMIT,assertThrows(Rejected.class,()->sdk.evaluate(first(),TIMEOUT)).problem);
            assertEquals(before,sdk.accounting());assertEquals(1,calls.get());
        }
    }
    @Test void rateLimitAndProviderErrorsNeverRetryAndDoNotExposeBodies() {
        for(int status:List.of(429,500)) {
            var calls=new AtomicInteger();try(var sdk=offline(w->{calls.incrementAndGet();return new Reply(status,"{\"error\":{\"message\":\"PRIVATE_SENTINEL\",\"type\":\"test\"}}");})) {
                var e=assertThrows(Rejected.class,()->sdk.evaluate(first(),TIMEOUT));
                assertEquals(status==429?Problem.RATE_LIMITED:Problem.PROVIDER_ERROR,e.problem);
                assertEquals(1,calls.get());assertNull(e.getCause());assertFalse(e.toString().contains("PRIVATE_SENTINEL"));
            }
        }
    }
    @Test void missingOrInvalidUsageFailsWithoutCountingSuccessfulUsage() {
        fails(Problem.USAGE,b->b.remove("usage"));
        fails(Problem.USAGE,b->b.put("usage",EvidenceSdkAdapterTest.usage(100,101,50,10,150)));
        fails(Problem.USAGE,b->b.put("usage",EvidenceSdkAdapterTest.usage(100,20,50,51,150)));
        fails(Problem.USAGE,b->b.put("usage",EvidenceSdkAdapterTest.usage(100,20,50,10,151)));
    }
    @Test void wrongModelIncompleteRefusalAndMultipleMessagesAreRejected() {
        fails(Problem.MODEL,b->b.put("model","unexpected-model"));
        fails(Problem.RESPONSE,b->b.put("status","incomplete"));
        fails(Problem.RESPONSE,b->b.put("output",List.of(object("id","msg_refusal","type","message","role","assistant","status","completed",
                "content",List.of(object("type","refusal","refusal","PRIVATE_SENTINEL"))))));
        fails(Problem.RESPONSE,b->{var out=(List<?>)b.get("output");b.put("output",List.of(out.get(0),out.get(0)));});
    }
    @Test void wrongFingerprintAndCrossCandidateSnapshotAreRejected() {
        try(var sdk=offline(w->{var body=DATA.fixtures().get(first()).replace(JSON.readTree(DATA.fixtures().get(first())).get("fingerprint").asString(),"0".repeat(64));
            return new Reply(200,JSON.writeValueAsString(envelope(body)));})) {
            assertEquals(Problem.BINDING,assertThrows(Rejected.class,()->sdk.evaluate(first(),TIMEOUT)).problem);
        }
        try(var sdk=offline(w->{
            var body=JSON.convertValue(JSON.readTree(fixture(w)),Map.class);var rows=(List<Map<String,Object>>)body.get("judgments");
            rows.get(0).put("snapshotSha256",rows.get(1).get("snapshotSha256"));
            return new Reply(200,JSON.writeValueAsString(envelope(JSON.writeValueAsString(body))));})) {
            assertEquals(Problem.BINDING,assertThrows(Rejected.class,()->sdk.evaluate(first(),TIMEOUT)).problem);
        }
    }
    @Test void malformedOversizedAndMultibyteRepliesAreBounded() {
        for(String reply:List.of("not-json","x".repeat(MAX_HTTP_BYTES+1),"가".repeat(100000))) {
            try(var sdk=offline(w->new Reply(200,reply))) {
                assertEquals(Problem.RESPONSE,assertThrows(Rejected.class,()->sdk.evaluate(first(),TIMEOUT)).problem);
            }
        }
    }
    @Test void timeoutRetainsAttemptAndCannotCommitLateResponse() {
        var calls=new AtomicInteger();var release=new CountDownLatch(1);
        try(var sdk=offline(w->{int n=calls.incrementAndGet();if(n==2)try{release.await();}catch(InterruptedException ignored){}return success(w);})) {
            sdk.evaluate(first(),TIMEOUT);
            assertEquals(Problem.TIMEOUT,assertThrows(Rejected.class,()->sdk.evaluate(second(),Duration.ofMillis(500))).problem);
            release.countDown();assertEquals(2,sdk.accounting().attempts());assertEquals(1,sdk.accounting().known());
            assertEquals(1,sdk.accounting().unknown());assertEquals(Problem.CLOSED,assertThrows(Rejected.class,()->sdk.evaluate(second(),TIMEOUT)).problem);
        }finally{release.countDown();}
    }
    @Test void concurrentCallIsRejectedAndOriginalCallCanFinish() throws Exception {
        var entered=new CountDownLatch(1);var release=new CountDownLatch(1);var executor=Executors.newSingleThreadExecutor();
        try(var sdk=offline(w->{entered.countDown();try{release.await();}catch(InterruptedException ignored){}return success(w);})) {
            var task=executor.submit(()->sdk.evaluate(first(),TIMEOUT));assertTrue(entered.await(10,TimeUnit.SECONDS));
            assertEquals(Problem.BUSY,assertThrows(Rejected.class,()->sdk.evaluate(second(),TIMEOUT)).problem);
            release.countDown();assertNotNull(task.get(10,TimeUnit.SECONDS));assertEquals(1,sdk.accounting().known());
        }finally{release.countDown();executor.shutdownNow();}
    }
    @Test void closeDuringMemoryResponsePreventsSuccessfulCommit() throws Exception {
        var entered=new CountDownLatch(1);var release=new CountDownLatch(1);var executor=Executors.newSingleThreadExecutor();
        var sdk=offline(w->{entered.countDown();try{release.await();}catch(InterruptedException ignored){}return success(w);});
        try {
            var task=executor.submit(()->sdk.evaluate(first(),TIMEOUT));assertTrue(entered.await(10,TimeUnit.SECONDS));
            sdk.close();release.countDown();assertThrows(ExecutionException.class,()->task.get(10,TimeUnit.SECONDS));
            assertEquals(0,sdk.accounting().known());assertEquals(Problem.CLOSED,assertThrows(Rejected.class,()->sdk.evaluate(first(),TIMEOUT)).problem);
        }finally{release.countDown();sdk.close();executor.shutdownNow();}
    }
    @Test void interruptedCallerFailsBeforeSdkAndPreservesInterrupt() {
        try(var sdk=offline(w->{fail("No dispatch");return null;})) {
            Thread.currentThread().interrupt();
            try{assertEquals(Problem.INTERRUPTED,assertThrows(Rejected.class,()->sdk.evaluate(first(),TIMEOUT)).problem);assertTrue(Thread.currentThread().isInterrupted());}
            finally{Thread.interrupted();}
            assertEquals(0,sdk.accounting().clients());assertEquals(0,sdk.accounting().attempts());
        }
    }
    @Test void wrongPlanBytesCannotPassHashGate() throws Exception {
        Path folder=BASE.resolve("test-work");Files.createDirectories(folder);Path temp=Files.createTempFile(folder,"pin-",".json");
        try {Files.writeString(temp,"changed");assertEquals(Problem.INPUT,assertThrows(Rejected.class,()->pinned(temp,"0".repeat(64))).problem);}
        finally{Files.deleteIfExists(temp);}
    }
}
