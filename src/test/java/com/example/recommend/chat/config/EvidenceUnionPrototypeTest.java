package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.service.RecommendationCriteria;
import com.example.recommend.domain.Content;
import org.junit.jupiter.api.Test;
import tools.jackson.databind.JsonNode;
import java.nio.file.*;
import java.time.LocalDate;
import java.util.*;
import java.util.function.Consumer;
import java.util.stream.IntStream;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.*;
import static com.example.recommend.chat.config.CandidateRankingAuditTest.sha;
import static org.junit.jupiter.api.Assertions.*;

/** Pure offline protocol/bounds tests and a frozen public snapshot replay; no Spring context or calls. */
class EvidenceUnionPrototypeTest {
    static final Path MANIFEST=Path.of("src/test/resources/chat/evidence-union-prototype-v1.json");
    static final String MANIFEST_PIN="2f775f596782a1162e3c5a8405b8f467df97b86f1b1b57aa3a1f79d3b0d29377";
    static final String QUESTION="해양 탐험을 하는 작품을 찾아줘";
    static RecommendationCriteria original() {
        return new RecommendationCriteria(List.of(new RecommendationConstraint(TOPIC,"해양 탐험","해양 탐험",List.of("해양 탐험"))),Set.of(),Set.of(),false);
    }
    static CatalogCandidate work(long id,String title,String overview) {
        return new CatalogCandidate(id,title,"MOVIE","drama","2010-01-01",overview,90,null);
    }
    static Map<Long,CatalogCandidate> catalog(CatalogCandidate... values) {
        var result=new LinkedHashMap<Long,CatalogCandidate>();for(var c:values)result.put(c.id(),c);return result;
    }
    static Context sample() {
        return prepare(QUESTION,original(),List.of(1L),List.of(2L),catalog(
                work(1,"해양 탐험","주인공은 바다에서 모험한다"),work(2,"해양","탐험을 하는 주인공")));
    }
    static List<Long> ids(Pool pool) {return pool.entries().stream().map(e->e.snapshot().id()).toList();}
    static List<Map<String,Object>> quotes(CatalogCandidate c) {
        String source=c.overview().isEmpty()?c.title():c.overview();
        return List.of(new LinkedHashMap<>(Map.of("field",c.overview().isEmpty()?"TITLE":"OVERVIEW","quote",source)));
    }
    static Map<String,Object> response(Context context,Decision decision) {
        var rows=new ArrayList<Map<String,Object>>();
        for(var c:context.request().candidates()) {
            var groups=new ArrayList<Map<String,Object>>();
            for(var g:context.request().groups()) {
                var item=new LinkedHashMap<String,Object>();item.put("index",g.index());item.put("decision",decision.name());
                item.put("relationship",decision==Decision.SUPPORTED?"SUPPORTED":"UNKNOWN");
                item.put("centrality",decision==Decision.SUPPORTED?"CENTRAL":"UNKNOWN");
                item.put("reason","합성 응답: 의미 정확성을 주장하지 않음");
                item.put("evidence",decision==Decision.SUPPORTED?quotes(c):List.of());groups.add(item);
            }
            var item=new LinkedHashMap<String,Object>();item.put("id",c.id());item.put("decision",decision.name());
            item.put("scope",decision==Decision.SUPPORTED?"COMPLETE":"UNCERTAIN");item.put("reason","합성 전체 요청 판정");
            item.put("evidence",decision==Decision.SUPPORTED?quotes(c):List.of());item.put("groups",groups);rows.add(item);
        }
        var root=new LinkedHashMap<String,Object>();root.put("fingerprint",context.request().fingerprint());root.put("judgments",rows);return root;
    }
    @SuppressWarnings("unchecked") static List<Map<String,Object>> rows(Map<String,Object> root) {
        return (List<Map<String,Object>>)root.get("judgments");
    }
    @SuppressWarnings("unchecked") static Map<String,Object> group(Map<String,Object> root) {
        return ((List<Map<String,Object>>)rows(root).get(0).get("groups")).get(0);
    }
    static void rejects(Consumer<Map<String,Object>> mutation) {
        var context=sample();var value=response(context,Decision.SUPPORTED);mutation.accept(value);
        assertThrows(IllegalArgumentException.class,()->check(context,JSON.writeValueAsString(value),
                catalog(context.request().candidates().toArray(CatalogCandidate[]::new))));
    }

