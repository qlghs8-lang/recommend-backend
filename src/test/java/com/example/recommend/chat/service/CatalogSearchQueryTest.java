package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;

class CatalogSearchQueryTest {
    static RecommendationConstraint c(RecommendationConstraint.Kind kind,String... terms){return new RecommendationConstraint(kind,"theme","사용자 원문",List.of(terms));}
    static RecommendationCriteria criteria(RecommendationConstraint... c){return new RecommendationCriteria(List.of(c),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW);}
    @Test void rewritesOptionalUnicodeAndKoreanParticleFormsUsingExistingGenreAliases(){
        var original=criteria(c(MOOD,"ＣＯＭＥＤＹ를","코미디"),c(SITUATION,"위로를"));
        var query=CatalogSearchQuery.from(original);
        assertTrue(query.terms().containsAll(List.of("ＣＯＭＥＤＹ를","comedy를","comedy","코미디","위로를","위로")));
        assertEquals(2,query.groups().size());
        assertEquals(List.of("ＣＯＭＥＤＹ를","코미디"),original.constraints().get(0).terms());
        assertThrows(UnsupportedOperationException.class,()->query.groups().get(0).add("injected"));
    }
    @Test void neverExpandsRequiredTopicsOrDropsNegationFromMultiwordHints(){
        var query=CatalogSearchQuery.from(criteria(c(TOPIC,"요리를"),c(SETTING,"우주에서"),c(MOOD,"not horror")));
        assertEquals(List.of("요리를","우주에서","not horror"),query.terms());
        assertFalse(query.terms().contains("요리"));assertFalse(query.terms().contains("horror"));
    }
    @Test void retainsOriginalHintsAndCannotExceedExistingThirtyTwoTermBound(){
        var constraints=new ArrayList<RecommendationConstraint>();
        for(int i=0;i<8;i++)constraints.add(c(MOOD,"검색어"+i+"가","search"+i+"b","search"+i+"c","search"+i+"d"));
        var query=CatalogSearchQuery.from(new RecommendationCriteria(constraints,Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW));
        assertEquals(32,query.terms().size());assertTrue(query.terms().containsAll(constraints.stream().flatMap(c->c.terms().stream()).toList()));
    }
    @Test void emptyOrOnlyHardNonLexicalConditionsNeverBecomeRawRequestKeywords(){
        assertTrue(CatalogSearchQuery.from(RecommendationCriteria.NONE).groups().isEmpty());
        var hard=new RecommendationConstraint(MEDIA,"MOVIE","영화",List.of());
        assertTrue(CatalogSearchQuery.from(criteria(hard)).text().isEmpty());
        assertEquals(List.of("literal"),CatalogSearchQuery.literal(List.of("literal")).terms());
    }
}
