package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.service.*;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.*;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.context.annotation.Import;
import tools.jackson.databind.JsonNode;
import javax.sql.DataSource;
import java.nio.file.*;
import java.util.*;
import java.util.stream.IntStream;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;
import static com.example.recommend.chat.config.PhraseDiscoveryPrototype.*;
import static com.example.recommend.chat.config.CandidateRankingAuditTest.*;
import static org.junit.jupiter.api.Assertions.*;

/** Offline proposal comparison only. Actual structural SQL executes in H2. */
@DataJpaTest(showSql=false,properties={"spring.jpa.hibernate.ddl-auto=create-drop","spring.jpa.database-platform=org.hibernate.dialect.H2Dialect"})
@Import({CatalogRetriever.class,ReviewedMetadataSearch.class})
class PhraseDiscoveryPrototypeTest {
    static final Path MANIFEST=Path.of("src/test/resources/chat/phrase-discovery-prototype-v1.json");
    static final String MANIFEST_PIN="4a6b12addbaa9785a85ed38be14c173d30253db52094e46acd6f6699626f1de5";
    static final Path OUT=Path.of("target/phrase-discovery-prototype-20261127");
    @Autowired DataSource source;
    @Autowired EntityManager em;
    @Autowired CatalogRetriever retriever;
    CandidateRankingAuditTest harness;
    @BeforeEach void h2Only() throws Exception {
        harness=new CandidateRankingAuditTest();harness.source=source;harness.em=em;harness.retriever=retriever;harness.h2Only();
    }
    static Work work(long id,String title,String overview,String type,String genres,int year,Integer minutes) {
        return new Work(new CatalogCandidate(id,title,type,genres,year+"-01-01",overview,
                type.equals("MOVIE")?minutes:null,type.equals("TV")?minutes:null),1,0);
    }
    static Work work(long id,String title,String overview){return work(id,title,overview,"MOVIE","drama",2010,90);}
    static List<Long> proposalIds(Result result){return result.proposals().stream().map(Proposal::id).toList();}