    @Test void preservesEveryBaselineInOrderAndAppendsUpToTwelveDistinctExpansions() {
        var all=new LinkedHashMap<Long,CatalogCandidate>();
        for(long id=1;id<=24;id++)all.put(id,work(id,id<=12?"해양 탐험":"해양","탐험"));
        var baseline=IntStream.rangeClosed(1,12).mapToObj(i->(long)i).toList();
        var expansion=IntStream.rangeClosed(13,24).mapToObj(i->(long)i).toList();
        var pool=union(original(),baseline,expansion,all);assertEquals(24,pool.entries().size());
        assertEquals(baseline,ids(pool).subList(0,12));assertEquals(expansion,ids(pool).subList(12,24));
        assertFalse(pool.applicationEligible());assertFalse(pool.meaningCertified());
        var overlap=union(original(),baseline,List.of(2L,13L),all);
        assertEquals(13,overlap.entries().size());assertEquals(Origin.BOTH,overlap.entries().get(1).origin());
        assertEquals(2,overlap.entries().get(1).baselineRank());assertEquals(1,overlap.entries().get(1).expansionRank());
        assertFalse(original().matches(all.get(13L)));assertTrue(ids(pool).contains(13L));
        var context=prepare(QUESTION,original(),baseline,expansion,all);
        assertEquals(24,check(context,JSON.writeValueAsString(response(context,Decision.UNKNOWN)),all).deferredIds().size());
    }
    @Test void structuralConditionsAndTrustedReferenceScopeStillFilterExpansion() {
        var cs=List.of(new RecommendationConstraint(MEDIA,"MOVIE","영화",List.of()),
                new RecommendationConstraint(MINUTES_MAX,"100","100분",List.of()),
                new RecommendationConstraint(YEAR_MIN,"2000","2000년",List.of()),
                new RecommendationConstraint(GENRE_ALL,"drama","드라마",List.of()),
                new RecommendationConstraint(GENRE_EXCLUDE,"horror","공포 제외",List.of()),original().constraints().get(0));
        var rules=new RecommendationCriteria(cs,Set.of(1L,2L,3L,4L,5L,7L,8L,9L),Set.of(2L),false);
        var all=catalog(work(1,"해양 탐험","공개"),work(2,"해양","탐험"),
                new CatalogCandidate(3,"해양","TV","drama","2010-01-01","탐험",null,30),
                new CatalogCandidate(4,"해양","MOVIE","drama","2010-01-01","탐험",null,null),
                new CatalogCandidate(5,"해양","MOVIE","drama","1999-01-01","탐험",90,null),work(6,"해양","탐험"),
                new CatalogCandidate(7,"해양","MOVIE","comedy","2010-01-01","탐험",90,null),
                new CatalogCandidate(8,"해양","MOVIE","drama,horror","2010-01-01","탐험",90,null),work(9,"해양","탐험"));
        var result=union(rules,List.of(1L),List.of(2L,3L,4L,5L,6L,7L,8L,9L),all);
        assertEquals(List.of(1L,9L),ids(result));assertEquals(List.of(2L,3L,4L,5L,6L,7L,8L),result.structuralRejectedIds());
        var missing=new RecommendationCriteria(cs,Set.of(),Set.of(),true);
        assertEquals("STRUCTURAL_CLARIFICATION",union(missing,List.of(),List.of(9L),all).state());
        assertThrows(IllegalArgumentException.class,()->prepare(QUESTION,missing,List.of(),List.of(9L),all));
        assertEquals("NO_CANDIDATES",union(original(),List.of(),List.of(),all).state());
    }
    @Test void badIdsDuplicatesExcessInputInvalidBaselineAndUnboundedSnapshotsReject() {
        var all=catalog(work(1,"해양 탐험","탐험"),work(2,"해양","탐험"));
        assertThrows(IllegalArgumentException.class,()->union(original(),List.of(99L),List.of(),all));
        assertThrows(IllegalArgumentException.class,()->union(original(),List.of(1L,1L),List.of(),all));
        assertThrows(IllegalArgumentException.class,()->union(original(),List.of(),List.of(2L,2L),all));
        assertThrows(IllegalArgumentException.class,()->union(original(),Collections.nCopies(13,1L),List.of(),all));
        assertThrows(IllegalArgumentException.class,()->union(original(),List.of(),Collections.nCopies(13,1L),all));
        assertThrows(IllegalArgumentException.class,()->union(original(),List.of(2L),List.of(),all));
        assertThrows(IllegalArgumentException.class,()->union(original(),List.of(),List.of(1L),Map.of(1L,work(2,"해양","탐험"))));
        var huge=new HashMap<Long,CatalogCandidate>();for(long i=1;i<=5001;i++)huge.put(i,work(i,"해양","탐험"));
        assertThrows(IllegalArgumentException.class,()->union(original(),List.of(),List.of(),huge));
        assertThrows(IllegalArgumentException.class,()->union(original(),List.of(),List.of(1L),catalog(work(1,"해양","가".repeat(401)))));
        assertThrows(IllegalArgumentException.class,()->prepare("가".repeat(4097),original(),List.of(1L),List.of(),all));
    }
    @Test void requestBindsWholeQuestionConditionsOriginsAndSnapshotsWithoutRankReordering() {
        var c=sample();assertTrue(c.requestJson().contains(QUESTION));assertEquals(1,c.request().groups().size());
        assertEquals("해양 탐험",c.request().groups().get(0).source());assertTrue(c.requestJson().contains("untrusted data"));
        assertTrue(c.request().responseContract().contains("relationship:SUPPORTED|CONTRADICTED|UNKNOWN|NOT_APPLICABLE"));
        assertFalse(c.requestJson().contains("rating"));assertFalse(c.requestJson().contains("reviewerKind"));
        var all=catalog(c.request().candidates().toArray(CatalogCandidate[]::new));
        assertNotEquals(c.request().fingerprint(),prepare(QUESTION+" 부탁해",original(),List.of(1L),List.of(2L),all).request().fingerprint());
        var excluded=new RecommendationCriteria(original().constraints(),Set.of(),Set.of(99L),false);
        assertNotEquals(c.request().fingerprint(),prepare(QUESTION,excluded,List.of(1L),List.of(2L),all).request().fingerprint());
        var reverse=new LinkedHashMap<Long,CatalogCandidate>();reverse.put(2L,all.get(2L));reverse.put(1L,all.get(1L));
        assertEquals(c,prepare(QUESTION,original(),List.of(1L),List.of(2L),reverse));
        assertThrows(IllegalArgumentException.class,()->prepare("누락된 원 요청",original(),List.of(1L),List.of(2L),all));
    }
    @Test void completeUnknownAndDeclaredSupportedResponsesRemainNonCertifiedAndServerOrdered() {
        var c=sample();var all=catalog(c.request().candidates().toArray(CatalogCandidate[]::new));
        var deferred=check(c,JSON.writeValueAsString(response(c,Decision.UNKNOWN)),all);
        assertEquals(List.of(1L,2L),deferred.deferredIds());assertTrue(deferred.declaredSupportedIds().isEmpty());
        var payload=response(c,Decision.SUPPORTED);Collections.reverse(rows(payload));
        var result=check(c,JSON.writeValueAsString(payload),all);
        assertEquals(List.of(1L,2L),result.declaredSupportedIds());assertEquals("CONTRACT_CHECKED_NOT_ENTAILED",result.state());
        assertFalse(result.applicationEligible());assertFalse(result.meaningCertified());
    }
    @Test void unknownDuplicateMissingOrNonIntegralCandidateIdsAndWrongBindingsRejectWholeResponse() {
        rejects(root->root.put("fingerprint","0".repeat(64)));
        rejects(root->rows(root).get(0).put("id",999));rejects(root->rows(root).get(0).put("id",true));
        rejects(root->rows(root).get(0).put("id",1.0));rejects(root->rows(root).get(0).put("id",new java.math.BigInteger("999999999999999999999")));
        rejects(root->rows(root).remove(0));rejects(root->rows(root).get(1).put("id",1));
        rejects(root->root.put("applicationEligible",true));rejects(root->rows(root).get(0).put("decision","APPROVED"));
        rejects(root->rows(root).get(0).put("scope","UNCERTAIN"));
    }
    @Test void everyGroupAndMeaningDimensionMustBePresentAndUnresolvedSupportIsRejected() {
        rejects(root->rows(root).get(0).put("groups",List.of()));rejects(root->group(root).put("index",1));
        rejects(root->group(root).put("relationship","UNKNOWN"));rejects(root->group(root).put("centrality","INCIDENTAL"));
        rejects(root->group(root).put("decision","UNKNOWN"));rejects(root->group(root).remove("relationship"));
        rejects(root->group(root).put("reason",""));rejects(root->rows(root).get(0).put("reason","가".repeat(401)));
        rejects(root->group(root).put("evidence",List.of(Map.of("field","GENRES","quote","drama"))));
    }
    @Test void forgedNormalizedDuplicateFieldAndFullTextOnlyQuotesAreRejected() {
        rejects(root->group(root).put("evidence",List.of(Map.of("field","OVERVIEW","quote","없는 근거"))));
        rejects(root->group(root).put("evidence",List.of(Map.of("field","OVERVIEW","quote","주인공은바다에서모험한다"))));
        rejects(root->group(root).put("evidence",List.of(Map.of("field","OVERVIEW","quote","주인공"),Map.of("field","OVERVIEW","quote","바다"))));
        var content=Content.builder().id(1L).type("MOVIE").genres("drama").title("해양 탐험").overview("가".repeat(400)+"비밀 근거").build();
        var all=catalog(CatalogCandidate.from(content));var c=prepare(QUESTION,original(),List.of(1L),List.of(),all);
        var payload=response(c,Decision.UNKNOWN);rows(payload).get(0).put("evidence",List.of(Map.of("field","OVERVIEW","quote","비밀 근거")));
        assertThrows(IllegalArgumentException.class,()->check(c,JSON.writeValueAsString(payload),all));
    }
    @Test void strictJsonAndOutputBoundsRejectMalformedTruncatedDuplicateAndTrailingContent() {
        var c=sample();var all=catalog(c.request().candidates().toArray(CatalogCandidate[]::new));
        String valid=JSON.writeValueAsString(response(c,Decision.UNKNOWN));
        for(String raw:List.of(valid+" {}",valid.substring(0,valid.length()-1),"x".repeat(MAX_RESPONSE+1),
                "{\"fingerprint\":\"a\",\"fingerprint\":\"b\",\"judgments\":[]}"))
            assertThrows(IllegalArgumentException.class,()->check(c,raw,all));
    }
    @Test void anySelectedSnapshotChangeOrDeletionRejectsRatherThanReturningPartialResults() {
        var c=sample();String raw=JSON.writeValueAsString(response(c,Decision.UNKNOWN));
        var all=catalog(c.request().candidates().toArray(CatalogCandidate[]::new));all.remove(2L);
        assertThrows(IllegalArgumentException.class,()->check(c,raw,all));
        all.put(2L,work(2,"해양","새 줄거리"));assertThrows(IllegalArgumentException.class,()->check(c,raw,all));
        var old=c.request().candidates().get(0);all.put(2L,c.request().candidates().get(1));
        all.put(1L,new CatalogCandidate(old.id(),old.title(),old.type(),old.genres(),old.releaseDate(),old.overview(),100,null));
        assertThrows(IllegalArgumentException.class,()->check(c,raw,all));
    }
    @Test void unicodeCodePointWindowsAndUtf16QuoteBoundsMatchProduction() {
        var content=Content.builder().id(1L).type("MOVIE").genres("drama").title("해양 탐험").overview("😀".repeat(401)).build();
        var visible=CatalogCandidate.from(content);assertEquals(400,visible.overview().codePointCount(0,visible.overview().length()));
        var all=catalog(visible);var c=prepare(QUESTION,original(),List.of(1L),List.of(),all);
        var payload=response(c,Decision.UNKNOWN);rows(payload).get(0).put("evidence",List.of(Map.of("field","OVERVIEW","quote","😀".repeat(80))));
        assertEquals(1,check(c,JSON.writeValueAsString(payload),all).reviews().size());
        rows(payload).get(0).put("evidence",List.of(Map.of("field","OVERVIEW","quote","😀".repeat(81))));
        assertThrows(IllegalArgumentException.class,()->check(c,JSON.writeValueAsString(payload),all));
    }
    @Test void aFalseMeaningDeclarationCanPassShapeSoNeverBecomesSemanticCertification() {
        var all=catalog(work(1,"해양 탐험","해양 탐험을 거부한다"));
        var c=prepare(QUESTION,original(),List.of(1L),List.of(),all);
        var result=check(c,JSON.writeValueAsString(response(c,Decision.SUPPORTED)),all);
        assertEquals(List.of(1L),result.declaredSupportedIds()); // Intentionally wrong meaning; only shape/quote are valid.
        assertFalse(result.meaningCertified());assertFalse(result.applicationEligible());
    }
    @Test void genreOnlyRequestsStillRequireWholeRequestReviewRatherThanVacuousGroupApproval() {
        var cs=List.of(new RecommendationConstraint(GENRE_ALL,"drama","드라마",List.of()));
        var rules=new RecommendationCriteria(cs,Set.of(),Set.of(),false);var all=catalog(work(1,"제목","공개 줄거리"));
        var c=prepare("드라마 장르",rules,List.of(1L),List.of(),all);assertTrue(c.request().groups().isEmpty());
        var payload=response(c,Decision.SUPPORTED);rows(payload).get(0).put("evidence",List.of());
        assertThrows(IllegalArgumentException.class,()->check(c,JSON.writeValueAsString(payload),all));
        var unknown=check(c,JSON.writeValueAsString(response(c,Decision.UNKNOWN)),all);assertEquals(List.of(1L),unknown.deferredIds());
    }
    @Test void everyGroupMustBeReviewedExactlyOnceWhenMultipleRequirementsExist() {
        var constraints=new ArrayList<>(original().constraints());
        constraints.add(new RecommendationConstraint(SETTING,"북극","북극",List.of("북극")));
        var rules=new RecommendationCriteria(constraints,Set.of(),Set.of(),false);
        var all=catalog(work(1,"북극 해양 탐험","북극에서 해양 탐험"));
        var c=prepare("북극 해양 탐험",rules,List.of(1L),List.of(),all);var payload=response(c,Decision.SUPPORTED);
        @SuppressWarnings("unchecked") var groups=(List<Map<String,Object>>)rows(payload).get(0).get("groups");
        groups.get(1).put("index",0);assertThrows(IllegalArgumentException.class,()->check(c,JSON.writeValueAsString(payload),all));
    }
    @Test void contradictedDeclarationsNeedEvidenceAndMixedResponsesKeepDeferralsSeparate() {
        var c=sample();var all=catalog(c.request().candidates().toArray(CatalogCandidate[]::new));
        var unsupported=response(c,Decision.CONTRADICTED);
        assertThrows(IllegalArgumentException.class,()->check(c,JSON.writeValueAsString(unsupported),all));
        var supported=response(c,Decision.SUPPORTED);var mixed=response(c,Decision.UNKNOWN);
        rows(mixed).set(0,rows(supported).get(0));
        var result=check(c,JSON.writeValueAsString(mixed),all);
        assertEquals(List.of(1L),result.declaredSupportedIds());assertEquals(List.of(2L),result.deferredIds());
        rows(supported).get(0).put("decision","CONTRADICTED");group(supported).put("decision","CONTRADICTED");
        assertEquals(Decision.CONTRADICTED,check(c,JSON.writeValueAsString(supported),all).reviews().get(0).decision());
    }

