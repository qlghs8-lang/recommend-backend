package com.example.recommend.chat.domain;

import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.service.ChatException;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import tools.jackson.databind.json.JsonMapper;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class RecommendationProvenanceTest {
    @Test void publicConditionBoundaryRoundTripsWithoutRelaxingLegacyReferencesOrRevealingMetadata() {
        var state=RecommendationProvenance.publicConditionState("상세와 새 추천",List.of());
        assertTrue(state.conditionOnly());assertTrue(state.publicConditionBoundary());assertFalse(state.carriedConditions());
        assertEquals(state,RecommendationProvenance.decode(state.encode()));assertTrue(state.encode().contains("\"version\":5"));
        var ids=List.of(9L,7L,5L,3L,1L);var saved=new ChatMessage(null,"공개 복합",ids,state);
        assertEquals(ids,saved.referencedIds());assertEquals(state,saved.provenance());
        assertThrows(ChatException.class,()->state.select(List.of(9L)));
        assertFalse(RecommendationProvenance.conditionState("기존 v3",List.of()).permitsPublicReferences(ids));
        assertTrue(RecommendationProvenance.carryConditions("기존 v4",List.of()).permitsPublicReferences(ids));
        var mapper=JsonMapper.builder().build();String json=mapper.writeValueAsString(new ChatResponse("공개 복합",null,true,ids,state));
        assertEquals(3,mapper.readTree(json).size());assertFalse(json.contains("Condition"));assertFalse(json.contains(state.request()));
        assertThrows(ChatException.class,()->new ChatMessage(null,"불일치",List.of(7L),sample()));
    }

    @Test void publicConditionBoundaryRejectsMixedEvidenceMalformedStorageAndInvalidPublicSlots() {
        var state=RecommendationProvenance.publicConditionState("새 추천",List.of());
        for(var ids:List.of(List.of(1L,1L),List.of(0L),List.of(-1L),List.of(1L,2L,3L,4L,5L,6L)))
            assertFalse(state.permitsPublicReferences(ids));
        assertFalse(state.permitsPublicReferences(Arrays.asList(1L,null)));assertFalse(state.permitsPublicReferences(null));
        assertThrows(ChatException.class,()->new RecommendationProvenance("새",null,sample().works(),List.of(),false,true));
        assertThrows(ChatException.class,()->new RecommendationProvenance("새",null,List.of(),List.of(),true,true));
        assertThrows(ChatException.class,()->new RecommendationProvenance("새",null,List.of(),null,false,true));
        for(String bad:List.of(state.encode().replace("\"positiveHistory\":null","\"positiveHistory\":true"),
                state.encode().replace("\"works\":[]","\"works\":[{\"contentId\":1,\"score\":null,\"positiveGenres\":[]}]"),
                state.encode().replace("\"version\":5","\"version\":6"),state.encode()+" {}",
                state.encode().replace("\"version\":5","\"version\":5,\"version\":5"),state.encode().replace("\"conditions\":[]","\"conditions\":null")))
            assertThrows(ChatException.class,()->RecommendationProvenance.decode(bad));
        for(String corrupt:List.of("bad","1,1","1,","-1","1,2,3,4,5,6")) {
            var message=new ChatMessage(null,"공개 복합",List.of(1L),state);
            org.springframework.test.util.ReflectionTestUtils.setField(message,"contentReferences",corrupt);
            assertThrows(ChatException.class,message::provenance);
        }
        var userMessage=new ChatMessage(null,ChatMessage.Role.USER,"질문");
        org.springframework.test.util.ReflectionTestUtils.setField(userMessage,"recommendationProvenance",state.encode());
        assertThrows(ChatException.class,userMessage::provenance);
    }

    private RecommendationProvenance sample() {
        return new RecommendationProvenance("내 취향에 맞는 영화 추천", true,
                List.of(new RecommendationProvenance.Basis(7, 3, List.of("sf")),
                        new RecommendationProvenance.Basis(9, 0, List.of())));
    }
    @Test void roundTripAndOrdinalSelectionPreserveOriginalBasisWithoutAnchorData() {
        var saved = sample(); assertEquals(saved, RecommendationProvenance.decode(saved.encode()));
        var selected = saved.select(List.of(9L));
        assertEquals(saved.request(), selected.request()); assertEquals(0, selected.works().get(0).score());
        assertFalse(saved.toString().contains(saved.request()));
        assertThrows(ChatException.class, () -> saved.select(List.of(99L)));
    }
    @Test void publicRecommendationAndLegacyNullRemainDistinct() {
        var saved = new RecommendationProvenance("영화 추천", null, List.of(new RecommendationProvenance.Basis(7, null, List.of())));
        assertEquals(saved, RecommendationProvenance.decode(saved.encode()));
        assertNull(new ChatMessage(null, "legacy", List.of(7L)).provenance());
    }
    @Test void publicJsonDoesNotExposeInternalMetadata() {
        var saved = sample(); var mapper = JsonMapper.builder().build();
        String json = mapper.writeValueAsString(new ChatResponse("공개 답변", new ChatResponse.Usage(1, 1, 2), true, saved.ids(), saved));
        var tree = mapper.readTree(json);
        assertEquals(3, tree.size()); assertFalse(json.contains("positiveHistory")); assertFalse(json.contains("provenance"));
        assertFalse(json.contains(saved.request()));
    }
    @Test void rejectsMismatchedIdsAndMutableOrExcessiveMetadata() {
        var saved = sample();
        assertThrows(IllegalArgumentException.class, () -> new ChatResponse("답변", new ChatResponse.Usage(0, 0, 0), true, List.of(7L), saved));
        assertThrows(ChatException.class, () -> new ChatMessage(null, "답변", List.of(7L), saved));
        assertEquals(8000, new RecommendationProvenance("x".repeat(8000), true, saved.works()).request().length());
        assertThrows(ChatException.class, () -> new RecommendationProvenance("x".repeat(8001), true, saved.works()));
        assertThrows(ChatException.class, () -> new RecommendationProvenance("추천", null, saved.works()));
        assertThrows(ChatException.class, () -> new RecommendationProvenance("추천", true, List.of(saved.works().get(0), saved.works().get(0))));
        assertThrows(UnsupportedOperationException.class, () -> saved.works().clear());
    }
    @ParameterizedTest @ValueSource(strings = {"{}", "null", "[]",
            "{\"version\":2,\"request\":\"x\",\"positiveHistory\":true,\"works\":[]}",
            "{\"version\":1,\"version\":1,\"request\":\"x\",\"positiveHistory\":true,\"works\":[]}",
            "{\"version\":1,\"request\":\"x\",\"positiveHistory\":true,\"works\":[{\"contentId\":1,\"score\":3.5,\"positiveGenres\":[]}]}",
            "{\"version\":1,\"request\":\"x\",\"positiveHistory\":true,\"works\":[{\"contentId\":1,\"score\":3,\"positiveGenres\":[],\"extra\":1}]}"})
    void malformedMetadataFailsClosed(String json) { assertThrows(ChatException.class, () -> RecommendationProvenance.decode(json)); }
}