    @Test void normalizationAndGrammaticalTokensHaveNoQuerySpecificSynonyms() {
        assertEquals(List.of("deep","sea","exploration"),tokens("ＤＥＥＰ-sea exploration"));
        assertEquals(List.of("바다","항해"),tokens("바다에서 항해를"));
        assertEquals(List.of("고양"),tokens("고양이")); // Heuristic suffix removal, not a morphological truth claim.
        assertFalse(startsAtWord("모조리","조리"));assertTrue(startsAtWord("조리하는","조리"));
    }
    @Test void literalAnyAndAllAreDifferentDiscoveryPolicies() {
        var original=criteria(c(TOPIC,"topic","해양 탐험"));
        var pool=List.of(work(1,"해양","탐험"),work(2,"해양","도시"),work(3,"모해양","도시"));
        assertTrue(search(original,pool,Strategy.NORMALIZED_LITERAL).proposals().isEmpty());
        assertEquals(Set.of(1L,2L),new HashSet<>(proposalIds(search(original,pool,Strategy.TOKEN_ANY))));
        var all=search(original,pool,Strategy.TOKEN_ALL);
        assertEquals(List.of(1L),proposalIds(all));assertFalse(all.proposals().get(0).originalVisibleLiteralGateMatches());
        assertFalse(all.applicationEligible());assertEquals("UNJUDGED",all.semanticQuality());
    }
    @Test void everySemanticGroupIsRequiredAndAllTokensCannotBeMixedAcrossAlternatives() {
        var original=criteria(c(TOPIC,"first","해양 탐험","도시 음악"),c(SETTING,"second","북극 겨울"));
        var pool=List.of(work(1,"해양","음악 북극 겨울"),work(2,"해양 탐험","북극 겨울"),work(3,"해양 탐험","여름"));
        assertEquals(List.of(2L),proposalIds(search(original,pool,Strategy.TOKEN_ALL)));
        assertEquals(Set.of(1L,2L),new HashSet<>(proposalIds(search(original,pool,Strategy.TOKEN_ANY))));
    }
    @Test void structuralMediaDurationYearGenresAndReferenceScopeAreStillEnforced() {
        var original=new RecommendationCriteria(List.of(c(MEDIA,"MOVIE"),c(MINUTES_MAX,"100"),c(YEAR_MIN,"2000"),
                c(GENRE_ALL,"drama"),c(GENRE_EXCLUDE,"horror"),c(TOPIC,"topic","해양 탐험")),
                Set.of(1L,2L,3L,4L,5L,7L,8L),Set.of(2L),false);
        var pool=List.of(work(1,"해양","탐험"),work(2,"해양","탐험"),work(3,"해양","탐험","TV","drama",2010,30),
            work(4,"해양","탐험","MOVIE","drama",2010,null),work(5,"해양","탐험","MOVIE","drama",1990,90),
            work(6,"해양","탐험"),work(7,"해양","탐험","MOVIE","drama,horror",2010,90),work(8,"해양","탐험","MOVIE","comedy",2010,90));
        var result=search(original,pool,Strategy.TOKEN_ANY);
        assertEquals(List.of(1L),proposalIds(result));assertEquals(7,result.structuralRejected());
        assertTrue(structural(original).matches(pool.get(0).candidate()));assertFalse(original.matches(pool.get(0).candidate()));
    }
    @Test void boundsAndMissingGroupsAbstainInsteadOfSilentlyRelaxingConditions() {
        var w=work(1,"해양","탐험");var original=criteria(c(TOPIC,"topic","해양 탐험"));
        assertThrows(IllegalArgumentException.class,()->search(original,Collections.nCopies(5001,w),Strategy.TOKEN_ANY));
        assertThrows(IllegalArgumentException.class,()->search(original,List.of(w,w),Strategy.TOKEN_ANY));
        assertEquals("NO_SEARCHABLE_TOKENS",query(criteria(c(TOPIC,"topic","★★"))).state());
        var missing=new RecommendationCriteria(original.constraints(),Set.of(),Set.of(),true);
        assertEquals("STRUCTURAL_CLARIFICATION",search(missing,List.of(w),Strategy.TOKEN_ANY).state());
        var words=IntStream.range(0,32).mapToObj(i->""+(char)('a'+i/26)+(char)('a'+i%26)).toList();
        var phrases=IntStream.range(0,4).mapToObj(i->String.join(" ",words.subList(i*8,(i+1)*8))).toList();
        var tooMany=criteria(new RecommendationConstraint(TOPIC,"first","진단",phrases),c(SETTING,"second","zz"));
        assertEquals("LIMIT_EXCEEDED",search(tooMany,List.of(w),Strategy.TOKEN_ANY).state());
        assertEquals("NO_REQUIRED_SEMANTIC_GROUPS",search(criteria(c(MOOD,"soft","해양")),List.of(w),Strategy.TOKEN_ANY).state());
    }
    @Test void signalsUseOriginalVisibleQuotesAndDoNotCertifyNegationOrNarrativeMeaning() {
        var original=criteria(c(TOPIC,"topic","해양 탐험"));var w=work(1,"해양 탐험을 거부한다","탐험하지 않는 이야기");
        var result=search(original,List.of(w),Strategy.TOKEN_ALL);
        assertEquals(1,result.proposals().size());assertEquals("UNJUDGED",result.semanticQuality());assertFalse(result.applicationEligible());
        for(var signal:result.proposals().get(0).signals()) {
            assertTrue(List.of(w.candidate().title(),w.candidate().overview()).contains(signal.originalQuote()));
            assertTrue(startsAtWord(normalized(signal.originalQuote()),signal.normalizedToken()));
        }
        var content=com.example.recommend.domain.Content.builder().id(2L).type("MOVIE").title("해양")
                .overview("가".repeat(401)+" 탐험").build();
        var clipped=new Work(CatalogCandidate.from(content),0,0);
        assertTrue(search(original,List.of(clipped),Strategy.TOKEN_ALL).proposals().isEmpty());
    }
    @Test void rankingIsBoundedPermutationStableAndHonorsExplicitOrdering() {
        var original=criteria(c(TOPIC,"topic","해양 탐험"));
        var pool=IntStream.range(1,16).mapToObj(i->work(i,"해양 탐험","공개 사실")).toList();
        var result=search(original,pool,Strategy.TOKEN_ALL);assertEquals(15,result.matchingBeforeCap());assertEquals(12,result.proposals().size());
        var reverse=new ArrayList<>(pool);Collections.reverse(reverse);assertEquals(result,search(original,reverse,Strategy.TOKEN_ALL));
        var ordered=criteria(c(ORDER,"NEWER"),c(TOPIC,"topic","해양 탐험"));
        var newer=work(20,"해양","도시","MOVIE","drama",2020,90);
        assertEquals(20,search(ordered,List.of(pool.get(0),newer),Strategy.TOKEN_ANY).proposals().get(0).id());
    }
    @Test void manifestPinsTheObservedBaselineWithoutRelevanceGold() throws Exception {
        assertEquals(MANIFEST_PIN,sha(MANIFEST));var m=JSON.readTree(Files.readString(MANIFEST));
        assertEquals(PIN,m.get("baseline_fixture_sha256").asString());assertEquals(18,m.get("baseline").size());assertEquals(6,m.get("skipped").size());
        assertEquals("UNJUDGED",m.get("semantic_quality").asString());assertFalse(m.get("application_eligible").asBoolean());
        assertEquals(MAX_POOL,m.get("caps").get("pool").asInt());assertEquals(MAX_RESULTS,m.get("caps").get("proposals").asInt());
        assertEquals(Arrays.stream(Strategy.values()).map(Enum::name).toList(),m.get("strategies").valueStream().map(JsonNode::asString).toList());
    }

