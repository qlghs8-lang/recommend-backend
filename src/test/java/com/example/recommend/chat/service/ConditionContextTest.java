package com.example.recommend.chat.service;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.domain.RecommendationProvenance;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
class ConditionContextTest {
    @Test void carriedFiltersCanKeepTwoToFiveOrderedCatalogCandidatesWithoutRecommendationEvidence() {
        var mapper=tools.jackson.databind.json.JsonMapper.builder().build();
        for(var ids:List.of(List.of(42L,7L),List.of(42L,7L,31L,4L,9L)))for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            var carry=RecommendationProvenance.carryConditions("동명 후보 질문",filters);
            var response=new com.example.recommend.chat.dto.ChatResponse("공개 후보",null,true,ids,carry);
            var stored=new com.example.recommend.chat.domain.ChatMessage(null,response.message(),ids,carry);
            var message=new AiMessage(AiMessage.Role.ASSISTANT,stored.getText(),stored.referencedIds(),List.of(),stored.provenance().conditions(),true);
            assertEquals(ids,message.contentIds());assertEquals(filters,message.recommendationConditions());assertTrue(message.carriedConditions());
            assertEquals(carry,stored.provenance());assertTrue(carry.works().isEmpty());assertNull(carry.positiveHistory());assertThrows(ChatException.class,()->carry.select(ids));
            assertEquals(carry,RecommendationProvenance.decode(carry.encode()));assertEquals(4,mapper.readTree(carry.encode()).path("version").asInt());
            assertFalse(mapper.writeValueAsString(response).contains("provenance"));
        }
        var works=java.util.stream.LongStream.rangeClosed(1,4).mapToObj(id->new RecommendationProvenance.Basis(id,null,List.of())).toList();
        assertThrows(ChatException.class,()->new RecommendationProvenance("추천",null,works,List.of(genre)));
        var basis=new RecommendationProvenance("추천",null,works.subList(0,3),List.of(genre));
        assertFalse(basis.permitsPublicReferences(List.of(1L,2L,3L,4L,5L)));assertFalse(RecommendationProvenance.conditionState("조건",List.of(genre)).permitsPublicReferences(List.of(1L,2L)));
    }

    @Test void externalCarryStillRejectsMixedIdsGroundingPrivateBasisUserRolesDuplicateAndExcessiveReferences() {
        var ref=new com.example.recommend.chat.domain.ExternalWorkReference(com.example.recommend.chat.tmdb.TmdbMetadata.Media.MOVIE,7,"외부 공개",java.time.LocalDate.of(2020,1,1));
        var state=RecommendationProvenance.carryConditions("현재 질문",List.of(genre));
        var basis=new RecommendationProvenance("추천",true,List.of(new RecommendationProvenance.Basis(7,3,List.of("comedy"))),List.of(genre));
        assertThrows(IllegalArgumentException.class,()->new AiMessage(AiMessage.Role.USER,"x",List.of(),List.of(ref),List.of(genre),true));
        assertThrows(IllegalArgumentException.class,()->new AiMessage(AiMessage.Role.ASSISTANT,"x",List.of(7L),List.of(ref),List.of(genre),true));
        assertThrows(IllegalArgumentException.class,()->new AiMessage(AiMessage.Role.ASSISTANT,"x",List.of(),List.of(ref),null,true));
        assertThrows(ChatException.class,()->new AiMessage(AiMessage.Role.ASSISTANT,"x",List.of(),List.of(ref,ref),List.of(genre),true));
        var second=new com.example.recommend.chat.domain.ExternalWorkReference(ref.media(),9,ref.title(),ref.releaseDate());
        var third=new com.example.recommend.chat.domain.ExternalWorkReference(ref.media(),11,ref.title(),ref.releaseDate());
        assertThrows(ChatException.class,()->new AiMessage(AiMessage.Role.ASSISTANT,"x",List.of(),List.of(ref,second,third),List.of(genre),true));
        assertThrows(IllegalArgumentException.class,()->new com.example.recommend.chat.dto.ChatResponse("x",null,true,List.of(),state,List.of(ref)));
        assertThrows(IllegalArgumentException.class,()->new com.example.recommend.chat.dto.ChatResponse("x",null,false,List.of(7L),basis,List.of(ref)));
        assertThrows(ChatException.class,()->new com.example.recommend.chat.domain.ChatMessage(null,"x",List.of(7L),basis,List.of(ref)));
    }

    @Test void carriedExternalStateKeepsOneOrTwoCheckedReferencesWithoutCatalogOrRecommendationAuthority() {
        var first=new com.example.recommend.chat.domain.ExternalWorkReference(com.example.recommend.chat.tmdb.TmdbMetadata.Media.MOVIE,7,"공개 외부",java.time.LocalDate.of(2020,1,1));
        var second=new com.example.recommend.chat.domain.ExternalWorkReference(com.example.recommend.chat.tmdb.TmdbMetadata.Media.MOVIE,9,"공개 외부",java.time.LocalDate.of(2021,1,1));
        var mapper=tools.jackson.databind.json.JsonMapper.builder().build();
        for(var refs:List.of(List.of(first),List.of(first,second)))for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            var state=RecommendationProvenance.carryConditions("PRIVATE_REQUEST",filters);
            var response=new com.example.recommend.chat.dto.ChatResponse("공개 외부 안내",null,false,List.of(),state,refs);
            var stored=new com.example.recommend.chat.domain.ChatMessage(null,response.message(),List.of(),state,refs);
            var context=new AiMessage(AiMessage.Role.ASSISTANT,stored.getText(),stored.referencedIds(),stored.externalWorks(),stored.provenance().conditions(),stored.provenance().carriedConditions());
            assertEquals(refs,context.externalReferences());assertEquals(filters,context.recommendationConditions());assertTrue(context.carriedConditions());assertTrue(context.contentIds().isEmpty());
            assertTrue(state.works().isEmpty());assertNull(state.positiveHistory());assertEquals(state,RecommendationProvenance.decode(state.encode()));
            assertThrows(ChatException.class,()->state.select(List.of(7L)));
            String json=mapper.writeValueAsString(response);for(String hidden:List.of("PRIVATE_REQUEST","provenance","externalReferences","tmdbId"))assertFalse(json.contains(hidden));
        }
    }

    @Test void carriedFiltersCanAccompanyOneIndependentCatalogReferenceWithoutBecomingRecommendationEvidence() {
        var mapper=tools.jackson.databind.json.JsonMapper.builder().build();
        for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            var carry=RecommendationProvenance.carryConditions("현재 상세 질문",filters);
            var response=new com.example.recommend.chat.dto.ChatResponse("현재 공개 상세",null,true,List.of(42L),carry);
            var stored=new com.example.recommend.chat.domain.ChatMessage(null,response.message(),response.contentIds(),response.provenance());
            assertEquals(List.of(42L),stored.referencedIds());assertEquals(carry,stored.provenance());
            var message=new AiMessage(AiMessage.Role.ASSISTANT,stored.getText(),stored.referencedIds(),List.of(),stored.provenance().conditions(),stored.provenance().carriedConditions());
            assertEquals(List.of(42L),message.contentIds());assertEquals(filters,message.recommendationConditions());assertTrue(message.carriedConditions());
            assertTrue(carry.ids().isEmpty());assertTrue(carry.works().isEmpty());assertNull(carry.positiveHistory());
            assertThrows(ChatException.class,()->carry.select(List.of(42L)));
            assertEquals(carry,RecommendationProvenance.decode(carry.encode()));assertEquals(4,mapper.readTree(carry.encode()).path("version").asInt());
            String json=mapper.writeValueAsString(response);assertFalse(json.contains("provenance"));assertFalse(json.contains("현재 상세 질문"));
        }
    }

    @Test void carriedStatePreservesDiscussionUserSourcesButKeepsTheLatestRealResetBoundary() {
        var year=new RecommendationConstraint(RecommendationConstraint.Kind.YEAR_MIN,"2020","2020년 이후",List.of());
        var context=List.of(new AiMessage(AiMessage.Role.USER,"코미디 추천"),state(List.of(genre)),
                new AiMessage(AiMessage.Role.USER,"조건 해제"),state(List.of()),
                new AiMessage(AiMessage.Role.USER,"2020년 이후가 좋아"),
                new AiMessage(AiMessage.Role.ASSISTANT,"감상 반영",List.of(),List.of(),List.of(),true),
                new AiMessage(AiMessage.Role.USER,"그 취향으로 추천"));
        assertEquals(List.of(year),RecommendationCriteria.from(List.of(year),context,"그 취향으로 추천",ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),context,"그 취향으로 추천",ChatPlan.RecommendationMode.CONTINUE));
        for(var mode:List.of(ChatPlan.RecommendationMode.NEW,ChatPlan.RecommendationMode.RESET))
            assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(year),context,"그 취향으로 추천",mode));
        // The original selection/reset can leave the window; only visible discussion USER text remains eligible.
        var truncated=context.subList(4,7);
        assertEquals(List.of(year),RecommendationCriteria.from(List.of(year),truncated,"그 취향으로 추천",ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),truncated,"그 취향으로 추천",ChatPlan.RecommendationMode.CONTINUE));
    }

    @Test void carriedConditionVersionIsStrictAndCannotGrantWorkOrPrivateTasteAuthority() {
        var mapper=tools.jackson.databind.json.JsonMapper.builder().build();
        for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            var carry=RecommendationProvenance.carryConditions("현재 감상",filters);
            assertEquals(4,mapper.readTree(carry.encode()).path("version").asInt());
            assertEquals(carry,RecommendationProvenance.decode(carry.encode()));assertTrue(carry.conditionOnly());assertTrue(carry.carriedConditions());
            assertFalse(RecommendationProvenance.conditionState("현재 조건",filters).carriedConditions());
            var stored=new com.example.recommend.chat.domain.ChatMessage(null,"감상",List.of(),carry);
            assertEquals(carry,stored.provenance());assertTrue(stored.referencedIds().isEmpty());
            assertThrows(ChatException.class,()->carry.select(List.of(1L)));
            var boundary=RecommendationProvenance.decode(carry.encode().replace("\"version\":4","\"version\":5"));
            assertTrue(boundary.publicConditionBoundary());assertFalse(boundary.carriedConditions());assertEquals(filters,boundary.conditions());
            for(String invalid:List.of(carry.encode().replace("\"version\":4","\"version\":6"),
                    carry.encode().replace("\"version\":4","\"version\":4,\"version\":4"),
                    carry.encode().replace("\"positiveHistory\":null","\"positiveHistory\":false"),
                    carry.encode().replace("\"works\":[]","\"works\":[{\"contentId\":1,\"score\":null,\"positiveGenres\":[]}]"),
                    carry.encode().replace("\"conditions\":", "\"extra\":1,\"conditions\":"),carry.encode()+" {}"))
                assertThrows(ChatException.class,()->RecommendationProvenance.decode(invalid));
        }
        assertThrows(ChatException.class,()->RecommendationProvenance.decode("{\"version\":4,\"request\":\"x\",\"positiveHistory\":null,\"works\":[],\"conditions\":null}"));
        assertThrows(ChatException.class,()->new RecommendationProvenance("x",null,List.of(new RecommendationProvenance.Basis(1,null,List.of())),List.of(),true));
        assertThrows(IllegalArgumentException.class,()->new AiMessage(AiMessage.Role.USER,"x",List.of(),List.of(),List.of(),true));
        assertThrows(IllegalArgumentException.class,()->new AiMessage(AiMessage.Role.ASSISTANT,"x",List.of(),List.of(),null,true));
        assertThrows(IllegalArgumentException.class,()->new AiMessage(AiMessage.Role.ASSISTANT,"x",List.of(1L,2L,3L,4L,5L,6L),List.of(),List.of(),true));
        assertFalse(mapper.writeValueAsString(new AiMessage(AiMessage.Role.ASSISTANT,"감상",List.of(),List.of(),List.of(genre),true)).contains("carriedConditions"));
    }

    RecommendationConstraint genre = new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
    @Test void independentDetailIdsDoNotRelaxLegacyEvidenceOrAllowInvalidExcessiveOrCorruptCarriedReferences() {
        var carry=RecommendationProvenance.carryConditions("상세",List.of(genre));
        var legacy=RecommendationProvenance.conditionState("조건",List.of(genre));
        for(var invalid:List.of(List.of(0L),List.of(-1L),List.of(1L,2L,3L,4L,5L,6L),List.of(1L,1L))) {
            assertFalse(carry.permitsPublicReferences(invalid));
            assertThrows(IllegalArgumentException.class,()->new com.example.recommend.chat.dto.ChatResponse("x",null,true,invalid,carry));
            assertThrows(ChatException.class,()->new com.example.recommend.chat.domain.ChatMessage(null,"x",invalid,carry));
            assertThrows(IllegalArgumentException.class,()->new AiMessage(AiMessage.Role.ASSISTANT,"x",invalid,List.of(),List.of(genre),true));
        }
        assertFalse(legacy.permitsPublicReferences(List.of(42L)));assertFalse(carry.permitsPublicReferences(null));
        assertThrows(IllegalArgumentException.class,()->new com.example.recommend.chat.dto.ChatResponse("x",null,true,List.of(42L),legacy));
        assertThrows(ChatException.class,()->new com.example.recommend.chat.domain.ChatMessage(null,"x",List.of(42L),legacy));
        for(String refs:List.of("0","garbage","42,42","42,43,44,45,46,47")) {
            var stored=new com.example.recommend.chat.domain.ChatMessage(null,"x",List.of(42L),carry);
            org.springframework.test.util.ReflectionTestUtils.setField(stored,"contentReferences",refs);
            assertThrows(ChatException.class,stored::provenance);
        }
        var wrongRole=new com.example.recommend.chat.domain.ChatMessage(null,"x",List.of(42L),carry);
        org.springframework.test.util.ReflectionTestUtils.setField(wrongRole,"role",com.example.recommend.chat.domain.ChatMessage.Role.USER);
        assertThrows(ChatException.class,wrongRole::provenance);
        var basis=new RecommendationProvenance("추천",null,List.of(new RecommendationProvenance.Basis(1,null,List.of())),List.of(genre));
        assertFalse(basis.permitsPublicReferences(List.of(42L)));assertTrue(basis.permitsPublicReferences(List.of(1L)));
    }

    AiMessage state(List<RecommendationConstraint> c) { return new AiMessage(AiMessage.Role.ASSISTANT,"검증된 공개 답변",List.of(1L),List.of(),c); }
    @Test void latestStateAdmitsCarriedConditionsWhoseOriginalUserTurnHasLeftTheWindow() {
        var context=List.of(state(List.of(genre)),new AiMessage(AiMessage.Role.USER,"같은 조건으로 더 추천"));
        assertEquals(List.of(genre),RecommendationCriteria.from(List.of(genre),context,context.get(1).text(),ChatPlan.RecommendationMode.CONTINUE).constraints());
        for(var mode:List.of(ChatPlan.RecommendationMode.NEW,ChatPlan.RecommendationMode.RESET))
            assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),context,context.get(1).text(),mode));
    }
    @Test void removedConditionsCannotBeResurrectedFromOlderUserOrAssistantText() {
        var context=List.of(new AiMessage(AiMessage.Role.USER,"코미디 추천"),state(List.of(genre)),
                new AiMessage(AiMessage.Role.USER,"장르 제한 해제"),state(List.of()),new AiMessage(AiMessage.Role.USER,"그대로 더"));
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),context,"그대로 더",ChatPlan.RecommendationMode.CONTINUE));
        assertNotNull(RecommendationCriteria.from(List.of(genre),context,"코미디로 다시",ChatPlan.RecommendationMode.NEW));
    }
    @Test void persistedStateDistinguishesLegacyFromExplicitEmptyAndNeverContainsPrivateTasteInMessages() {
        var basis=List.of(new RecommendationProvenance.Basis(1,null,List.of()));
        for(List<RecommendationConstraint> conditions:List.of(List.<RecommendationConstraint>of(),List.of(genre))) {
            var p=new RecommendationProvenance("원 요청",null,basis,conditions);
            assertEquals(p,RecommendationProvenance.decode(p.encode()));
            assertEquals(conditions,p.select(List.of(1L)).conditions());
        }
        assertNull(RecommendationProvenance.decode(new RecommendationProvenance("원 요청",null,basis).encode()).conditions());
        var json=tools.jackson.databind.json.JsonMapper.builder().build().writeValueAsString(state(List.of(genre)));
        assertFalse(json.contains("recommendationConditions"));
        assertThrows(ChatException.class,()->new RecommendationProvenance("요청",null,basis,Collections.nCopies(9,genre)));
    }
    @Test void conditionOnlyCheckpointsRoundTripWithoutWorkOrPrivateTasteAuthority() {
        var json=tools.jackson.databind.json.JsonMapper.builder().build();
        for(var conditions:List.of(List.<RecommendationConstraint>of(),List.of(genre))) {
            var checkpoint=RecommendationProvenance.conditionState("PRIVATE_REQUEST",conditions);
            assertEquals(3,json.readTree(checkpoint.encode()).path("version").asInt());
            assertEquals(checkpoint,RecommendationProvenance.decode(checkpoint.encode()));
            assertTrue(checkpoint.ids().isEmpty());assertNull(checkpoint.positiveHistory());
            assertThrows(ChatException.class,()->checkpoint.select(List.of(1L)));
            assertThrows(ChatException.class,()->checkpoint.select(List.of()));
            var message=new com.example.recommend.chat.domain.ChatMessage(null,"공개 복구 안내",List.of(),checkpoint);
            assertEquals(checkpoint,message.provenance());assertTrue(message.referencedIds().isEmpty());
            String publicJson=json.writeValueAsString(new com.example.recommend.chat.dto.ChatResponse("공개 복구 안내",
                    new com.example.recommend.chat.dto.ChatResponse.Usage(0,0,0),false,List.of(),checkpoint));
            assertFalse(publicJson.contains("PRIVATE_"));assertFalse(publicJson.contains("provenance"));
            assertThrows(ChatException.class,()->new com.example.recommend.chat.domain.ChatMessage(null,"답변",List.of(1L),checkpoint));
        }
    }
    @Test void conditionOnlyVersionCannotHideWorkIdsPrivateTasteOrWeakenLegacyDecoding() {
        for(String wire:List.of(
                "{\"version\":1,\"request\":\"x\",\"positiveHistory\":null,\"works\":[]}",
                "{\"version\":2,\"request\":\"x\",\"positiveHistory\":null,\"works\":[],\"conditions\":[]}",
                "{\"version\":3,\"request\":\"x\",\"positiveHistory\":false,\"works\":[],\"conditions\":[]}",
                "{\"version\":3,\"request\":\"x\",\"positiveHistory\":null,\"works\":[],\"conditions\":null}",
                "{\"version\":3,\"request\":\"x\",\"positiveHistory\":null,\"works\":[]}",
                "{\"version\":3,\"request\":\"x\",\"positiveHistory\":null,\"works\":[],\"conditions\":[],\"extra\":1}",
                "{\"version\":3,\"request\":\"x\",\"positiveHistory\":null,\"works\":[{\"contentId\":1,\"score\":null,\"positiveGenres\":[]}],\"conditions\":[]}"))
            assertThrows(ChatException.class,()->RecommendationProvenance.decode(wire));
        assertThrows(ChatException.class,()->RecommendationProvenance.conditionState("x",null));
        assertThrows(ChatException.class,()->RecommendationProvenance.conditionState("x",Collections.nCopies(9,genre)));
        assertThrows(ChatException.class,()->new RecommendationProvenance("x",false,List.of(),List.of()));
        assertThrows(ChatException.class,()->new RecommendationProvenance("x",null,List.of()));
    }
    @Test void externalReferenceCanCarryOnlyConditionStateWithoutCatalogOrPrivateEvidence() {
        var ref=new com.example.recommend.chat.domain.ExternalWorkReference(com.example.recommend.chat.tmdb.TmdbMetadata.Media.MOVIE,
                7,"공개 외부 작품",java.time.LocalDate.of(2020,1,1));
        var mapper=tools.jackson.databind.json.JsonMapper.builder().build();
        for(var conditions:List.of(List.<RecommendationConstraint>of(),List.of(genre))) {
            var state=RecommendationProvenance.conditionState("PRIVATE_REQUEST",conditions);assertTrue(state.conditionOnly());
            var response=new com.example.recommend.chat.dto.ChatResponse("공개 외부 안내",null,false,List.of(),state,List.of(ref));
            var stored=new com.example.recommend.chat.domain.ChatMessage(null,response.message(),response.contentIds(),response.provenance(),response.externalReferences());
            assertEquals(state,stored.provenance());assertEquals(List.of(ref),stored.externalWorks());assertTrue(stored.referencedIds().isEmpty());
            var context=new AiMessage(AiMessage.Role.ASSISTANT,stored.getText(),stored.referencedIds(),stored.externalWorks(),stored.provenance().conditions());
            assertEquals(conditions,context.recommendationConditions());assertEquals(List.of(ref),context.externalReferences());
            String json=mapper.writeValueAsString(response);
            for(String hidden:List.of("PRIVATE_REQUEST","provenance","recommendationConditions","externalReferences","tmdbId"))assertFalse(json.contains(hidden));
            assertThrows(IllegalArgumentException.class,()->new AiMessage(AiMessage.Role.USER,"x",List.of(),List.of(ref),conditions));
        }
    }
    @Test void externalStateDoesNotPermitMixedIdsCatalogGroundingOrCorruptPersistedRoles() {
        var ref=new com.example.recommend.chat.domain.ExternalWorkReference(com.example.recommend.chat.tmdb.TmdbMetadata.Media.MOVIE,
                7,"공개 외부 작품",java.time.LocalDate.of(2020,1,1));
        var checkpoint=RecommendationProvenance.conditionState("요청",List.of(genre));
        var basis=new RecommendationProvenance("요청",true,List.of(new RecommendationProvenance.Basis(7,1,List.of("comedy"))),List.of(genre));
        assertFalse(basis.conditionOnly());
        assertThrows(IllegalArgumentException.class,()->new com.example.recommend.chat.dto.ChatResponse("x",null,true,List.of(),checkpoint,List.of(ref)));
        assertThrows(IllegalArgumentException.class,()->new com.example.recommend.chat.dto.ChatResponse("x",null,false,List.of(7L),basis,List.of(ref)));
        assertThrows(ChatException.class,()->new com.example.recommend.chat.domain.ChatMessage(null,"x",List.of(7L),basis,List.of(ref)));
        assertThrows(IllegalArgumentException.class,()->new AiMessage(AiMessage.Role.ASSISTANT,"x",List.of(7L),List.of(ref),List.of(genre)));
        var corrupt=new com.example.recommend.chat.domain.ChatMessage(null,com.example.recommend.chat.domain.ChatMessage.Role.USER,"x");
        org.springframework.test.util.ReflectionTestUtils.setField(corrupt,"externalReferences",com.example.recommend.chat.domain.ExternalWorkReference.encode(List.of(ref)));
        org.springframework.test.util.ReflectionTestUtils.setField(corrupt,"recommendationProvenance",checkpoint.encode());
        assertThrows(ChatException.class,corrupt::externalWorks);assertThrows(ChatException.class,corrupt::provenance);
    }
}
