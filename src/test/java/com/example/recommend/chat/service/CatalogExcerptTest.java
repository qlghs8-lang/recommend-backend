package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.domain.Content;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;

class CatalogExcerptTest {
    static RecommendationConstraint topic(String term) { return new RecommendationConstraint(TOPIC,term,term,List.of(term)); }
    static RecommendationCriteria criteria(RecommendationConstraint... constraints) {
        return new RecommendationCriteria(List.of(constraints),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW);
    }
    static Content work(String overview) { return Content.builder().id(7L).type("MOVIE").title("별도 작품").genres("Drama").overview(overview).runtimeMinutes(90).build(); }
    @Test void retrievesLateEvidenceAsOneUnchangedBoundedSourceSpan() {
        String source="평범한 소개다. ".repeat(70)+"요리사가 새로운 식당을 준비한다.";
        var content=work(source);var criteria=criteria(topic("요리"));
        assertFalse(criteria.matches(CatalogCandidate.from(content)));
        var view=CatalogExcerpt.project(content,criteria);assertTrue(criteria.matches(view));
        assertTrue(source.contains(view.overview()));assertTrue(view.overview().contains("요리사가 새로운 식당을 준비한다."));
        assertTrue(view.overview().codePointCount(0,view.overview().length())<=400);
        assertEquals(7,view.id());assertEquals("Drama",view.genres());assertEquals(90,view.runtimeMinutes());assertEquals(source,content.getOverview());
        assertEquals(view,CatalogExcerpt.project(content,criteria));
    }
    @Test void keepsNegationAndUnicodeIntactAndLeavesAlreadySufficientPrefixUnchanged() {
        String negative="😀 요리는 중심 소재가 아니다.";String source="평범한 소개다. ".repeat(70)+negative;
        var criteria=criteria(topic("요리"));var content=work(source);var view=CatalogExcerpt.project(content,criteria);
        assertTrue(view.overview().contains(negative));assertTrue(source.contains(view.overview()));
        assertTrue(view.overview().codePoints().noneMatch(c->c>=0xD800&&c<=0xDFFF));
        content.setTitle("요리 이야기");assertEquals(CatalogCandidate.from(content),CatalogExcerpt.project(content,criteria));
        assertEquals(CatalogCandidate.from(content),CatalogExcerpt.project(content,RecommendationCriteria.NONE));
    }
    @Test void cannotJoinDistantEvidenceOrDropARequiredSettingToFitTheBudget() {
        String source="요리사가 등장한다. "+"설명을 이어간다. ".repeat(100)+"서울에서 만난다.";
        var requested=criteria(topic("요리"),new RecommendationConstraint(SETTING,"서울","서울",List.of("서울")));
        var content=work(source);var view=CatalogExcerpt.project(content,requested);
        assertEquals(CatalogCandidate.from(content),view);assertFalse(requested.matches(view));
        assertTrue(source.contains("요리")&&source.contains("서울"));
    }
    @Test void retainsTopicWordBoundaryChecksInsteadOfTreatingAnEmbeddedSubstringAsEvidence() {
        var requested=criteria(topic("조리"));var content=work("평범한 소개다. ".repeat(70)+"모조리 정리하고 떠난다.");
        var view=CatalogExcerpt.project(content,requested);assertFalse(requested.matches(view));assertEquals(CatalogCandidate.from(content),view);
    }
    @Test void overlongSentencesAndArtificialScanEndAreNotTurnedIntoTruncatedProof() {
        var requested=criteria(topic("요리"));
        for(String raw:List.of("가".repeat(600)+"요리는 중심 소재가 아니다.","앞 문장. ".repeat(300)+"요리"+"가".repeat(210)+"는 중심 소재가 아니다.")) {
            var content=work(raw);var view=CatalogExcerpt.project(content,requested);
            assertEquals(CatalogCandidate.from(content),view);assertFalse(requested.matches(view));
        }
        assertThrows(ChatException.class,()->CatalogExcerpt.project(work("요리"),new RecommendationCriteria(Collections.nCopies(9,topic("요리")),Set.of(),Set.of(),false)));
    }
}
