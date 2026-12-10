package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.service.RecommendationCriteria;
import org.junit.jupiter.api.Test;
import java.nio.file.*;
import java.util.*;
import java.util.function.Consumer;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static com.example.recommend.chat.config.EvidenceUnionPrototypeTest.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunnerTest.object;
import static com.example.recommend.chat.config.EvidenceResponsibilityContract.*;
import static com.example.recommend.chat.config.CandidateRankingAuditTest.sha;
import static org.junit.jupiter.api.Assertions.*;

/** Synthetic declarations are NOT semantic labels. Fixed public replay never reads heldout questions or annotations. */
class EvidenceResponsibilityContractTest {
    static RecommendationConstraint condition(RecommendationConstraint.Kind kind,String value) {
        return new RecommendationConstraint(kind,value,value,List.of());
    }
    static RecommendationCriteria rules(RecommendationConstraint... cs) {
        return new RecommendationCriteria(List.of(cs),Set.of(),Set.of(),false);
    }
    static Prepared prepared() {return EvidenceResponsibilityContract.prepare(sample());}
    static Map<Long,CatalogCandidate> current(Prepared p) {
        return catalog(p.request().candidates().toArray(CatalogCandidate[]::new));
    }
    // Intentionally construct untrusted/invalid candidate contexts too: the new boundary must revalidate them.
    static EvidenceUnionPrototype.Context context(RecommendationCriteria rules,CatalogCandidate... candidates) {
        String question="전체 요청 "+String.join(" ",rules.constraints().stream().map(RecommendationConstraint::source).toList());
        var entries=Arrays.stream(candidates).map(c->new EvidenceUnionPrototype.Entry(c,EvidenceUnionPrototype.Origin.BASELINE,1,null)).toList();
        var pool=new EvidenceUnionPrototype.Pool("DIAGNOSTIC_UNION",entries,List.of(),false,false);
        var request=new EvidenceUnionPrototype.Request("TEST_PARENT","parent",question,rules.constraints(),List.of(),
                List.of(candidates),"old instruction","old response");
        return new EvidenceUnionPrototype.Context(rules,pool,request,JSON.writeValueAsString(request));
    }
    static Map<String,Object> response(Prepared p,String decision) {
        var rows=new ArrayList<Map<String,Object>>();
        for(var c:p.request().candidates()) {
            boolean cited=Set.of("SUPPORTED","CONTRADICTED").contains(decision);
            var evidence=cited?quotes(c):List.of();var groups=new ArrayList<Map<String,Object>>();
            for(var g:p.request().groups())groups.add(object("index",g.index(),"decision",decision,
                    "relationship",decision.equals("SUPPORTED")?"SUPPORTED":"UNKNOWN",
                    "centrality",decision.equals("SUPPORTED")?"CENTRAL":"UNKNOWN", "reason","合成 declaration; no meaning oracle",
                    "evidence",evidence));
            rows.add(object("id",c.id(),"semanticDecision",decision,"scope",cited?"COMPLETE":"UNCERTAIN",
                    "reason","Synthetic semantic declaration, never an independent label", "evidence",evidence,"groups",groups));
        }
        return object("fingerprint",p.request().fingerprint(),"judgments",rows);
    }
    static Checked verify(Prepared p,Map<String,Object> body) {return EvidenceResponsibilityContract.check(p,JSON.writeValueAsString(body),current(p));}
    static void reject(Consumer<Map<String,Object>> mutation) {
        var p=prepared();var body=response(p,"SUPPORTED");mutation.accept(body);
        assertThrows(RuntimeException.class,()->verify(p,body));
    }

