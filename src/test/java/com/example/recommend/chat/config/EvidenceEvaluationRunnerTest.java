package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.service.RecommendationCriteria;
import org.junit.jupiter.api.Test;
import tools.jackson.databind.JsonNode;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.Supplier;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static com.example.recommend.chat.config.CandidateRankingAuditTest.sha;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;
import static org.junit.jupiter.api.Assertions.*;

/** Rehearsal accounting and lifecycle only. No provider or annotation-based meaning oracle. */
class EvidenceEvaluationRunnerTest {
    static final Path MANIFEST=Path.of("src/test/resources/chat/evidence-evaluation-v1.json");
    static final String MANIFEST_PIN="72e021e66b951c75c285f64f9e7274134e761d366f4cb0c5a5b1fb6466a413bd";
    static Map<String,Object> object(Object... values) {
        var result=new LinkedHashMap<String,Object>();for(int i=0;i<values.length;i+=2)result.put((String)values[i],values[i+1]);return result;
    }
    static CaseInput input(String id,int count) {
        var all=new LinkedHashMap<Long,CatalogCandidate>();var baseline=new ArrayList<Long>();var expansion=new ArrayList<Long>();
        for(long n=1;n<=count;n++) {
            all.put(n,new CatalogCandidate(n,n<=12?"해양 탐험":"해양","MOVIE","drama","2010-01-01","공개 탐험 기록",90,null));
            if(n<=12)baseline.add(n);else expansion.add(n);
        }
        var rules=new RecommendationCriteria(List.of(new RecommendationConstraint(TOPIC,"해양 탐험","해양 탐험",List.of("해양 탐험"))),Set.of(),Set.of(),false);
        return new CaseInput(id,"해양 탐험 이야기",rules,baseline,expansion,all,()->all);
    }
    static CaseInput current(CaseInput c,Supplier<Map<Long,CatalogCandidate>> supplier) {
        return new CaseInput(c.id(),c.question(),c.criteria(),c.baseline(),c.expansion(),c.initialCatalog(),supplier);
    }
    static Plan plan(int count) {return prepare(List.of(input("SYNTH",count)));}
    static Map<String,Object> unknownBody(Call call) {
        var request=JSON.readTree(call.requestJson());var rows=new ArrayList<Map<String,Object>>();
        for(var c:request.get("candidates")) {
            var groups=new ArrayList<Map<String,Object>>();
            for(var g:request.get("groups"))groups.add(object("index",g.get("index").asInt(),"decision","UNKNOWN",
                    "relationship","UNKNOWN","centrality","UNKNOWN","reason","모의 검사: 의미 판정 보류","evidence",List.of()));
            rows.add(object("id",c.get("id").asLong(),"decision","UNKNOWN","scope","UNCERTAIN",
                    "reason","합성 리허설이며 모델 판단이 아님","evidence",List.of(),"groups",groups));
        }
        return object("fingerprint",request.get("fingerprint").asString(),"judgments",rows);
    }
    static Completion unknown(Call call) {return new Completion(JSON.writeValueAsString(unknownBody(call)),false,new Usage(100,50));}
    static Report run(Plan p,Transport t) {return EvidenceEvaluationRunner.run(p,Mode.SYNTHETIC_REHEARSAL,false,t,Limits.defaults(),System::nanoTime);}
    static Limits shortTimeout() {return new Limits(20,196608,4096,2000000,Duration.ofMillis(200),Duration.ofSeconds(3));}

