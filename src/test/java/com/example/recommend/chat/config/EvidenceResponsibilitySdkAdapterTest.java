package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.openai.core.ObjectMappers;
import org.junit.jupiter.api.Test;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.Function;
import static com.example.recommend.chat.config.EvidenceResponsibilitySdkAdapter.*;
import static com.example.recommend.chat.config.EvidenceResponsibilityContractTest.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototypeTest.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static com.example.recommend.chat.config.EvidenceEvaluationRunnerTest.object;
import static com.example.recommend.chat.config.CandidateRankingAuditTest.sha;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;
import static org.junit.jupiter.api.Assertions.*;

/** Actual pinned SDK, synthetic public responses, memory only. No annotation oracle or provider credentials. */
class EvidenceResponsibilitySdkAdapterTest {
    static Call call(){return new Call("SYNTH",prepared(),4096,Duration.ofSeconds(20));}
    static Call serverCall() {
        return new Call("STRUCTURAL",EvidenceResponsibilityContract.prepare(context(rules(condition(MEDIA,"MOVIE")),
                work(1,"Neutral",""))),4096,Duration.ofSeconds(20));
    }
    static String unknownForWire(String wire) {
        var request=JSON.readTree(wire).get("input").get(0).get("content").asString();var root=JSON.readTree(request);
        var rows=new ArrayList<Map<String,Object>>();
        for(var c:root.get("candidates")) {
            var groups=new ArrayList<Map<String,Object>>();
            for(var g:root.get("groups"))groups.add(object("index",g.get("index").asInt(),"decision","UNKNOWN",
                    "relationship","UNKNOWN","centrality","UNKNOWN","reason","Synthetic, no semantic oracle","evidence",List.of()));
            rows.add(object("id",c.get("id").asLong(),"semanticDecision","UNKNOWN","scope","UNCERTAIN",
                    "reason","Synthetic codec rehearsal, not a model judgment","evidence",List.of(),"groups",groups));
        }
        return JSON.writeValueAsString(object("fingerprint",root.get("fingerprint").asString(),"judgments",rows));
    }
    static Map<String,Object> envelope(String raw){return EvidenceSdkAdapterTest.envelope(raw);}
    static Reply success(String wire){return new Reply(200,JSON.writeValueAsString(envelope(unknownForWire(wire))));}
    static Result evaluate(EvidenceResponsibilitySdkAdapter a,Call c){return a.evaluate(c,current(c.context()));}
    static void fails(Problem expected,Function<String,Reply> responder) {
        var calls=new AtomicInteger();try(var a=offline(w->{calls.incrementAndGet();return responder.apply(w);})) {
            var e=assertThrows(Rejected.class,()->evaluate(a,call()));assertEquals(expected,e.problem);
            assertNull(e.getCause());assertFalse(e.toString().contains("PRIVATE_SENTINEL"));
            assertEquals(1,calls.get());assertEquals(1,a.accounting().sdkAttempts());assertTrue(a.accounting().simulatedInputProxyTokens()>0);
            assertEquals(Problem.CLOSED,assertThrows(Rejected.class,()->evaluate(a,call())).problem);assertEquals(1,calls.get());
        }
    }

