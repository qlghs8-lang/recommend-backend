package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.time.*;
import java.util.*;
import static com.example.recommend.chat.config.EvidenceSingleQuoteEvaluation.*;
import static com.example.recommend.chat.config.EvidenceSingleQuoteJournal.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunnerTest.*;
import static com.example.recommend.chat.config.EvidenceSdkAdapterTest.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static org.junit.jupiter.api.Assertions.*;

class EvidenceSingleQuoteEvaluationTest {
    static final Instant REVIEW_TIME=reviewTime();
    private static Instant reviewTime(){
        try{return Instant.parse(JSON.readTree(Files.readString(SOURCE.resolve(POLICY))).get("pricing").get("checkedAtUtc").asString()).plusSeconds(1);}
        catch(Exception ignored){throw new AssertionError("Missing public pricing review");}
    }
    static Prepared tiny(int count){
        var p=plan(count);var quotes=new ArrayList<Quote>();
        for(var b:p.batches()){
            var bytes=wire(new Call(b.id(),b.context().requestJson(),4096,Duration.ofSeconds(20)));
            quotes.add(new Quote(b.id(),hash(new String(bytes,StandardCharsets.UTF_8)),bytes.length,bytes.length+16384L,4096,amount(bytes.length+16384L,4096).toPlainString()));
        }
        return new Prepared(p,new Header("EVIDENCE_SINGLE_QUOTE_V1","TEST",hash("policy"),hash("plan"),hash("history"),"1.345262950","0.50",quotes));
    }
    static Gateway gateway(EvidenceLiveEvaluationTest.Server server){return Gateway.loopback(server.server.getAddress().getPort());}
    @Test void fullFrozenPlanUsesUnchangedWireAndIncludesTheFailedRunReservation() throws Exception {
        var p=preflight(SOURCE,EXECUTION,REVIEW_TIME,"TEST");var before=Files.readString(EvidenceLiveEvaluation.CANONICAL_JOURNAL.resolve("journal.jsonl"));
        try(var server=new EvidenceLiveEvaluationTest.Server()){
            var dir=EvidenceSingleQuoteJournalTest.directory();var r=EvidenceSingleQuoteEvaluation.run(p,dir,gateway(server),EvidenceSingleQuoteEvaluation.Limits.defaults());
            assertEquals("EVALUATION_COMPLETE_CONTRACT_ONLY",r.status());assertEquals(20,server.requests.get());
            assertEquals(new java.math.BigDecimal("1.345262950").add(new java.math.BigDecimal(r.accounting().sessionReservedUsd())),new java.math.BigDecimal(r.accounting().cumulativeReservedUsd()));assertEquals(20,r.accounting().usageKnown());
            assertEquals(73,r.batches().stream().mapToInt(b->b.checked().deferredIds().size()).sum());
            assertTrue(r.batches().stream().allMatch(b->b.diagnostic()==null&&b.rejectedResponse()==null));
            assertFalse(r.meaningCertified());assertFalse(r.applicationEligible());assertEquals("UNJUDGED",r.semanticQuality());
            Files.writeString(Path.of("target/evidence-single-quote-20261127/loopback-evaluation.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(r));
            assertThrows(Blocked.class,()->EvidenceSingleQuoteEvaluation.run(p,dir,gateway(server),EvidenceSingleQuoteEvaluation.Limits.defaults()));assertEquals(20,server.requests.get());
        }
        assertEquals(before,Files.readString(EvidenceLiveEvaluation.CANONICAL_JOURNAL.resolve("journal.jsonl")));
    }
    @Test void rejectedResponseHasSafeDiagnosticsAndBoundedReplayablePublicText() throws Exception {
        try(var server=new EvidenceLiveEvaluationTest.Server()){
            server.response=wire->{var body=unknownBody(new Call("SYNTH",JSON.readTree(wire).get("input").get(0).get("content").asString(),4096,Duration.ofSeconds(20)));
                EvidenceUnionPrototypeTest.rows(body).get(0).put("evidence",List.of(object("field","OVERVIEW","quote","not in public snapshot")));
                return JSON.writeValueAsString(envelope(JSON.writeValueAsString(body)));};
            var p=tiny(5);var r=EvidenceSingleQuoteEvaluation.run(p,EvidenceSingleQuoteJournalTest.directory(),gateway(server),EvidenceSingleQuoteEvaluation.Limits.defaults());
            assertEquals("STOPPED_CONTRACT_OR_SNAPSHOT_INVALID",r.status());assertEquals(1,server.requests.get());assertEquals(1,r.unattemptedBatches());
            var b=r.batches().get(0);assertEquals(EvidenceContractDiagnostics.Code.QUOTE_NOT_VISIBLE,b.diagnostic().code());
            assertTrue(b.rejectedResponse().length()<=65536);assertEquals(hash(b.rejectedResponse()),r.accounting().outcomes().get(0).responseSha256());
            var batch=p.plan().batches().get(0);assertEquals(b.diagnostic(),EvidenceContractDiagnostics.inspect(batch.context(),b.rejectedResponse(),batch.currentCatalog().get()).failure());
            assertNull(b.checked());assertEquals(1,r.accounting().usageKnown());
            Files.writeString(Path.of("target/evidence-single-quote-20261127/rejection-replay.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(r));
        }
    }
    @Test void providerErrorsAndInvalidUsageNeverCaptureRawProviderErrorsOrRetry() throws Exception {
        for(int code:List.of(429,500))try(var server=new EvidenceLiveEvaluationTest.Server()){
            server.status=code;server.response=w->"{\"error\":{\"message\":\"PRIVATE_SENTINEL\",\"type\":\"server_error\"}}";
            var r=EvidenceSingleQuoteEvaluation.run(tiny(5),EvidenceSingleQuoteJournalTest.directory(),gateway(server),EvidenceSingleQuoteEvaluation.Limits.defaults());
            assertEquals(code==429?"STOPPED_RATE_LIMITED":"STOPPED_PROVIDER_ERROR",r.status());assertEquals(1,server.requests.get());
            assertNull(r.batches().get(0).rejectedResponse());assertFalse(JSON.writeValueAsString(r).contains("PRIVATE_SENTINEL"));
            assertEquals(1,r.accounting().usageUnknown());
        }
        try(var server=new EvidenceLiveEvaluationTest.Server()){
            server.response=w->{var b=envelope(textForWire(w));b.put("usage",usage(10,20,50,0,60));return JSON.writeValueAsString(b);};
            var r=EvidenceSingleQuoteEvaluation.run(tiny(1),EvidenceSingleQuoteJournalTest.directory(),gateway(server),EvidenceSingleQuoteEvaluation.Limits.defaults());
            assertEquals("STOPPED_USAGE_INVALID",r.status());assertNull(r.batches().get(0).rejectedResponse());assertEquals(1,server.requests.get());
        }
    }
    @Test void timeoutRetainsReservationAndUnknownUsageWithNoLateResult() throws Exception {
        try(var server=new EvidenceLiveEvaluationTest.Server()){
            server.slowBody=true;var dir=EvidenceSingleQuoteJournalTest.directory();
            var r=EvidenceSingleQuoteEvaluation.run(tiny(5),dir,gateway(server),new EvidenceSingleQuoteEvaluation.Limits(20,196608,4096,2000000,Duration.ofMillis(500),Duration.ofSeconds(3)));
            assertTrue(r.status().contains("OUTCOME_UNKNOWN"));assertEquals(1,r.accounting().usageUnknown());assertEquals(1,server.requests.get());
            var before=Files.readString(dir.resolve("journal.jsonl"));server.release.countDown();assertEquals(before,Files.readString(dir.resolve("journal.jsonl")));
        }
    }
    @Test void changedPriorReceiptFailsBeforeNewCallsAndExistingCeilingOnlyLowers(){
        var policy=JSON.readTree("{\"priorRun\":{\"journal.jsonl\":\""+"0".repeat(64)+"\",\"result.json\":\""+"0".repeat(64)+"\"}}");
        assertEquals("PRIOR_RUN_DRIFT",assertThrows(Stop.class,()->verifiedPrior(SOURCE,policy,"0".repeat(64))).code);
        assertEquals("0.40",withCeiling(tiny(1),"0.40").header().capUsd());
        for(String s:List.of("0","4","NaN","0.000001"))assertThrows(Stop.class,()->withCeiling(tiny(1),s));
        assertEquals("PRICE_REVIEW_REQUIRED",assertThrows(Stop.class,()->preflight(SOURCE,EXECUTION,REVIEW_TIME.plus(Duration.ofHours(24)),"TEST")).code);
    }
    @Test void currentPriceReviewRejectsFutureExpiredOverlongAndChangedRatesBeforeLegacyReplay(){
        var checked=Instant.parse("2026-11-28T18:06:09Z");
        for(var kind:List.of("future","expired","long","input","output","malformed","empty")){
            var price=object("checkedAtUtc",checked.toString(),"expiresAtUtc",checked.plus(Duration.ofHours(24)).toString(),
                    "reserveInput","0.55","reserveOutput","0.825");
            var now=checked.plusSeconds(1);
            switch(kind){
                case "future"->now=checked.minusSeconds(1);
                case "expired"->now=checked.plus(Duration.ofHours(24));
                case "long"->price.put("expiresAtUtc",checked.plus(Duration.ofHours(25)).toString());
                case "input"->price.put("reserveInput","0.01");
                case "output"->price.put("reserveOutput","0.01");
                case "malformed"->price.put("checkedAtUtc","invalid");
                default->price.clear();
            }
            var current=now;var node=JSON.readTree(JSON.writeValueAsString(price));
            assertEquals("PRICE_REVIEW_REQUIRED",assertThrows(Stop.class,()->verifyPricing(node,current)).code,kind);
        }
        var valid=JSON.readTree(JSON.writeValueAsString(object("checkedAtUtc",checked.toString(),"expiresAtUtc",checked.plus(Duration.ofHours(24)).toString(),"reserveInput","0.55","reserveOutput","0.825")));
        assertDoesNotThrow(()->verifyPricing(valid,checked));
        assertDoesNotThrow(()->verifyPricing(valid,checked.plus(Duration.ofHours(24)).minusNanos(1)));
    }
}