    @Test void batchesCoverEveryUnionCandidateOnceAndBindBothBatchAndParent() {
        var p=plan(24);assertEquals(6,p.batches().size());
        var ids=new ArrayList<Long>();var fingerprints=new HashSet<String>();
        for(var b:p.batches()) {
            assertEquals(4,b.context().request().candidates().size());
            ids.addAll(b.context().request().candidates().stream().map(CatalogCandidate::id).toList());
            assertEquals(p.cases().get(0).fingerprint(),b.parentFingerprint());
            assertNotEquals(b.parentFingerprint(),b.context().request().fingerprint());assertTrue(fingerprints.add(b.context().request().fingerprint()));
        }
        assertEquals(p.cases().get(0).candidateIds(),ids);
        var result=run(p,EvidenceEvaluationRunnerTest::unknown);
        assertEquals(24,result.unknown());assertEquals(1,result.casesWithCompleteContractCoverage());
        assertFalse(result.applicationEligible());assertFalse(result.meaningCertified());assertEquals("UNJUDGED",result.semanticQuality());
    }
    @Test void preparationRejectsDuplicateCasesOrOversizedScopeBeforeAnyDispatch() {
        var c=input("SYNTH",1);assertThrows(IllegalArgumentException.class,()->prepare(List.of(c,c)));
        assertThrows(IllegalArgumentException.class,()->prepare(Collections.nCopies(9,c)));
        var bad=new CaseInput("BAD",null,c.criteria(),c.baseline(),c.expansion(),c.initialCatalog(),c.currentCatalog());
        assertThrows(IllegalArgumentException.class,()->prepare(List.of(c,bad)));
        assertThrows(IllegalArgumentException.class,()->new Limits(21,196608,4096,2000000,Duration.ofSeconds(20),Duration.ofSeconds(120)));
    }
    @Test void prepareOnlyAndBothLiveFlagStatesNeverInvokeTransportOrReserveBudget() {
        var p=plan(1);var calls=new AtomicInteger();Transport t=call->{calls.incrementAndGet();return unknown(call);};
        assertEquals("PREPARED_NOT_RUN",EvidenceEvaluationRunner.run(p,Mode.PREPARE_ONLY,false,t,Limits.defaults(),()->0).status());
        for(boolean optIn:List.of(false,true)) {
            var report=EvidenceEvaluationRunner.run(p,Mode.LIVE,optIn,t,Limits.defaults(),()->0);
            assertEquals(optIn?"LIVE_ADAPTER_REQUIRED":"LIVE_DISABLED",report.status());assertEquals(0,report.reservedCostUnits());
            assertEquals(0,report.providerCalls());assertTrue(report.attempts().isEmpty());
        }
        assertEquals(0,calls.get());
    }
    @Test void emptyPoolIsExplicitAndCannotBecomeVacuousSuccessfulRehearsal() {
        var p=plan(0);var report=run(p,call->{fail("No request expected");return null;});
        assertEquals("NO_CALLABLE_BATCHES",report.status());assertEquals(1,report.emptyCases());
        assertEquals(0,report.casesWithCompleteContractCoverage());assertEquals(0,report.plannedBatches());
    }
    @Test void usageAccountingSeparatesKnownUnknownAndReservationWithoutRefunds() {
        var calls=new AtomicInteger();var report=run(plan(6),call->{
            var completion=unknown(call);return calls.incrementAndGet()==1?new Completion(completion.text(),false,null):completion;
        });
        assertEquals("TECHNICAL_REHEARSAL_COMPLETE",report.status());assertEquals(2,report.attempts().size());
        assertEquals(1,report.usageKnownAttempts());assertEquals(1,report.usageUnknownAttempts());
        assertEquals(8192,report.reservedOutputTokens());assertEquals(100,report.observedInputTokens());
        assertEquals(50,report.observedOutputTokens());assertEquals(200,report.observedCostUnits());
        assertEquals(report.attempts().stream().mapToLong(Attempt::reservedCostUnits).sum(),report.reservedCostUnits());
        assertEquals("UNKNOWN",report.actualBilledUsd());assertEquals(6,report.unknown());assertEquals(6,report.uncertainScope());
    }
    @Test void attemptCharacterAndSyntheticCostCapsStopBeforeNextDispatch() {
        var p=plan(6);int first=p.batches().get(0).context().requestJson().length();
        var limits=List.of(new Limits(1,196608,4096,2000000,Duration.ofSeconds(20),Duration.ofSeconds(120)),
                new Limits(20,first,4096,2000000,Duration.ofSeconds(20),Duration.ofSeconds(120)),
                new Limits(20,196608,4096,4L*first+4096+8192,Duration.ofSeconds(20),Duration.ofSeconds(120)));
        for(var cap:limits) {
            var calls=new AtomicInteger();var r=EvidenceEvaluationRunner.run(p,Mode.SYNTHETIC_REHEARSAL,false,call->{calls.incrementAndGet();return unknown(call);},cap,()->0);
            assertEquals("STOPPED_BUDGET",r.status());assertEquals(1,calls.get());assertEquals(1,r.unattemptedBatches());
            assertEquals(0,r.casesWithCompleteContractCoverage());
        }
        var blocked=EvidenceEvaluationRunner.run(p,Mode.SYNTHETIC_REHEARSAL,false,call->{fail();return null;},
                new Limits(20,196608,4096,1,Duration.ofSeconds(20),Duration.ofSeconds(120)),()->0);
        assertTrue(blocked.attempts().isEmpty());assertEquals(0,blocked.reservedCostUnits());
    }
    @Test void invalidUsageConsumesReservationAndStopsWithoutTrustingImpossibleCounters() {
        for(var usage:List.of(new Usage(-1,2),new Usage(1,4097),new Usage(Long.MAX_VALUE,2))) {
            var calls=new AtomicInteger();var r=run(plan(6),call->{calls.incrementAndGet();return new Completion(unknown(call).text(),false,usage);});
            assertEquals("STOPPED_USAGE_INVALID",r.status());assertEquals(1,calls.get());assertTrue(r.reservedCostUnits()>0);
            assertEquals(0,r.usageKnownAttempts());assertEquals(1,r.usageUnknownAttempts());assertEquals(0,r.observedCostUnits());
        }
    }
    @Test void timeoutCancelsAndNeverStartsAnotherRequestEvenWhenWorkerIgnoresInterruption() throws Exception {
        var release=new CountDownLatch(1);var done=new CountDownLatch(1);var calls=new AtomicInteger();
        try {
            var r=EvidenceEvaluationRunner.run(plan(6),Mode.SYNTHETIC_REHEARSAL,false,call->{
                calls.incrementAndGet();while(true)try {release.await();break;}catch(InterruptedException ignored) { }
                try {return unknown(call);}finally {done.countDown();}
            },shortTimeout(),System::nanoTime);
            assertEquals("STOPPED_REQUEST_TIMEOUT",r.status());assertEquals(1,calls.get());assertEquals(1,r.unattemptedBatches());
            assertEquals(1,r.failedBatches());assertEquals(1,r.timeoutAttempts());
            assertEquals(1,r.usageUnknownAttempts());assertTrue(r.reservedCostUnits()>0);assertEquals(0,r.contractCheckedBatches());
            release.countDown();assertTrue(done.await(2,TimeUnit.SECONDS));assertEquals(0,r.observedCostUnits());
        } finally {release.countDown();}
    }
    @Test void snapshotReadAlsoFallsUnderRequestTimeout() {
        var c=input("SLOW",1);var p=prepare(List.of(current(c,()->{
            try {new CountDownLatch(1).await();}catch(InterruptedException interrupted) {Thread.currentThread().interrupt();}
            return c.initialCatalog();
        })));
        var r=EvidenceEvaluationRunner.run(p,Mode.SYNTHETIC_REHEARSAL,false,EvidenceEvaluationRunnerTest::unknown,shortTimeout(),System::nanoTime);
        assertEquals("STOPPED_REQUEST_TIMEOUT",r.status());assertEquals(1,r.usageUnknownAttempts());
    }
    @Test void runDeadlineStopsLateCompletionsAndDoesNotStartAnotherBatch() {
        var clock=new AtomicLong();var calls=new AtomicInteger();
        var r=EvidenceEvaluationRunner.run(plan(6),Mode.SYNTHETIC_REHEARSAL,false,call->{
            calls.incrementAndGet();var value=unknown(call);clock.set(Duration.ofSeconds(120).toNanos());return value;
        },Limits.defaults(),clock::get);
        assertEquals("STOPPED_RUN_DEADLINE",r.status());assertEquals(1,calls.get());assertEquals(1,r.unattemptedBatches());
        assertEquals(0,r.contractCheckedBatches());assertEquals(1,r.usageKnownAttempts());
    }
    @Test void providerAndUnexpectedErrorsStopWithoutLeakingRawMessagesOrRetrying() {
        for(var kind:Failure.values()) {
            var calls=new AtomicInteger();var r=run(plan(6),call->{calls.incrementAndGet();throw new TransportFailure(kind);});
            assertEquals("STOPPED_"+kind,r.status());assertEquals(1,calls.get());assertEquals(0,r.retryRequests());assertTrue(r.reservedCostUnits()>0);
        }
        var r=run(plan(6),call->{throw new IllegalStateException("PRIVATE_ERROR_MARKER");});
        assertEquals("STOPPED_TRANSPORT_ERROR",r.status());assertFalse(JSON.writeValueAsString(r).contains("PRIVATE_ERROR_MARKER"));
    }
    @Test void malformedTruncatedOversizedAndWrongBindingResponsesKeepUsageButStop() {
        var p=plan(6);
        for(int mode=0;mode<4;mode++) {
            final int selected=mode;var r=run(p,call->{
                if(selected==0)return new Completion("PRIVATE_MALFORMED_BODY",false,new Usage(100,50));
                if(selected==1)return new Completion(unknown(call).text(),true,new Usage(100,50));
                if(selected==2)return new Completion("x".repeat(65537),false,new Usage(100,50));
                var value=unknownBody(call);value.put("fingerprint","0".repeat(64));return new Completion(JSON.writeValueAsString(value),false,new Usage(100,50));
            });
            assertEquals(List.of("STOPPED_CONTRACT_INVALID","STOPPED_OUTPUT_TRUNCATED","STOPPED_RESPONSE_TOO_LARGE","STOPPED_CONTRACT_INVALID").get(mode),r.status());
            assertEquals(1,r.usageKnownAttempts());assertEquals(200,r.observedCostUnits());assertEquals(1,r.unattemptedBatches());
            assertFalse(JSON.writeValueAsString(r).contains("PRIVATE_MALFORMED_BODY"));
        }
    }
    @Test void exactQuoteValidationAndFinalSnapshotChecksAreUsedByRunner() {
        var r=run(plan(6),call->{
            var value=unknownBody(call);
            @SuppressWarnings("unchecked") var rows=(List<Map<String,Object>>)value.get("judgments");
            rows.get(0).put("evidence",List.of(object("field","OVERVIEW","quote","위조한 인용")));
            return new Completion(JSON.writeValueAsString(value),false,null);
        });assertEquals("STOPPED_CONTRACT_INVALID",r.status());
        var c=input("CHANGED",6);var changed=new HashMap<>(c.initialCatalog());changed.remove(1L);
        var stale=run(prepare(List.of(current(c,()->changed))),EvidenceEvaluationRunnerTest::unknown);
        assertEquals("STOPPED_SNAPSHOT_CHANGED",stale.status());assertEquals(0,stale.casesWithCompleteContractCoverage());
        var failed=run(prepare(List.of(current(c,()->{throw new IllegalStateException("PRIVATE_SNAPSHOT");}))),EvidenceEvaluationRunnerTest::unknown);
        assertEquals("STOPPED_SNAPSHOT_READ_FAILED",failed.status());assertFalse(JSON.writeValueAsString(failed).contains("PRIVATE_SNAPSHOT"));
    }
    @Test void decisionAndScopeCountersAreDistinctFromContractCompletionAndMeaningAccuracy() {
        var r=run(plan(4),call->{
            var value=unknownBody(call);
            @SuppressWarnings("unchecked") var rows=(List<Map<String,Object>>)value.get("judgments");
            for(int i:List.of(0,3)) {
                String decision=i==0?"SUPPORTED":"CONTRADICTED";
                rows.get(i).put("decision",decision);rows.get(i).put("scope","COMPLETE");
                var quote=List.of(object("field","OVERVIEW","quote","공개 탐험 기록"));rows.get(i).put("evidence",quote);
                @SuppressWarnings("unchecked") var groups=(List<Map<String,Object>>)rows.get(i).get("groups");
                groups.get(0).put("decision",decision);groups.get(0).put("relationship",decision);
                groups.get(0).put("centrality",i==0?"CENTRAL":"UNKNOWN");groups.get(0).put("evidence",quote);
            }
            rows.get(2).put("decision","INSUFFICIENT_EVIDENCE");
            return new Completion(JSON.writeValueAsString(value),false,null);
        });
        assertEquals("TECHNICAL_REHEARSAL_COMPLETE",r.status());assertEquals(1,r.declaredSupported());
        assertEquals(1,r.unknown());assertEquals(1,r.insufficient());assertEquals(1,r.contradicted());
        assertEquals(2,r.uncertainScope());assertFalse(r.meaningCertified());assertFalse(r.applicationEligible());
    }
    @Test void nullCompletionAndExpiredRunBeforeDispatchAreExplicitNonSuccesses() {
        var empty=run(plan(6),call->null);assertEquals("STOPPED_RESPONSE_INVALID",empty.status());
        assertEquals(1,empty.usageUnknownAttempts());assertEquals(1,empty.unattemptedBatches());
        var clock=new AtomicLong();var expired=EvidenceEvaluationRunner.run(plan(6),Mode.SYNTHETIC_REHEARSAL,false,
                call->{fail("Expired plan must not dispatch");return null;},Limits.defaults(),()->clock.getAndAdd(Duration.ofSeconds(120).toNanos()));
        assertEquals("STOPPED_RUN_DEADLINE",expired.status());assertTrue(expired.attempts().isEmpty());assertEquals(0,expired.reservedCostUnits());
    }