    @Test @EnabledIfSystemProperty(named="phraseDiscoveryPrototype",matches="true")
    void capturedPlansCompareThreeProposalPoliciesWithoutPromotingAnyCandidate() throws Exception {
        var input=fixture();var manifest=JSON.readTree(Files.readString(MANIFEST));assertEquals(MANIFEST_PIN,sha(MANIFEST));
        assertEquals(manifest.get("audit_helper_sha256").asString(),sha(Path.of("src/test/java/com/example/recommend/chat/config/CandidateRankingAuditTest.java")));
        for(var entry:input.get("expected_code_sha256").properties())assertEquals(entry.getValue().asString(),sha(Path.of(entry.getKey())));
        String reserved=sha(Path.of("docs/evaluation/quality-validation-v1.json"));assertEquals(input.get("reserved_validation_sha256").asString(),reserved);
        harness.install(input);harness.enable(input,true);
        var facts=new HashMap<Long,JsonNode>();input.get("rows").forEach(row->facts.put(row.get("id").asLong(),row));
        var observed=new ArrayList<Map<String,Object>>();
        for(var expected:manifest.get("baseline")) {
            String id=expected.get("caseId").asString();var row=input.get("cases").valueStream().filter(r->r.get("caseId").asString().equals(id)).findFirst().orElseThrow();
            String question=row.get("question").asString();var context=context(question);
            var cs=row.get("actualPlan").get("constraints").valueStream().map(RecommendationConstraint::parse).toList();
            var original=retriever.withReviewedAliasExclusions(RecommendationCriteria.from(cs,context,question));assertNull(original.clarification());
            var baseline=retriever.retrieve(context,original);var finalGate=original.shortestKnown(baseline.stream().filter(original::matches).toList());
            var accepted=baseline.stream().filter(original::matches).filter(finalGate::matches).toList();
            assertEquals(expected.get("initialIds").valueStream().map(JsonNode::asLong).toList(),ids(baseline));
            assertEquals(expected.get("acceptedIds").valueStream().map(JsonNode::asLong).toList(),ids(accepted));
            var hardIds=new HashSet<>(ids(harness.hardSql(original)));
            assertEquals(expected.get("hardSqlCount").asInt(),hardIds.size());
            var structural=structural(original);var pool=harness.hardSql(structural);
            assertEquals(expected.get("structuralCountWithoutTopicSetting_DIAGNOSTIC_ONLY").asInt(),pool.size());
            var works=pool.stream().map(c->{var f=facts.get(c.id());return new Work(c,f.get("rating").isNull()?0:f.get("rating").asDouble(),f.get("view_count").isNull()?0:f.get("view_count").asLong());}).toList();
            var byId=new HashMap<Long,Work>();works.forEach(w->byId.put(w.candidate().id(),w));
            for(var strategy:Strategy.values()) {
                var result=search(original,works,strategy);var reverse=new ArrayList<>(works);Collections.reverse(reverse);
                assertEquals(result,search(original,reverse,strategy));assertFalse(result.applicationEligible());assertTrue(result.proposals().size()<=12);
                for(var p:result.proposals()) {
                    var work=byId.get(p.id());assertNotNull(work);assertTrue(structural.matches(work.candidate()));assertTrue(p.signals().size()<=64);
                    for(var signal:p.signals()) {
                        assertEquals(signal.field().equals("TITLE")?work.candidate().title():work.candidate().overview(),signal.originalQuote());
                        assertTrue(startsAtWord(normalized(signal.originalQuote()),signal.normalizedToken()));
                    }
                }
                var measurement=new LinkedHashMap<String,Object>();observed.add(measurement);
                measurement.put("caseId",id);measurement.put("strategy",strategy.name());measurement.put("query",query(original));
                measurement.put("baselineIds",ids(accepted));measurement.put("originalSqlEligibleCount",hardIds.size());measurement.put("result",result);
                measurement.put("outsideOriginalSqlGateIds",proposalIds(result).stream().filter(n->!hardIds.contains(n)).toList());
                measurement.put("lostBaselineTop12Ids",ids(accepted).stream().filter(n->!proposalIds(result).contains(n)).toList());
                measurement.put("newToBaselineTop12Ids",proposalIds(result).stream().filter(n->!ids(accepted).contains(n)).toList());
                measurement.put("stableUnderPoolReversal",true);
            }
        }
        assertEquals(54,observed.size());assertEquals(MANIFEST_PIN,sha(MANIFEST));assertEquals(PIN,sha(FIXTURE));
        assertEquals(reserved,sha(Path.of("docs/evaluation/quality-validation-v1.json")));
        var output=new LinkedHashMap<String,Object>();output.put("protocol",manifest.get("protocol"));output.put("fixtureSha256",PIN);output.put("manifestSha256",MANIFEST_PIN);
        output.put("prototypeSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/PhraseDiscoveryPrototype.java")));
        output.put("testSha256",sha(Path.of("src/test/java/com/example/recommend/chat/config/PhraseDiscoveryPrototypeTest.java")));
        output.put("observations",observed);output.put("skipped",manifest.get("skipped"));output.put("applicationEligible",false);output.put("semanticQuality","UNJUDGED");
        output.put("providerCalls",0);output.put("applicationDbCalls",0);output.put("reservedValidationContentParsed",false);output.put("prototypeMetadataHintsUsed",false);
        Files.createDirectories(OUT);Files.writeString(OUT.resolve("comparison.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(output));
    }
}
