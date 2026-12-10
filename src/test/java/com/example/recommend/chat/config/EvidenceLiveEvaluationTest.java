package com.example.recommend.chat.config;

import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static com.example.recommend.chat.config.EvidenceLiveEvaluation.*;
import static com.example.recommend.chat.config.EvidenceRunJournal.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunnerTest.*;
import static com.example.recommend.chat.config.EvidenceSdkAdapterTest.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static org.junit.jupiter.api.Assertions.*;

class EvidenceLiveEvaluationTest {
    static final Instant REVIEW_TIME=Instant.parse("2026-11-27T13:00:00Z");
    static final class Server implements AutoCloseable {
        final HttpServer server;final ExecutorService executor=Executors.newCachedThreadPool();
        final AtomicInteger requests=new AtomicInteger();final CountDownLatch headersSent=new CountDownLatch(1),release=new CountDownLatch(1);
        volatile int status=200;volatile boolean slowBody,redirect;
        volatile java.util.function.Function<String,String> response=EvidenceSdkAdapterTest::successForWire;
        Server() throws Exception {
            server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);server.setExecutor(executor);
            server.createContext("/",exchange->{
                requests.incrementAndGet();String wire=new String(exchange.getRequestBody().readAllBytes(),StandardCharsets.UTF_8);
                try {
                    exchange.getResponseHeaders().set("Content-Type","application/json");exchange.getResponseHeaders().set("x-should-retry","true");
                    if(redirect)exchange.getResponseHeaders().set("Location","/should-not-be-followed");
                    if(slowBody){exchange.sendResponseHeaders(200,0);exchange.getResponseBody().write('{');exchange.getResponseBody().flush();headersSent.countDown();release.await(5,TimeUnit.SECONDS);}
                    else {byte[] body=response.apply(wire).getBytes(StandardCharsets.UTF_8);exchange.sendResponseHeaders(status,body.length);exchange.getResponseBody().write(body);}
                }catch(InterruptedException e){Thread.currentThread().interrupt();}catch(java.io.IOException ignored){}
                finally{exchange.close();}
            });server.start();
        }
        Gateway gateway(){return Gateway.loopback(server.getAddress().getPort());}
        public void close(){release.countDown();server.stop(0);executor.shutdownNow();}
    }
    static Prepared tiny(int count) {
        var p=plan(count);var quotes=new ArrayList<Quote>();
        for(var b:p.batches()) {
            byte[] bytes=wire(new Call(b.id(),b.context().requestJson(),4096,Duration.ofSeconds(20)));
            quotes.add(new Quote(b.id(),hash(new String(bytes,StandardCharsets.UTF_8)),bytes.length,bytes.length+16384L,4096,amount(bytes.length+16384L,4096).toPlainString()));
        }
        return new Prepared(p,new Header("EVIDENCE_LIVE_V1","TEST",hash("policy"),hash("plan"),hash("history"),"1.1838605","0.50",quotes));
    }
    @Test void reviewedFrozenPlanRunsAllTwentyBatchesThroughRealLoopbackSdkAndDurableJournal() throws Exception {
        var p=preflight(SOURCE,EXECUTION,REVIEW_TIME,"TEST");var dir=EvidenceRunJournalTest.directory();
        try(var server=new Server()) {
            var result=EvidenceLiveEvaluation.run(p,dir,server.gateway(),Limits.defaults());
            assertEquals("EVALUATION_COMPLETE_CONTRACT_ONLY",result.status());assertEquals(20,server.requests.get());assertEquals(20,result.localHttpCallsStarted());
            assertEquals(20,result.accounting().attempts());assertEquals(20,result.accounting().usageKnown());assertEquals(0,result.accounting().usageUnknown());
            assertEquals(73,result.batches().stream().mapToInt(b->b.checked().deferredIds().size()).sum());assertEquals(0,result.unattemptedBatches());
            assertFalse(result.applicationEligible());assertFalse(result.meaningCertified());assertEquals("UNJUDGED",result.semanticQuality());
            var out=Path.of("target/evidence-live-20261127");Files.createDirectories(out);
            Files.writeString(out.resolve("loopback-evaluation.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(result));
            assertThrows(Blocked.class,()->EvidenceLiveEvaluation.run(p,dir,server.gateway(),Limits.defaults()));assertEquals(20,server.requests.get());
        }
    }
    @Test void staleOrFuturePriceReviewBlocksBeforeInputReadsOrTransport() throws Exception {
        Path a=EvidenceRunJournalTest.directory(),b=EvidenceRunJournalTest.directory();
        var content=Files.readString(SOURCE.resolve(POLICY));
        for(var root:List.of(a,b)){Files.createDirectories(root.resolve(POLICY).getParent());Files.writeString(root.resolve(POLICY),content);}
        for(var now:List.of(Instant.parse("2026-11-26T00:00:00Z"),Instant.parse("2026-11-29T00:00:00Z")))
            assertEquals("PRICE_REVIEW_REQUIRED",assertThrows(Stop.class,()->preflight(a,b,now,"TEST")).code);
    }
    @Test void extraPriorRunOrChangedAccountingCannotUseTheOldCumulativeTotal() throws Exception {
        for(boolean extra:List.of(true,false)) {
            Path a=EvidenceRunJournalTest.directory(),b=EvidenceRunJournalTest.directory();var pins=new LinkedHashMap<String,Object>();
            for(int n=0;n<10;n++) {
                String path="target/history/pilot-"+n+".json";
                String body=JSON.writeValueAsString(object("model",extra?"gpt-6-luna":"wrong-model","reservationEstimateUsd",0.11838605));pins.put(path,hash(body));
                for(var root:List.of(a,b)){Files.createDirectories(root.resolve(path).getParent());Files.writeString(root.resolve(path),body);}
            }
            var policy=object("protocol","EVIDENCE_LIVE_V1","model","gpt-6-luna","approvedUsd","3","priorReservedUsd","1.1838605","capUsd","0.50",
                    "pricing",object("checkedAtUtc","2026-11-27T12:00:00Z","expiresAtUtc","2026-11-28T12:00:00Z","reserveInput","0.55","reserveOutput","0.825"),
                    "inputsSha256",Map.of(),"priorReports",pins);
            for(var root:List.of(a,b)) {Files.createDirectories(root.resolve(POLICY).getParent());Files.writeString(root.resolve(POLICY),JSON.writeValueAsString(policy));
                if(extra)Files.writeString(root.resolve("target/history/live-99.json"),"{}");}
            assertEquals(extra?"HISTORY_SCOPE_CHANGED":"HISTORY_INVALID",assertThrows(Stop.class,()->preflight(a,b,REVIEW_TIME,"TEST")).code);
        }
    }
    @Test void providerErrorsRetainReservationAndStopWithoutRetryOrSensitiveExceptionOutput() throws Exception {
        for(int code:List.of(429,500,503))try(var server=new Server()) {
            server.status=code;server.response=wire->"{\"error\":{\"message\":\"PRIVATE_SENTINEL\",\"type\":\"server_error\"}}";
            var result=EvidenceLiveEvaluation.run(tiny(5),EvidenceRunJournalTest.directory(),server.gateway(),Limits.defaults());
            assertEquals(code==429?"STOPPED_RATE_LIMITED":"STOPPED_PROVIDER_ERROR",result.status());assertEquals(1,server.requests.get());
            assertEquals(1,result.accounting().usageUnknown());assertEquals(1,result.unattemptedBatches());assertFalse(JSON.writeValueAsString(result).contains("PRIVATE_SENTINEL"));
            assertTrue(new java.math.BigDecimal(result.accounting().sessionReservedUsd()).signum()>0);
        }
    }
    @Test void invalidUsageRefusalTruncationAndForgedEvidenceNeverBecomeCheckedRecommendations() throws Exception {
        for(String kind:List.of("usage","refusal","truncated","fingerprint"))try(var server=new Server()) {
            server.response=wire->{var body=envelope(textForWire(wire));
                switch(kind) {
                    case "usage"->body.put("usage",usage(100,101,50,0,150));
                    case "refusal"->body.put("output",List.of(object("id","msg","type","message","role","assistant","status","completed","content",List.of(object("type","refusal","refusal","PRIVATE_SENTINEL")))));
                    case "truncated"->body.put("status","incomplete");
                    default->body=envelope(textForWire(wire).replace(JSON.readTree(textForWire(wire)).get("fingerprint").asString(),"0".repeat(64)));
                }return JSON.writeValueAsString(body);};
            var result=EvidenceLiveEvaluation.run(tiny(1),EvidenceRunJournalTest.directory(),server.gateway(),Limits.defaults());
            assertTrue(result.status().startsWith("STOPPED_"));assertNull(result.batches().get(0).checked());assertFalse(result.meaningCertified());assertEquals(1,server.requests.get());
            assertEquals(kind.equals("usage")?0:1,result.accounting().usageKnown());assertFalse(JSON.writeValueAsString(result).contains("PRIVATE_SENTINEL"));
        }
    }
    @Test void cancelClosesTheActualOkHttpCallWhileReadingASlowResponseBody() throws Exception {
        try(var server=new Server();var gateway=server.gateway()) {
            server.slowBody=true;var p=tiny(1);var q=p.header().quotes().get(0);gateway.arm(q);
            var executor=Executors.newSingleThreadExecutor();
            try {
                var future=executor.submit(()->gateway.create(new Call(p.plan().batches().get(0).id(),p.plan().batches().get(0).context().requestJson(),4096,Duration.ofSeconds(20))));
                assertTrue(server.headersSent.await(3,TimeUnit.SECONDS));gateway.cancel();assertTrue(gateway.awaitTermination());
                var e=assertThrows(ExecutionException.class,()->future.get(2,TimeUnit.SECONDS));assertTrue(e.getCause() instanceof Stop);assertEquals(1,server.requests.get());
            }finally{executor.shutdownNow();}
        }
    }
    @Test void timeoutRetainsUnknownReservationAndLatePeerCannotChangeTheJournal() throws Exception {
        try(var server=new Server()) {
            server.slowBody=true;var dir=EvidenceRunJournalTest.directory();var limits=new Limits(20,196608,4096,2000000,Duration.ofMillis(500),Duration.ofSeconds(3));
            long start=System.nanoTime();var result=EvidenceLiveEvaluation.run(tiny(5),dir,server.gateway(),limits);
            assertTrue(Duration.ofNanos(System.nanoTime()-start).compareTo(Duration.ofSeconds(3))<0);
            assertTrue(result.status().contains("OUTCOME_UNKNOWN"));assertEquals(1,result.accounting().usageUnknown());assertEquals(1,result.unattemptedBatches());assertEquals(1,server.requests.get());
            var before=Files.readString(dir.resolve("journal.jsonl"));server.release.countDown();
            assertEquals(before,Files.readString(dir.resolve("journal.jsonl")));assertEquals("UNKNOWN",result.accounting().actualBilledUsd());
        }
    }
    @Test void redirectsAndOversizedRawBodiesAreRejectedWithoutFurtherRequests() throws Exception {
        for(boolean redirect:List.of(true,false))try(var server=new Server()) {
            if(redirect){server.status=302;server.redirect=true;server.response=wire->"{}";}
            else server.response=wire->"x".repeat(262145);
            var result=EvidenceLiveEvaluation.run(tiny(1),EvidenceRunJournalTest.directory(),server.gateway(),Limits.defaults());
            assertTrue(result.status().startsWith("STOPPED_"));assertEquals(1,server.requests.get());assertEquals(1,result.accounting().usageUnknown());
        }
    }
    @Test void existingCeilingCanOnlyLowerTheFixedCapAndMustCoverTheReviewedPlan() {
        var p=tiny(1);assertEquals("0.40",withCeiling(p,"0.40").header().capUsd());
        assertEquals("0.50",withCeiling(p,"2").header().capUsd());
        for(String bad:List.of("0","-1","NaN","Infinity","0.000001","4"))assertThrows(Stop.class,()->withCeiling(p,bad));
    }
}
