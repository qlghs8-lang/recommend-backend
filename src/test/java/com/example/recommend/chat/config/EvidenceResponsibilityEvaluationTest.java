package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import static com.example.recommend.chat.config.EvidenceResponsibilityEvaluation.*;
import static com.example.recommend.chat.config.EvidenceResponsibilityJournal.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.hash;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static com.example.recommend.chat.config.EvidenceEvaluationRunnerTest.object;
import static com.example.recommend.chat.config.CandidateRankingAuditTest.sha;
import static org.junit.jupiter.api.Assertions.*;

class EvidenceResponsibilityEvaluationTest {
    static Instant reviewTime() throws Exception{return Instant.parse(JSON.readTree(Files.readString(SOURCE.resolve(POLICY))).get("pricing").get("checkedAtUtc").asString()).plusSeconds(1);}
    static Prepared tiny(int count){return bind(EvidenceEvaluationRunnerTest.plan(count),"TEST",hash("policy"),hash("history"),"0.50");}
    static EvidenceLiveEvaluationTest.Server server() throws Exception {
        var s=new EvidenceLiveEvaluationTest.Server();s.response=w->EvidenceResponsibilitySdkAdapterTest.success(w).body();return s;
    }
    static Gateway gateway(EvidenceLiveEvaluationTest.Server s){return Gateway.loopback(s.server.getAddress().getPort());}
    @Test void fixedPreflightPinsCurrentHistoryAndSeventeenReservationsWithoutWritingPaid() throws Exception {
        var p=preflight(SOURCE,SOURCE,reviewTime(),"TEST");assertEquals(20,p.batches().size());assertEquals(3,p.header().steps().stream().filter(Step::serverOnly).count());
        var total=p.header().steps().stream().map(s->new java.math.BigDecimal(s.reservedUsd())).reduce(java.math.BigDecimal.ZERO,java.math.BigDecimal::add);
        assertEquals(new java.math.BigDecimal("0.292785900"),total);assertEquals(PRIOR,p.header().priorReservedUsd());
        assertEquals(new java.math.BigDecimal("1.994072100"),total.add(new java.math.BigDecimal(PRIOR)));
        assertFalse(Files.exists(CANONICAL_JOURNAL.resolve("journal.jsonl")));
        var out=Path.of("target/evidence-responsibility-live-20261129");Files.createDirectories(out);
        Files.writeString(out.resolve("prepared-plan.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(object("protocol",PROTOCOL,
                "header",p.header(),"fullPlanReservationProxyUsd",total.toPlainString(),"fullCumulativeProxyUsd",total.add(new java.math.BigDecimal(PRIOR)).toPlainString(),
                "providerCalls",0,"keyRead",false,"actualBilledUsd","UNKNOWN","semanticQuality","UNJUDGED","heldoutParsed",false)));
    }
    @Test void expiredFutureAndCrossCheckoutPolicyDriftFailBeforeAnyTransport() throws Exception {
        var now=reviewTime();assertEquals("PRICE_REVIEW_REQUIRED",assertThrows(Stop.class,()->preflight(SOURCE,SOURCE,now.minusSeconds(2),"TEST")).code);
        assertEquals("PRICE_REVIEW_REQUIRED",assertThrows(Stop.class,()->preflight(SOURCE,SOURCE,now.plus(Duration.ofHours(24)),"TEST")).code);
        var copy=Files.createTempDirectory(Path.of("target"),"split-policy-drift-");Files.createDirectories(copy.resolve(POLICY).getParent());
        Files.writeString(copy.resolve(POLICY),Files.readString(SOURCE.resolve(POLICY))+"\n");
        assertEquals("CHECKOUT_DRIFT",assertThrows(Stop.class,()->preflight(SOURCE,copy,now,"TEST")).code);
    }
    @Test void anExistingLowerCeilingCannotBeRaisedAndTinyCeilingsBlock() {
        var p=tiny(6);assertEquals("0.40",withCeiling(p,"0.40").header().capUsd());assertEquals("0.50",withCeiling(p,"3").header().capUsd());
        assertEquals("0.20",withCeiling(withCeiling(p,"0.20"),"0.40").header().capUsd());
        for(String value:List.of("0","4","NaN","0.000001"))assertThrows(Stop.class,()->withCeiling(p,value));
    }
    @Test void twentyBatchesIncludeThreeFreeBypassesAndDurableSeventeenCallAccounting() throws Exception {
        var p=preflight(SOURCE,SOURCE,reviewTime(),"TEST");var dir=EvidenceResponsibilityJournalTest.directory();
        try(var s=server()) {
            var r=EvidenceResponsibilityEvaluation.run(p,dir,gateway(s),Limits.defaults());assertEquals("EVALUATION_COMPLETE_CONTRACT_ONLY",r.status());
            assertEquals(20,r.batches().size());assertEquals(0,r.unattemptedBatches());assertEquals(17,s.requests.get());assertEquals(17,r.localHttpCallsStarted());
            assertEquals(3,r.accounting().bypasses());assertEquals(17,r.accounting().attempts());assertEquals(17,r.accounting().usageKnown());assertEquals(0,r.accounting().usageUnknown());
            assertEquals("0.292785900",r.accounting().sessionReservedUsd());assertEquals("1.994072100",r.accounting().cumulativeReservedUsd());
            long notRequested=r.batches().stream().flatMap(b->b.checked().candidates().stream()).filter(c->c.semanticDecision()==EvidenceResponsibilityContract.SemanticDecision.NOT_REQUESTED).count();
            long unknown=r.batches().stream().flatMap(b->b.checked().candidates().stream()).filter(c->c.semanticDecision()==EvidenceResponsibilityContract.SemanticDecision.UNKNOWN).count();
            assertEquals(12,notRequested);assertEquals(61,unknown);assertFalse(r.applicationEligible());assertFalse(r.meaningCertified());assertFalse(r.wholeRequestVerified());
            var journalBefore=Files.readString(dir.resolve("journal.jsonl"));
            assertThrows(Blocked.class,()->EvidenceResponsibilityEvaluation.run(p,dir,gateway(s),Limits.defaults()));assertEquals(17,s.requests.get());
            assertEquals(journalBefore,Files.readString(dir.resolve("journal.jsonl")));
            Files.writeString(Path.of("target/evidence-responsibility-live-20261129/loopback-evaluation.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(r));
        }
    }
    @Test void contractFailureRetainsKnownUsageAndBoundedPublicTextWithoutAutomaticRetry() throws Exception {
        try(var s=server()) {
            s.response=w->{var raw=JSON.readValue(EvidenceResponsibilitySdkAdapterTest.unknownForWire(w),Map.class);
                @SuppressWarnings("unchecked") var rows=(List<Map<String,Object>>)raw.get("judgments");
                rows.get(0).put("evidence",List.of(object("field","OVERVIEW","quote","invented")));
                return JSON.writeValueAsString(EvidenceSdkAdapterTest.envelope(JSON.writeValueAsString(raw)));};
            var r=EvidenceResponsibilityEvaluation.run(tiny(6),EvidenceResponsibilityJournalTest.directory(),gateway(s),Limits.defaults());
            assertEquals("STOPPED_CONTRACT_OR_SNAPSHOT_INVALID",r.status());assertEquals(1,s.requests.get());assertEquals(1,r.unattemptedBatches());
            assertEquals(1,r.accounting().usageKnown());assertNotNull(r.batches().get(0).rejectedPublicResponse());assertNull(r.batches().get(0).checked());
        }
    }
    @Test void providerErrorsAndInvalidUsageStopWithRetainedUnknownReservations() throws Exception {
        for(int status:List.of(429,503))try(var s=server()) {
            s.status=status;s.response=w->"{\"error\":{\"message\":\"PRIVATE_SENTINEL\",\"type\":\"server_error\"}}";
            var r=EvidenceResponsibilityEvaluation.run(tiny(6),EvidenceResponsibilityJournalTest.directory(),gateway(s),Limits.defaults());
            assertEquals(status==429?"STOPPED_RATE_LIMITED":"STOPPED_PROVIDER_ERROR",r.status());assertEquals(1,s.requests.get());
            assertEquals(1,r.accounting().usageUnknown());assertFalse(JSON.writeValueAsString(r).contains("PRIVATE_SENTINEL"));assertNull(r.batches().get(0).rejectedPublicResponse());
        }
        try(var s=server()) {
            s.response=w->{var body=EvidenceSdkAdapterTest.envelope(EvidenceResponsibilitySdkAdapterTest.unknownForWire(w));body.remove("usage");return JSON.writeValueAsString(body);};
            var r=EvidenceResponsibilityEvaluation.run(tiny(1),EvidenceResponsibilityJournalTest.directory(),gateway(s),Limits.defaults());
            assertTrue(r.status().contains("USAGE"));assertEquals(1,r.accounting().usageUnknown());assertEquals(1,s.requests.get());
        }
    }
    @Test void realLoopbackTimeoutKeepsReservationAndCannotApplyALateResult() throws Exception {
        try(var s=server()) {
            s.slowBody=true;var dir=EvidenceResponsibilityJournalTest.directory();
            var r=EvidenceResponsibilityEvaluation.run(tiny(6),dir,gateway(s),new Limits(Duration.ofMillis(500),Duration.ofSeconds(3)));
            assertTrue(r.status().contains("OUTCOME_UNKNOWN"));assertEquals(1,r.accounting().usageUnknown());assertEquals(1,s.requests.get());
            assertTrue(r.accounting().outcomes().get(0).cancelRequested());var before=Files.readString(dir.resolve("journal.jsonl"));s.release.countDown();
            assertEquals(before,Files.readString(dir.resolve("journal.jsonl")));assertEquals(1,r.unattemptedBatches());
        }
    }
    @Test void serverOnlySnapshotReadIsAlsoBoundedAndCannotReserveOrDispatch() throws Exception {
        var c=EvidenceEvaluationRunnerTest.input("SERVER",1);var entered=new CountDownLatch(1);var release=new CountDownLatch(1);
        var serverInput=new EvidenceEvaluationRunner.CaseInput(c.id(),"영화",com.example.recommend.chat.service.RecommendationCriteria.NONE,
                c.baseline(),c.expansion(),c.initialCatalog(),()->{entered.countDown();try{release.await();}catch(InterruptedException e){Thread.currentThread().interrupt();}return c.initialCatalog();});
        var p=bind(EvidenceEvaluationRunner.prepare(List.of(serverInput)),"TEST",hash("policy"),hash("plan"),"0.50");
        try(var s=server()) {
            var r=EvidenceResponsibilityEvaluation.run(p,EvidenceResponsibilityJournalTest.directory(),gateway(s),new Limits(Duration.ofMillis(200),Duration.ofSeconds(2)));
            assertEquals("STOPPED_SERVER_TIMEOUT",r.status());assertEquals(0,r.accounting().attempts());assertEquals(0,s.requests.get());assertEquals("0",r.accounting().sessionReservedUsd());
            assertTrue(entered.await(1,TimeUnit.SECONDS));
        }finally{release.countDown();}
    }
    @Test void providerFactoryRequiresExplicitLaunchAndLimitsRemainBounded() throws Exception {
        assertFalse(Boolean.getBoolean("evidenceResponsibilityV1"));assertEquals("EXPLICIT_LAUNCH_REQUIRED",assertThrows(Stop.class,()->Gateway.provider("synthetic-key")).code);
        assertThrows(Stop.class,()->new Limits(Duration.ofSeconds(21),Duration.ofSeconds(420)));
        assertThrows(Stop.class,()->new Limits(Duration.ofSeconds(20),Duration.ofSeconds(421)));
        assertThrows(Stop.class,()->new Limits(Duration.ZERO,Duration.ofSeconds(420)));
        var p=tiny(1);var live=bind(p.original(),"LIVE",p.header().policySha256(),p.header().historySha256(),"0.50");
        try(var s=server();var g=gateway(s)) {
            var dir=EvidenceResponsibilityJournalTest.directory();
            assertEquals("TRANSPORT_MODE_MISMATCH",assertThrows(Stop.class,()->EvidenceResponsibilityEvaluation.run(live,dir,g,Limits.defaults())).code);
            assertEquals(0,s.requests.get());assertFalse(Files.exists(dir.resolve("journal.jsonl")));
        }
    }
}