    static Plan fixedPlan(JsonNode manifest,JsonNode fixture,JsonNode comparison) {
        var catalog=EvidenceUnionPrototypeTest.publicCatalog(fixture);var inputs=new ArrayList<CaseInput>();
        for(var id:manifest.get("selectedCaseIds")) {
            String cid=id.asString();var observation=comparison.get("observations").valueStream()
                    .filter(o->o.get("caseId").asString().equals(cid)&&o.get("strategy").asString().equals("TOKEN_ANY")).findFirst().orElseThrow();
            var row=fixture.get("cases").valueStream().filter(c->c.get("caseId").asString().equals(cid)).findFirst().orElseThrow();
            String question=row.get("question").asString();
            var conditions=row.get("actualPlan").get("constraints").valueStream().map(RecommendationConstraint::parse).toList();
            var criteria=RecommendationCriteria.from(conditions,CandidateRankingAuditTest.context(question),question);
            inputs.add(new CaseInput(cid,question,criteria,observation.get("baselineIds").valueStream().map(JsonNode::asLong).toList(),
                    observation.get("result").get("proposals").valueStream().map(p->p.get("id").asLong()).toList(),catalog,()->catalog));
        }
        return prepare(inputs);
    }
    @Test void fixedEightCaseProtocolExportsPreparedRequestsAndAllUnknownSyntheticRehearsal() throws Exception {
        assertEquals(MANIFEST_PIN,sha(MANIFEST));var manifest=JSON.readTree(Files.readString(MANIFEST));
        for(var pin:manifest.get("inputsSha256").properties())assertEquals(pin.getValue().asString(),sha(Path.of(pin.getKey())));
        var fixture=CandidateRankingAuditTest.fixture();
        for(var pin:fixture.get("expected_code_sha256").properties())assertEquals(pin.getValue().asString(),sha(Path.of(pin.getKey())));
        String reserved=sha(Path.of("docs/evaluation/quality-validation-v1.json"));assertEquals(fixture.get("reserved_validation_sha256").asString(),reserved);
        var comparison=JSON.readTree(Files.readString(Path.of("target/phrase-discovery-prototype-20261127/comparison.json")));
        var p=fixedPlan(manifest,fixture,comparison);assertEquals(8,p.cases().size());assertEquals(20,p.batches().size());
        assertEquals(73,p.cases().stream().mapToInt(c->c.candidateIds().size()).sum());
        var clock=new AtomicLong();var rehearsal=EvidenceEvaluationRunner.run(p,Mode.SYNTHETIC_REHEARSAL,false,call->{
            assertEquals(4096,call.maxOutputTokens());assertEquals(Duration.ofSeconds(20),call.timeout());
            var completion=unknown(call);clock.addAndGet(1000000);return completion;
        },Limits.defaults(),clock::get);
        assertEquals("TECHNICAL_REHEARSAL_COMPLETE",rehearsal.status());assertEquals(20,rehearsal.contractCheckedBatches());
        assertEquals(7,rehearsal.casesWithCompleteContractCoverage());assertEquals(1,rehearsal.emptyCases());
        assertEquals(73,rehearsal.unknown());assertEquals(0,rehearsal.declaredSupported());assertEquals(0,rehearsal.unattemptedBatches());
        assertEquals(0,rehearsal.failedBatches());assertEquals(0,rehearsal.timeoutAttempts());assertEquals(20000000,rehearsal.sumAttemptElapsedNanos());
        assertEquals(0,rehearsal.providerCalls());assertEquals(20,rehearsal.usageKnownAttempts());
        var live=EvidenceEvaluationRunner.run(p,Mode.LIVE,Boolean.getBoolean("evidenceEvaluationLive"),null,Limits.defaults(),()->0);
        assertTrue(live.attempts().isEmpty());assertEquals(0,live.reservedCostUnits());
        var requests=p.batches().stream().map(b->object("batchId",b.id(),"caseId",b.caseId(),"parentFingerprint",b.parentFingerprint(),
                "request",b.context().request(),"maxOutputTokens",4096)).toList();
        Path out=Path.of("target/evidence-evaluation-20261127");Files.createDirectories(out);
        var evidence=object("protocol",PROTOCOL,"manifestSha256",MANIFEST_PIN,"helperSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceEvaluationRunner.java")),
                "testSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceEvaluationRunnerTest.java")),"limits",Limits.defaults(),
                "liveGateStatus",live.status(),"rehearsal",rehearsal,"annotationOraclesUsed",false,"reservedValidationContentParsed",false);
        Files.writeString(out.resolve("requests.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(requests));
        Files.writeString(out.resolve("rehearsal.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(evidence));
        assertEquals(reserved,sha(Path.of("docs/evaluation/quality-validation-v1.json")));assertEquals(MANIFEST_PIN,sha(MANIFEST));
    }
}