    @Test void everyConditionKindHasAnOwnerAndAllOriginalConditionsAreRetained() {
        for(var kind:RecommendationConstraint.Kind.values())assertNotNull(owner(kind));
        assertEquals(Owner.MODEL_SEMANTIC,owner(MOOD));assertEquals(Owner.MODEL_SEMANTIC,owner(SITUATION));
        assertEquals(Owner.RANKING_ONLY,owner(ORDER));assertEquals(Owner.BLOCKED,owner(AVOID));
        var p=prepared();assertEquals(sample().request().question(),p.request().question());
        assertEquals(sample().criteria().constraints(),p.request().clauses().stream().map(Clause::condition).toList());
        assertEquals(1,p.request().groups().size());assertTrue(p.request().instruction().contains("Do not re-prove type"));
    }
    @Test void structuralOnlyNeedsNoQuoteAndCannotAcceptAModelVerdict() {
        var p=EvidenceResponsibilityContract.prepare(context(rules(condition(MEDIA,"MOVIE"),condition(GENRE_ANY,"sf"),
                condition(GENRE_EXCLUDE,"horror")),new CatalogCandidate(1,"Blank proof","MOVIE","SF","","")));
        var checked=serverOnly(p,current(p));assertEquals(SemanticDecision.NOT_REQUESTED,checked.candidates().get(0).semanticDecision());
        assertNull(checked.candidates().get(0).modelDeclaration());assertEquals("UNJUDGED",checked.semanticQuality());
        assertFalse(checked.wholeRequestVerified());assertFalse(checked.applicationEligible());assertFalse(checked.meaningCertified());
        assertThrows(RuntimeException.class,()->verify(p,response(p,"SUPPORTED")));assertThrows(RuntimeException.class,()->schema(p));
    }
    @Test void structuralMismatchAndUnknownsFailEvenIfTextClaimsSupport() {
        var rules=rules(condition(MEDIA,"MOVIE"),condition(GENRE_ANY,"sf"),condition(GENRE_EXCLUDE,"horror"),
                condition(YEAR_MIN,"2000"),condition(MINUTES_MAX,"100"));
        for(var c:List.of(new CatalogCandidate(1,"film proof","TV","sf","2010-01-01","supports everything",90,30),
                new CatalogCandidate(1,"film proof","MOVIE","drama","2010-01-01","supports everything",90,null),
                new CatalogCandidate(1,"film proof","MOVIE","sf,horror","2010-01-01","supports everything",90,null),
                new CatalogCandidate(1,"film proof","MOVIE","","2010-01-01","supports everything",90,null),
                new CatalogCandidate(1,"film proof","MOVIE","sf","","supports everything",90,null),
                new CatalogCandidate(1,"film proof","MOVIE","sf","1999-01-01","supports everything",90,null),
                new CatalogCandidate(1,"film proof","MOVIE","sf","2010-01-01","supports everything",null,null),
                new CatalogCandidate(1,"film proof","MOVIE","sf","2010-01-01","supports everything",101,null)))
            assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(context(rules,c)),c.toString());
        var positive=EvidenceResponsibilityContract.prepare(context(rules,new CatalogCandidate(1,"Neutral","MOVIE","sf","2000-01-01","",100,null)));
        assertEquals(1,serverOnly(positive,current(positive)).candidates().size());
    }
    @Test void movieAndEpisodeDurationStaySeparateAndBoundariesAreInclusive() {
        var episode=rules(condition(EPISODE_MINUTES_MIN,"20"),condition(EPISODE_MINUTES_MAX,"30"));
        for(Integer time:Arrays.asList(null,0,19,31,1441)) {
            var c=new CatalogCandidate(1,"Series","TV","drama","2010-01-01","",90,time);
            assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(context(episode,c)));
        }
        for(int time:List.of(20,30)) {
            var p=EvidenceResponsibilityContract.prepare(context(episode,new CatalogCandidate(1,"Series","TV","drama","2010-01-01","",null,time)));
            assertEquals(SemanticDecision.NOT_REQUESTED,serverOnly(p,current(p)).candidates().get(0).semanticDecision());
            assertTrue(p.request().serverChecks().durationPolicy().contains("REPRESENTATIVE_EPISODE"));
        }
        assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(context(episode,work(1,"Movie",""))));
        assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(context(
                rules(condition(MEDIA,"TV"),condition(MINUTES_MAX,"100")),work(1,"Movie",""))));
    }
    @Test void trustedIdScopeExclusionsAndMissingReferenceCannotBeOverridden() {
        var c=work(1,"One","");
        for(var r:List.of(new RecommendationCriteria(List.of(),Set.of(2L),Set.of(),false),
                new RecommendationCriteria(List.of(),Set.of(),Set.of(1L),false),
                new RecommendationCriteria(List.of(),Set.of(),Set.of(),true),rules(condition(TITLE_EXCLUDE,"One"))))
            assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(context(r,c)));
        var p=EvidenceResponsibilityContract.prepare(context(new RecommendationCriteria(List.of(condition(REFERENCE,"ONLY_LAST")),
                Set.of(1L),Set.of(2L),false),c));
        assertEquals(List.of(1L),p.request().serverChecks().onlyIds());assertEquals(List.of(2L),p.request().serverChecks().excludedIds());
    }
    @Test void unsupportedGuaranteesAndConflictingConditionsFailClosed() {
        for(var r:List.of(rules(condition(UNVERIFIABLE,"no violence")),
                rules(new RecommendationConstraint(AVOID,"violence","violence",List.of("violence"))),
                rules(condition(YEAR_MIN,"2020"),condition(YEAR_MAX,"2000")),
                rules(condition(GENRE_ALL,"horror"),condition(GENRE_EXCLUDE,"horror"))))
            assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(context(r,work(1,"x",""))));
    }
    @Test void moodAndSituationAreModelRequirementsWhileOrderingDoesNotCertifyAnExtremum() {
        var p=EvidenceResponsibilityContract.prepare(context(rules(new RecommendationConstraint(MOOD,"calm","calm",List.of("calm")),
                new RecommendationConstraint(SITUATION,"family night","family night",List.of()),condition(ORDER,"SHORTER_MOVIE")),work(1,"x","calm")));
        assertEquals(List.of("MOOD","SITUATION"),p.request().groups().stream().map(EvidenceUnionPrototype.Requirement::kind).toList());
        assertEquals(List.of(2),p.request().serverChecks().rankingIndexes());
        assertEquals(2,verify(p,response(p,"UNKNOWN")).candidates().get(0).modelDeclaration().groups().size());
        assertThrows(RuntimeException.class,()->serverOnly(p,current(p)));
    }
    @Test void mixedRequestSeparatesServerFactsFromSemanticDeclarationAndResidualScope() {
        var topic=new RecommendationConstraint(TOPIC,"ocean exploration","ocean exploration",List.of("ocean exploration"));
        var p=EvidenceResponsibilityContract.prepare(context(rules(condition(MEDIA,"MOVIE"),condition(MINUTES_MAX,"100"),topic),
                work(1,"Neutral title","An ocean exploration begins.")));
        assertEquals(List.of(0,1),p.request().serverChecks().predicateIndexes());assertEquals(1,p.request().groups().size());
        var checked=verify(p,response(p,"SUPPORTED"));assertEquals("PASS_FOR_EXTRACTED_PREDICATES",checked.candidates().get(0).structuralStatus());
        assertEquals(SemanticDecision.SUPPORTED,checked.candidates().get(0).semanticDecision());assertFalse(checked.meaningCertified());
        var residual=response(p,"SUPPORTED");rows(residual).get(0).put("semanticDecision","INSUFFICIENT_EVIDENCE");
        rows(residual).get(0).put("scope","UNCERTAIN");assertNotNull(verify(p,residual));
        rows(residual).get(0).put("scope","COMPLETE");assertThrows(RuntimeException.class,()->verify(p,residual));
    }
    @Test void responseSchemaHasSeparateSemanticDecisionNoServerVerdictAndOneQuote() {
        var p=prepared();var s=JSON.readTree(JSON.writeValueAsString(schema(p)));
        var properties=s.get("properties").get("judgments").get("items").get("properties");
        assertTrue(properties.has("semanticDecision"));assertFalse(properties.has("structuralStatus"));assertFalse(properties.has("decision"));
        assertEquals(1,properties.get("evidence").get("maxItems").asInt());
        assertEquals(1,properties.get("groups").get("items").get("properties").get("evidence").get("maxItems").asInt());
        assertFalse(s.get("additionalProperties").asBoolean());
    }
    @Test void unknownAndInsufficientAbstentionsRequireNoCitation() {
        for(String d:List.of("UNKNOWN","INSUFFICIENT_EVIDENCE")) {
            var p=prepared();var r=verify(p,response(p,d));assertEquals(2,r.candidates().size());
            assertEquals(SemanticDecision.valueOf(d),r.candidates().get(0).semanticDecision());assertFalse(r.applicationEligible());
        }
    }
    @Test void semanticSupportNeedsNonGenreQuoteAndResolvedRelationsAndCentrality() {
        reject(b->rows(b).get(0).put("evidence",List.of()));
        reject(b->group(b).put("evidence",List.of()));
        reject(b->group(b).put("relationship","UNKNOWN"));reject(b->group(b).put("centrality","INCIDENTAL"));
        reject(b->rows(b).get(0).put("scope","UNCERTAIN"));
        reject(b->group(b).put("evidence",List.of(object("field","GENRES","quote","drama"))));
        reject(b->rows(b).get(0).put("evidence",List.of(object("field","GENRES","quote","drama"))));
    }
    @Test void contradictionsNeedVisibleSemanticEvidenceAndNeverBecomeTruthCertificates() {
        var p=prepared();assertNotNull(verify(p,response(p,"CONTRADICTED")));
        var missing=response(p,"CONTRADICTED");rows(missing).get(0).put("evidence",List.of());assertThrows(RuntimeException.class,()->verify(p,missing));
        var b=response(p,"SUPPORTED");group(b).put("decision","CONTRADICTED");var bad=b;assertThrows(RuntimeException.class,()->verify(p,bad));
        // A real quote can accompany a false interpretation. Contract acceptance must never claim entailment.
        b=response(p,"SUPPORTED");rows(b).get(0).put("reason","This ocean story proves an unrelated alien political relationship.");
        var accepted=verify(p,b);assertEquals("CONTRACT_CHECKED_NOT_ENTAILED",accepted.state());assertFalse(accepted.meaningCertified());
    }
    @Test void rejectsForgedQuotesExtraFieldsIdsGroupsMalformedAndOversizedResponses() {
        reject(b->rows(b).get(0).put("evidence",List.of(object("field","OVERVIEW","quote","invented"))));
        reject(b->rows(b).get(0).put("evidence",List.of(object("field","TYPE","quote","MOVIE"))));
        reject(b->rows(b).get(0).put("structuralStatus","PASS"));reject(b->rows(b).get(0).put("id",999));
        reject(b->rows(b).get(1).put("id",1));reject(b->rows(b).remove(0));
        reject(b->rows(b).get(0).put("groups",List.of()));reject(b->group(b).put("index",1));
        reject(b->group(b).put("index",0.5));reject(b->rows(b).get(0).put("reason"," "));
        reject(b->rows(b).get(0).put("evidence",List.of(object("field","TITLE","quote","海"),object("field","OVERVIEW","quote","主"))));
        var p=prepared();String raw=JSON.writeValueAsString(response(p,"UNKNOWN"));
        for(String text:List.of(raw+"{}",raw.replaceFirst("\\{","{\"fingerprint\":\"duplicate\","),"x".repeat(65537)))
            assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.check(p,text,current(p)));
    }
    @Test void snapshotConditionQuestionAndParentBindingsAreRechecked() {
        var p=prepared();var body=response(p,"UNKNOWN");body.put("fingerprint","0".repeat(64));assertThrows(RuntimeException.class,()->verify(p,body));
        var changed=new LinkedHashMap<>(current(p));changed.remove(1L);
        assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.check(p,JSON.writeValueAsString(response(p,"UNKNOWN")),changed));
        changed.put(1L,work(1,"Changed title","主"));
        assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.check(p,JSON.writeValueAsString(response(p,"UNKNOWN")),changed));
        var forged=new Prepared(p.original(),rules(condition(MEDIA,"TV")),p.request(),p.json());
        assertThrows(RuntimeException.class,()->verify(forged,response(p,"UNKNOWN")));
        var other=EvidenceResponsibilityContract.prepare(context(rules(),work(1,"Other","")));
        assertNotEquals(p.request().fingerprint(),other.request().fingerprint());
    }
    @Test void serverOnlyAlsoRejectsChangedTypeGenreYearAndDurationSnapshots() {
        var original=new CatalogCandidate(1,"Neutral","MOVIE","sf","2010-01-01","",90,null);
        var p=EvidenceResponsibilityContract.prepare(context(rules(condition(MEDIA,"MOVIE"),condition(GENRE_ANY,"sf"),
                condition(YEAR_MIN,"2000"),condition(MINUTES_MAX,"100")),original));
        for(var c:List.of(new CatalogCandidate(1,"Neutral","TV","sf","2010-01-01","",90,null),
                new CatalogCandidate(1,"Neutral","MOVIE","drama","2010-01-01","",90,null),
                new CatalogCandidate(1,"Neutral","MOVIE","sf","2011-01-01","",90,null),
                new CatalogCandidate(1,"Neutral","MOVIE","sf","2010-01-01","",91,null)))
            assertThrows(RuntimeException.class,()->serverOnly(p,catalog(c)));
    }
    @Test void preparationRejectsUnboundConditionsAndOversizedQuestionsOrPools() {
        var base=context(rules(condition(MEDIA,"MOVIE")),work(1,"Neutral",""));
        var wrong=new EvidenceUnionPrototype.Context(RecommendationCriteria.NONE,base.pool(),base.request(),base.requestJson());
        assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(wrong));
        var r=base.request();
        var huge=new EvidenceUnionPrototype.Request(r.protocol(),r.fingerprint(),"x".repeat(4097),r.conditions(),r.groups(),r.candidates(),r.instruction(),r.responseContract());
        var unbounded=new EvidenceUnionPrototype.Context(base.criteria(),base.pool(),huge,JSON.writeValueAsString(huge));
        assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(unbounded));
        var many=java.util.stream.LongStream.rangeClosed(1,25).mapToObj(id->work(id,"Neutral","")).toArray(CatalogCandidate[]::new);
        assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(context(rules(),many)));
        assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(context(rules())));
        assertThrows(RuntimeException.class,()->EvidenceResponsibilityContract.prepare(context(rules(condition(REFERENCE,"ONLY_LAST")),work(1,"Neutral",""))));
    }
    @Test void allRequiredSemanticGroupsAreCheckedEvenWhenTheWholeRequestDefers() {
        var p=EvidenceResponsibilityContract.prepare(context(rules(
                new RecommendationConstraint(TOPIC,"robot relation","robot relation",List.of("robot")),
                new RecommendationConstraint(SETTING,"abandoned world","abandoned world",List.of("abandoned"))),work(1,"Robot","A robot waits.")));
        var missing=response(p,"UNKNOWN");assertNotNull(verify(p,missing));
        rows(missing).get(0).put("groups",List.of(group(missing)));assertThrows(RuntimeException.class,()->verify(p,missing));
        var b=response(p,"UNKNOWN");
        @SuppressWarnings("unchecked") var groups=(List<Map<String,Object>>)rows(b).get(0).get("groups");
        groups.get(1).put("index",0);var duplicate=b;assertThrows(RuntimeException.class,()->verify(p,duplicate));
    }
    @Test void publicEightCaseReplaySeparatesD15WithoutRewritingPreviousDecisions() throws Exception {
        Path root=Path.of("C:/Users/jaehyeon/recommend-backend");
        var manifest=JSON.readTree(Files.readString(EvidenceEvaluationRunnerTest.MANIFEST));
        assertEquals(EvidenceEvaluationRunnerTest.MANIFEST_PIN,sha(EvidenceEvaluationRunnerTest.MANIFEST));
        for(var pin:manifest.get("inputsSha256").properties())assertEquals(pin.getValue().asString(),sha(Path.of(pin.getKey())));
        var fixture=CandidateRankingAuditTest.fixture();Path heldout=Path.of("docs/evaluation/quality-validation-v1.json");
        String heldoutHash=sha(heldout);assertEquals(fixture.get("reserved_validation_sha256").asString(),heldoutHash);
        var comparison=JSON.readTree(Files.readString(Path.of("target/phrase-discovery-prototype-20261127/comparison.json")));
        var plan=EvidenceEvaluationRunnerTest.fixedPlan(manifest,fixture,comparison);
        assertEquals(8,plan.cases().size());assertEquals(20,plan.batches().size());
        var outputs=new ArrayList<Map<String,Object>>();int total=0,structuralOnly=0,semantic=0;
        for(var batch:plan.batches()) {
            var p=EvidenceResponsibilityContract.prepare(batch.context());var all=batch.currentCatalog().get();
            var checked=p.request().groups().isEmpty()?serverOnly(p,all):verify(p,response(p,"UNKNOWN"));
            int count=checked.candidates().size();total+=count;
            if(p.request().groups().isEmpty())structuralOnly+=count;else semantic+=count;
            if(batch.caseId().equals("D15")) {
                assertTrue(p.request().groups().isEmpty());assertTrue(checked.candidates().stream().allMatch(c->c.semanticDecision()==SemanticDecision.NOT_REQUESTED));
                assertTrue(p.request().candidates().stream().allMatch(c->c.type().equals("MOVIE")));
            }
            outputs.add(object("batchId",batch.id(),"caseId",batch.caseId(),"request",p.request(),
                    "responseSchema",p.request().groups().isEmpty()?null:schema(p),"offlineResult",checked));
        }
        assertEquals(73,total);assertEquals(12,structuralOnly);assertEquals(61,semantic);
        Path previous=root.resolve("target/evidence-single-quote-20261127/paid/result.json");
        String priorHash=sha(previous);assertEquals("2c7e6ab65d54591ef90d7d542666328cd5cfc9a1c874f330b9d34e4625b05601",priorHash);
        var paid=JSON.readTree(Files.readString(previous));int oldSupported=0,oldInsufficient=0;
        for(var b:paid.get("batches"))if(b.get("batchId").asString().startsWith("D15-"))for(var r:b.get("checked").get("reviews")) {
            if(r.get("decision").asString().equals("SUPPORTED"))oldSupported++;
            if(r.get("decision").asString().equals("INSUFFICIENT_EVIDENCE"))oldInsufficient++;
        }
        assertEquals(4,oldSupported);assertEquals(8,oldInsufficient);
        Path out=Path.of("target/evidence-responsibility-contract-20261129");Files.createDirectories(out);
        var report=object("protocol",PROTOCOL,"sourceSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceResponsibilityContract.java")),
                "testSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceResponsibilityContractTest.java")),
                "cases",8,"emptyCases",1,"batches",20,"candidatePairs",total,"serverOnlyPairs",structuralOnly,
                "syntheticSemanticUnknownPairs",semantic,"priorD15Supported",oldSupported,"priorD15Insufficient",oldInsufficient,
                "priorResultSha256",priorHash,"heldoutSha256",heldoutHash,"heldoutParsed",false,"annotationOraclesUsed",false,
                "providerCalls",0,"newPaidReservationsUsd","0","cumulativePaidReservationUsd","1.701286200","actualBilledUsd","UNKNOWN",
                "semanticQuality","UNJUDGED","independentHumanReviews",0,"wholeRequestVerified",false,"meaningCertified",false,"applicationEligible",false,
                "observations",outputs);
        Files.writeString(out.resolve("offline-review.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(report));
        assertEquals(priorHash,sha(previous));assertEquals(heldoutHash,sha(heldout));
    }
}