    @Test void structuralOnlyBypassesSdkConstructionSerializationReservationAndUsage() {
        try(var a=offline(w->{fail("No memory exchange for structural-only");return null;})) {
            var r=evaluate(a,serverCall());assertEquals("SERVER_ONLY_NO_SDK",r.state());assertNull(r.usage());
            assertEquals(EvidenceResponsibilityContract.SemanticDecision.NOT_REQUESTED,r.checked().candidates().get(0).semanticDecision());
            assertEquals(1,a.accounting().serverOnlyBypasses());assertEquals(0,a.accounting().sdkClientsCreated());
            assertEquals(0,a.accounting().sdkAttempts());assertEquals(0,a.accounting().simulatedInputProxyTokens());
            assertEquals(0,a.accounting().simulatedOutputAllowance());assertEquals(0,a.accounting().requestUtf16());
            assertThrows(Rejected.class,()->wire(serverCall()));assertFalse(r.checked().wholeRequestVerified());
        }
    }
    @Test void strictWirePreservesTheSplitContractAndPinnedSdkSafetySettings() throws Exception {
        var c=call();var captured=new AtomicReference<String>();
        try(var a=offline(w->{captured.set(w);return success(w);})) {
            var r=evaluate(a,c);assertEquals("MEMORY_SDK_CONTRACT_CHECKED",r.state());assertEquals(new Tokens(100,20,50,10),r.usage());
            var body=JSON.readTree(captured.get());assertEquals(JSON.readTree(new String(wire(c),StandardCharsets.UTF_8)),body);
            assertEquals(EvidenceSdkAdapter.MODEL,body.get("model").asString());assertEquals("default",body.get("service_tier").asString());
            for(var field:List.of("store","background","stream"))assertFalse(body.get(field).asBoolean());
            assertEquals(4096,body.get("max_output_tokens").asInt());assertEquals(c.context().json(),body.get("input").get(0).get("content").asString());
            assertEquals(EvidenceResponsibilityContract.INSTRUCTION,body.get("instructions").asString());
            assertFalse(body.has("tools"));assertFalse(body.has("previous_response_id"));
            var format=body.get("text").get("format");assertEquals("evidence_responsibility_v1",format.get("name").asString());
            assertTrue(format.get("strict").asBoolean());EvidenceSdkAdapterTest.strictObjects(format.get("schema"));
            assertEquals(JSON.readTree(JSON.writeValueAsString(EvidenceResponsibilityContract.schema(c.context()))),format.get("schema"));
            var props=format.get("schema").get("properties").get("judgments").get("items").get("properties");
            assertTrue(props.has("semanticDecision"));assertFalse(props.has("structuralStatus"));assertEquals(1,props.get("evidence").get("maxItems").asInt());
            assertEquals(1,a.accounting().sdkClientsCreated());assertEquals(1,a.accounting().usageKnown());assertEquals(0,a.accounting().externalProviderCalls());
        }
    }
    @Test void supportedSemanticDeclarationsUseExactQuotesWithoutBecomingMeaningCertificates() {
        var c=call();var body=response(c.context(),"SUPPORTED");rows(body).get(0).put("reason","The real quote allegedly proves unrelated alien politics.");
        String reply=JSON.writeValueAsString(envelope(JSON.writeValueAsString(body)));
        try(var a=offline(w->new Reply(200,reply))) {
            var r=evaluate(a,c);assertEquals(EvidenceResponsibilityContract.SemanticDecision.SUPPORTED,r.checked().candidates().get(0).semanticDecision());
            assertFalse(r.checked().meaningCertified());assertFalse(r.checked().applicationEligible());assertEquals("UNJUDGED",r.checked().semanticQuality());
        }
    }
    @Test void invalidCallsAndTamperedContextsFailBeforeSdkOrReservation() {
        var base=call();var tooMany=EvidenceResponsibilityContract.prepare(context(rules(new RecommendationConstraint(TOPIC,"ocean","ocean",List.of("ocean"))),
                work(1,"ocean",""),work(2,"ocean",""),work(3,"ocean",""),work(4,"ocean",""),work(5,"ocean","")));
        for(var c:List.of(new Call("bad id",base.context(),4096,Duration.ofSeconds(20)),
                new Call("bad",base.context(),4097,Duration.ofSeconds(20)),new Call("bad",base.context(),16,Duration.ZERO),
                new Call("bad",base.context(),4096,Duration.ofSeconds(21)),new Call("large",tooMany,4096,Duration.ofSeconds(20)))) {
            try(var a=offline(w->{fail("Not dispatchable");return null;})) {
                assertEquals(Problem.INVALID_CALL,assertThrows(Rejected.class,()->evaluate(a,c)).problem);assertEquals(0,a.accounting().sdkClientsCreated());
                assertEquals(0,a.accounting().sdkAttempts());
            }
        }
        var p=base.context();var forged=new EvidenceResponsibilityContract.Prepared(p.original(),rules(condition(MEDIA,"TV")),p.request(),p.json());
        try(var a=offline(EvidenceResponsibilitySdkAdapterTest::success)) {
            assertEquals(Problem.SNAPSHOT_OR_BINDING,assertThrows(Rejected.class,()->evaluate(a,new Call("forged",forged,4096,Duration.ofSeconds(20)))).problem);
        }
    }
    @Test void missingOrChangedSnapshotsBlockBothPathsBeforeSdkCreation() {
        for(var c:List.of(call(),serverCall()))try(var a=offline(w->{fail("Invalid snapshot");return null;})) {
            assertEquals(Problem.SNAPSHOT_OR_BINDING,assertThrows(Rejected.class,()->a.evaluate(c,Map.of())).problem);
            assertEquals(0,a.accounting().sdkClientsCreated());assertEquals(0,a.accounting().sdkAttempts());
        }
    }
    @Test void catalogMutationDuringSdkExchangeRejectsTheWholeResultWithKnownUsage() {
        var c=call();var changed=current(c.context());
        try(var a=offline(w->{changed.remove(1L);return success(w);})) {
            assertEquals(Problem.SNAPSHOT_OR_BINDING,assertThrows(Rejected.class,()->a.evaluate(c,changed)).problem);
            assertEquals(1,a.accounting().usageKnown());assertEquals(1,a.accounting().sdkAttempts());
        }
    }
    @Test void sdkDecodedTextStillMustPassFingerprintCoverageGroupsAndQuoteValidation() {
        for(var kind:List.of("fingerprint","missing-id","duplicate-id","extra-field","missing-group","bad-quote","two-quotes","structure")) {
            var c=call();var bad=response(c.context(),"UNKNOWN");
            switch(kind) {
                case "fingerprint"->bad.put("fingerprint","0".repeat(64));
                case "missing-id"->rows(bad).remove(0);
                case "duplicate-id"->rows(bad).get(1).put("id",1);
                case "extra-field"->bad.put("extra",true);
                case "missing-group"->rows(bad).get(0).put("groups",List.of());
                case "structure"->rows(bad).get(0).put("structuralStatus","PASS");
                case "two-quotes"->rows(bad).get(0).put("evidence",List.of(object("field","TITLE","quote","海"),object("field","OVERVIEW","quote","主")));
                default->rows(bad).get(0).put("evidence",List.of(object("field","OVERVIEW","quote","invented")));
            }
            fails(Problem.CONTRACT,w->new Reply(200,JSON.writeValueAsString(envelope(JSON.writeValueAsString(bad)))));
        }
    }
    @Test void errorsNeverRetryEvenWhenResponseHeaderRequestsItAndReservationsAreRetained() {
        for(int status:List.of(429,500,503))fails(status==429?Problem.RATE_LIMITED:Problem.PROVIDER_ERROR,
                w->new Reply(status,"{\"error\":{\"message\":\"PRIVATE_SENTINEL\",\"type\":\"server_error\"}}"));
    }
    @Test void malformedAndOversizedHttpBodiesAreRejectedWithoutSensitiveExceptionCauses() {
        fails(Problem.TRANSPORT_OR_RESPONSE,w->new Reply(200,"PRIVATE_SENTINEL not JSON"));
        fails(Problem.RESPONSE_TOO_LARGE,w->new Reply(200,"x".repeat(MAX_HTTP_BYTES+1)));
        fails(Problem.RESPONSE_TOO_LARGE,w->new Reply(200,"가".repeat(MAX_HTTP_BYTES/2)));
        fails(Problem.TRANSPORT_OR_RESPONSE,w->{throw new IllegalStateException("PRIVATE_SENTINEL");});
    }
    @Test void invalidUsageCannotTurnMissingOrInconsistentTokensIntoZeroUsage() {
        var variants=new ArrayList<Object>();variants.add(null);
        variants.add(EvidenceSdkAdapterTest.usage(100,101,50,0,150));variants.add(EvidenceSdkAdapterTest.usage(100,0,50,51,150));
        variants.add(EvidenceSdkAdapterTest.usage(100,0,4097,0,4197));variants.add(EvidenceSdkAdapterTest.usage(100,0,50,0,151));
        variants.add(EvidenceSdkAdapterTest.usage(999999,0,50,0,1000049));
        for(var usage:variants)try(var a=offline(w->{var b=envelope(unknownForWire(w));b.put("usage",usage);return new Reply(200,JSON.writeValueAsString(b));})) {
            assertEquals(Problem.USAGE,assertThrows(Rejected.class,()->evaluate(a,call())).problem);
            assertEquals(0,a.accounting().usageKnown());assertEquals(1,a.accounting().usageUnknown());assertEquals("UNKNOWN",a.accounting().actualBilledUsd());
        }
    }
    @Test void incompleteRefusalFailedAndUnexpectedOutputsNeverProduceCheckedResults() {
        for(var kind:List.of("incomplete","refusal","failed","tool","empty","multi-message")) {
            var expected=kind.equals("incomplete")?Problem.INCOMPLETE:kind.equals("refusal")?Problem.REFUSAL:Problem.STATUS_OR_OUTPUT;
            fails(expected,w->{var b=envelope(unknownForWire(w));var original=JSON.readTree(JSON.writeValueAsString(b)).get("output").get(0);
                switch(kind) {
                    case "incomplete"->{b.put("status","incomplete");b.put("incomplete_details",object("reason","max_output_tokens"));}
                    case "failed"->b.put("status","failed");
                    case "tool"->b.put("output",List.of(object("id","fn","type","function_call","call_id","f1","name","evil","arguments","{}","status","completed")));
                    case "empty"->b.put("output",List.of());
                    case "multi-message"->b.put("output",List.of(original,original));
                    default->b.put("output",List.of(object("id","msg","type","message","role","assistant","status","completed","content",List.of(object("type","refusal","refusal","PRIVATE_SENTINEL")))));
                }
                return new Reply(200,JSON.writeValueAsString(b));
            });
        }
    }
    @Test void reasoningAndCachedTokensRemainSubsetsAndDifferentModelOrTierIsRejected() {
        try(var a=offline(w->{var b=envelope(unknownForWire(w));var message=JSON.readTree(JSON.writeValueAsString(b)).get("output").get(0);
            b.put("output",List.of(object("id","rs","type","reasoning","summary",List.of()),message));return new Reply(200,JSON.writeValueAsString(b));})) {
            evaluate(a,call());var n=a.accounting();assertEquals(100,n.observedInput());assertEquals(20,n.observedCached());
            assertEquals(50,n.observedOutput());assertEquals(10,n.observedReasoning());
        }
        for(boolean model:List.of(true,false))fails(Problem.MODEL_OR_TIER,w->{var b=envelope(unknownForWire(w));
            b.put(model?"model":"service_tier",model?"other-model":"priority");return new Reply(200,JSON.writeValueAsString(b));});
    }
    @Test void timeoutCannotObserveLateUsageRefundReservationOrPermitAnotherCall() throws Exception {
        var hold=new AtomicBoolean();var entered=new CountDownLatch(1);var release=new CountDownLatch(1);var returned=new CountDownLatch(1);
        var calls=new AtomicInteger();
        try(var a=offline(w->{calls.incrementAndGet();if(hold.get()) {
            entered.countDown();boolean waiting=true;while(waiting)try{release.await();waiting=false;}catch(InterruptedException ignored){}
            returned.countDown();}return success(w);})) {
            evaluate(a,call());hold.set(true);var base=call();var shortCall=new Call("TIMEOUT",base.context(),4096,Duration.ofMillis(300));
            long start=System.nanoTime();assertEquals(Problem.TIMEOUT,assertThrows(Rejected.class,()->evaluate(a,shortCall)).problem);
            assertTrue(Duration.ofNanos(System.nanoTime()-start).compareTo(Duration.ofSeconds(3))<0);assertTrue(entered.await(1,TimeUnit.SECONDS));
            var before=a.accounting();assertEquals(1,before.usageKnown());assertEquals(1,before.usageUnknown());
            release.countDown();assertTrue(returned.await(1,TimeUnit.SECONDS));assertEquals(before,a.accounting());
            assertEquals(Problem.CLOSED,assertThrows(Rejected.class,()->evaluate(a,base)).problem);assertEquals(2,calls.get());
        }finally{release.countDown();}
    }
    @Test void callerInterruptionPreventsEvenServerOnlyWorkAndPreservesTheFlag() {
        try(var a=offline(EvidenceResponsibilitySdkAdapterTest::success)) {
            Thread.currentThread().interrupt();try {
                assertEquals(Problem.INTERRUPTED,assertThrows(Rejected.class,()->evaluate(a,serverCall())).problem);assertTrue(Thread.currentThread().isInterrupted());
            }finally{Thread.interrupted();}
            assertEquals(0,a.accounting().processedBatches());assertEquals(0,a.accounting().sdkClientsCreated());
        }
    }
    @Test void closeAndConcurrentEntryCannotCreateOverlappingSdkCalls() throws Exception {
        var entered=new CountDownLatch(1);var release=new CountDownLatch(1);var pool=Executors.newSingleThreadExecutor();
        var a=offline(w->{entered.countDown();try{release.await();}catch(InterruptedException ignored){}return success(w);});
        try {
            var future=pool.submit(()->evaluate(a,call()));assertTrue(entered.await(3,TimeUnit.SECONDS));
            assertEquals(Problem.BUSY,assertThrows(Rejected.class,()->evaluate(a,serverCall())).problem);
            a.close();release.countDown();assertThrows(ExecutionException.class,()->future.get(3,TimeUnit.SECONDS));
            assertEquals(Problem.CLOSED,assertThrows(Rejected.class,()->evaluate(a,call())).problem);
            assertEquals(0,a.accounting().usageKnown());assertEquals(1,a.accounting().usageUnknown());
        }finally{release.countDown();a.close();pool.shutdownNow();}
        var reading=new CountDownLatch(1);var resume=new CountDownLatch(1);var reader=Executors.newSingleThreadExecutor();
        var structural=serverCall();var source=current(structural.context());var first=new AtomicBoolean(true);
        var blocking=new AbstractMap<Long,CatalogCandidate>() {
            @Override public Set<Entry<Long,CatalogCandidate>> entrySet(){return source.entrySet();}
            @Override public CatalogCandidate get(Object id) {
                if(first.getAndSet(false)){reading.countDown();try{resume.await();}catch(InterruptedException e){Thread.currentThread().interrupt();}}
                return source.get(id);
            }
        };
        try(var bypass=offline(w->{fail("No SDK on bypass");return null;})) {
            var pending=reader.submit(()->bypass.evaluate(structural,blocking));assertTrue(reading.await(3,TimeUnit.SECONDS));
            bypass.close();resume.countDown();var stopped=assertThrows(ExecutionException.class,()->pending.get(3,TimeUnit.SECONDS));
            assertEquals(Problem.CLOSED,((Rejected)stopped.getCause()).problem);
            assertEquals(0,bypass.accounting().serverOnlyBypasses());assertEquals(0,bypass.accounting().sdkClientsCreated());
        }finally{resume.countDown();reader.shutdownNow();}
    }
    @Test void processedBatchLimitCoversBothSdkAndBypassPaths() {
        for(boolean structural:List.of(true,false))try(var a=offline(EvidenceResponsibilitySdkAdapterTest::success)) {
            var c=structural?serverCall():call();for(int i=0;i<20;i++)evaluate(a,c);
            var before=a.accounting();assertEquals(Problem.LIMIT,assertThrows(Rejected.class,()->evaluate(a,c)).problem);
            assertEquals(before,a.accounting());assertEquals(structural?0:20,before.sdkAttempts());assertEquals(structural?20:0,before.serverOnlyBypasses());
        }
    }
    @Test void sdkCodecAlsoRejectsDuplicateAndTrailingJsonAndOversizedDecodedText() {
        fails(Problem.CONTRACT,w->new Reply(200,JSON.writeValueAsString(envelope(unknownForWire(w)+"{}"))));
        fails(Problem.CONTRACT,w->new Reply(200,JSON.writeValueAsString(envelope(unknownForWire(w).replaceFirst("\\{","{\"fingerprint\":\"duplicate\",")))));
        fails(Problem.RESPONSE_TOO_LARGE,w->new Reply(200,JSON.writeValueAsString(envelope("x".repeat(65537)))));
    }
    @Test void aggregateInputLimitStopsBeforeAnotherMemoryDispatchOrReservation() {
        var constraints=new ArrayList<RecommendationConstraint>();
        for(int i=0;i<8;i++)constraints.add(new RecommendationConstraint(TOPIC,"topic"+i,"topic"+i,
                List.of("first discovery phrase","second discovery phrase","third discovery phrase","fourth discovery phrase")));
        var works=new CatalogCandidate[4];for(int i=0;i<4;i++)works[i]=new CatalogCandidate(i+1,"제".repeat(200),"MOVIE",
                "장".repeat(200),"2010-01-01","개".repeat(400),90,null);
        var original=context(new com.example.recommend.chat.service.RecommendationCriteria(constraints,Set.of(),Set.of(),false),works);
        var r=original.request();String question="가".repeat(4000)+r.question();
        var request=new EvidenceUnionPrototype.Request(r.protocol(),r.fingerprint(),question,r.conditions(),r.groups(),r.candidates(),r.instruction(),r.responseContract());
        var p=EvidenceResponsibilityContract.prepare(new EvidenceUnionPrototype.Context(original.criteria(),original.pool(),request,JSON.writeValueAsString(request)));
        int fit=MAX_REQUEST_CHARS/p.json().length();assertTrue(fit>0&&fit<20);
        var calls=new AtomicInteger();try(var a=offline(w->{calls.incrementAndGet();return success(w);})) {
            var c=new Call("BOUNDED",p,4096,Duration.ofSeconds(20));for(int i=0;i<fit;i++)evaluate(a,c);
            var before=a.accounting();assertEquals(Problem.LIMIT,assertThrows(Rejected.class,()->evaluate(a,c)).problem);
            var after=a.accounting();assertEquals(fit,calls.get());assertEquals(before.sdkAttempts(),after.sdkAttempts());
            assertEquals(before.simulatedInputProxyTokens(),after.simulatedInputProxyTokens());assertEquals(before.requestUtf16(),after.requestUtf16());
        }
    }
    @Test void fixedPublicPlanUsesSeventeenMemoryExchangesAndThreeStructuralBypasses() throws Exception {
        var manifest=JSON.readTree(Files.readString(EvidenceEvaluationRunnerTest.MANIFEST));
        assertEquals(EvidenceEvaluationRunnerTest.MANIFEST_PIN,sha(EvidenceEvaluationRunnerTest.MANIFEST));
        for(var pin:manifest.get("inputsSha256").properties())assertEquals(pin.getValue().asString(),sha(Path.of(pin.getKey())));
        var fixture=CandidateRankingAuditTest.fixture();Path heldout=Path.of("docs/evaluation/quality-validation-v1.json");
        String heldoutHash=sha(heldout);assertEquals(fixture.get("reserved_validation_sha256").asString(),heldoutHash);
        var plan=EvidenceEvaluationRunnerTest.fixedPlan(manifest,fixture,JSON.readTree(Files.readString(Path.of("target/phrase-discovery-prototype-20261127/comparison.json"))));
        var wires=new ArrayList<Map<String,Object>>();var results=new ArrayList<Map<String,Object>>();Accounting accounting;
        int pairs=0,notRequested=0,unknown=0;
        try(var a=offline(w->{wires.add(object("wireSha256",EvidenceEvaluationRunner.hash(w),"request",JSON.readTree(w)));return success(w);})) {
            for(var b:plan.batches()) {
                var p=EvidenceResponsibilityContract.prepare(b.context());var r=a.evaluate(new Call(b.id(),p,4096,Duration.ofSeconds(20)),b.currentCatalog().get());
                for(var c:r.checked().candidates()) {
                    pairs++;if(c.semanticDecision()==EvidenceResponsibilityContract.SemanticDecision.NOT_REQUESTED)notRequested++;
                    if(c.semanticDecision()==EvidenceResponsibilityContract.SemanticDecision.UNKNOWN)unknown++;
                }
                results.add(object("batchId",b.id(),"caseId",b.caseId(),"requestFingerprint",p.request().fingerprint(),"result",r));
            }
            accounting=a.accounting();
        }
        assertEquals(8,plan.cases().size());assertEquals(20,results.size());assertEquals(73,pairs);assertEquals(12,notRequested);assertEquals(61,unknown);
        assertEquals(17,wires.size());assertEquals(17,accounting.sdkAttempts());assertEquals(3,accounting.serverOnlyBypasses());assertEquals(1,accounting.sdkClientsCreated());
        assertEquals(17,accounting.usageKnown());assertEquals(0,accounting.usageUnknown());assertEquals(1700,accounting.observedInput());
        assertEquals(340,accounting.observedCached());assertEquals(850,accounting.observedOutput());assertEquals(170,accounting.observedReasoning());
        assertEquals(heldoutHash,sha(heldout));Path out=Path.of("target/evidence-responsibility-sdk-20261129");Files.createDirectories(out);
        Files.writeString(out.resolve("wire-requests.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(wires));
        Files.writeString(out.resolve("compatibility.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(object(
                "protocol",PROTOCOL,"sdkVersion","4.105.0","adapterSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceResponsibilitySdkAdapter.java")),
                "testSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceResponsibilitySdkAdapterTest.java")),
                "frozenContractSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceResponsibilityContract.java")),
                "cases",8,"emptyCases",1,"batches",20,"candidatePairs",73,"notRequestedPairs",12,"syntheticUnknownPairs",61,
                "accounting",accounting,"heldoutSha256",heldoutHash,"heldoutParsed",false,"annotationOraclesUsed",false,
                "providerCalls",0,"newPaidReservationUsd","0","cumulativePaidReservationUsd","1.701286200","actualBilledUsd","UNKNOWN",
                "semanticQuality","UNJUDGED","independentHumanReviews",0,"applicationEligible",false,"meaningCertified",false,"wholeRequestVerified",false,"results",results)));
    }
}