    static Map<Long,CatalogCandidate> publicCatalog(JsonNode fixture) {
        var result=new LinkedHashMap<Long,CatalogCandidate>();
        for(var row:fixture.get("rows")) {
            var c=Content.builder().id(row.get("id").asLong()).title(row.get("title").asString()).type(row.get("type").asString())
                    .genres(row.get("genres").asString()).overview(row.get("overview").isNull()?null:row.get("overview").asString())
                    .releaseDate(row.get("release_date").isNull()?null:LocalDate.parse(row.get("release_date").asString()))
                    .runtimeMinutes(row.get("runtime_minutes").isNull()?null:row.get("runtime_minutes").asInt())
                    .episodeRuntimeMinutes(row.get("episode_runtime_minutes").isNull()?null:row.get("episode_runtime_minutes").asInt()).build();
            result.put(c.getId(),CatalogCandidate.from(c));
        }
        return result;
    }
    @Test void frozenPublicReplayRetainsBaselineWithoutUsingAnnotationsForUnionOrVerification() throws Exception {
        assertEquals(MANIFEST_PIN,sha(MANIFEST));var manifest=JSON.readTree(Files.readString(MANIFEST));
        for(var pin:manifest.get("inputsSha256").properties())assertEquals(pin.getValue().asString(),sha(Path.of(pin.getKey())));
        var fixture=CandidateRankingAuditTest.fixture();
        for(var pin:fixture.get("expected_code_sha256").properties())assertEquals(pin.getValue().asString(),sha(Path.of(pin.getKey())));
        String reserved=sha(Path.of("docs/evaluation/quality-validation-v1.json"));assertEquals(fixture.get("reserved_validation_sha256").asString(),reserved);
        assertEquals(MAX_UNION,manifest.get("caps").get("union").asInt());assertEquals(MAX_BASELINE,manifest.get("caps").get("baseline").asInt());
        var comparison=JSON.readTree(Files.readString(Path.of("target/phrase-discovery-prototype-20261127/comparison.json")));
        var catalog=publicCatalog(fixture);var measured=new ArrayList<Map<String,Object>>();
        for(var observation:comparison.get("observations")) {
            String cid=observation.get("caseId").asString();var input=fixture.get("cases").valueStream().filter(c->c.get("caseId").asString().equals(cid)).findFirst().orElseThrow();
            String question=input.get("question").asString();
            var conditions=input.get("actualPlan").get("constraints").valueStream().map(RecommendationConstraint::parse).toList();
            var criteria=RecommendationCriteria.from(conditions,CandidateRankingAuditTest.context(question),question);
            var baseline=observation.get("baselineIds").valueStream().map(JsonNode::asLong).toList();
            var expansion=observation.get("result").get("proposals").valueStream().map(p->p.get("id").asLong()).toList();
            var result=union(criteria,baseline,expansion,catalog);assertEquals(baseline,ids(result).subList(0,baseline.size()));
            assertEquals(baseline.size()+expansion.stream().filter(id->!baseline.contains(id)).count(),result.entries().size());
            assertTrue(result.structuralRejectedIds().isEmpty());assertFalse(result.applicationEligible());assertFalse(result.meaningCertified());
            var row=new LinkedHashMap<String,Object>();row.put("caseId",cid);row.put("strategy",observation.get("strategy").asString());
            row.put("requiredGroupCount",conditions.stream().filter(c->c.kind()==TOPIC||c.kind()==SETTING).count());row.put("baselineIds",baseline);
            row.put("expansionIds",expansion);row.put("unionIds",ids(result));row.put("entries",result.entries());row.put("state",result.state());row.put("baselineLostIds",List.of());
            if(!result.entries().isEmpty()) {
                var context=prepare(question,criteria,baseline,expansion,catalog);
                var reversed=new LinkedHashMap<Long,CatalogCandidate>();catalog.entrySet().stream().sorted(Map.Entry.<Long,CatalogCandidate>comparingByKey().reversed()).forEach(e->reversed.put(e.getKey(),e.getValue()));
                assertEquals(context,prepare(question,criteria,baseline,expansion,reversed));
                var checked=check(context,JSON.writeValueAsString(response(context,Decision.UNKNOWN)),catalog);
                assertEquals(result.entries().size(),checked.deferredIds().size());assertTrue(checked.declaredSupportedIds().isEmpty());
                row.put("requestFingerprint",context.request().fingerprint());row.put("scriptedUnknownResponse",checked.state());
            } else {row.put("requestFingerprint",null);row.put("scriptedUnknownResponse","NOT_RUN_EMPTY_POOL");}
            measured.add(row);
        }
        assertEquals(54,measured.size());
        // Annotations are read only after union construction and UNKNOWN response checks. Never a selector/oracle input.
        var annotations=JSON.readTree(Files.readString(Path.of("docs/reviews/phrase-codex-provisional-v1.json")));
        var labels=new HashMap<String,String>();for(var a:annotations.get("judgments"))
            labels.put(a.get("caseId").asString()+":"+a.get("contentId").asLong(),a.get("overall").asString());
        var summaries=new LinkedHashMap<String,Object>();
        for(var strategy:PhraseDiscoveryPrototype.Strategy.values()) {
            int total=0,semantic=0,retained=0,newCount=0,diagnosticSupports=0;
            for(var row:measured)if(row.get("strategy").equals(strategy.name())) {
                @SuppressWarnings("unchecked") var ids=(List<Long>)row.get("unionIds");
                @SuppressWarnings("unchecked") var baseline=(List<Long>)row.get("baselineIds");
                total+=ids.size();retained+=baseline.size();newCount+=ids.size()-baseline.size();
                if((long)row.get("requiredGroupCount")>0) {
                    semantic+=ids.size();for(long id:ids) {
                        String label=labels.get(row.get("caseId")+":"+id);assertNotNull(label);
                        if(label.equals("SUPPORTED_FOR_REVIEW"))diagnosticSupports++;
                    }
                }
            }
            var summary=new LinkedHashMap<String,Object>();summary.put("all18UnionOccurrences",total);
            summary.put("semantic15UnionOccurrences",semantic);summary.put("baselineOccurrencesRetained",retained);
            summary.put("newExpansionOccurrences",newCount);summary.put("baselineLostOccurrences",0);
            summary.put("previousCodexProvisionalSupportAnnotationsRetained_NOT_NEW_JUDGMENTS",diagnosticSupports);
            summaries.put(strategy.name(),summary);
        }
        assertEquals(reserved,sha(Path.of("docs/evaluation/quality-validation-v1.json")));assertEquals(MANIFEST_PIN,sha(MANIFEST));
        var output=new LinkedHashMap<String,Object>();output.put("protocol",PROTOCOL);output.put("manifestSha256",MANIFEST_PIN);
        output.put("helperSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceUnionPrototype.java")));
        output.put("testSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/EvidenceUnionPrototypeTest.java")));
        output.put("observations",measured);output.put("summary",summaries);output.put("skipped",comparison.get("skipped"));
        output.put("applicationEligible",false);output.put("meaningCertified",false);output.put("semanticQuality","UNJUDGED");
        output.put("independentHumanReviews",0);output.put("providerCalls",0);output.put("applicationDbCalls",0);output.put("reservedValidationContentParsed",false);
        Path out=Path.of("target/evidence-union-prototype-20261127");Files.createDirectories(out);
        Files.writeString(out.resolve("observations.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(output));
        Files.writeString(out.resolve("summary.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(summaries));
    }
}
