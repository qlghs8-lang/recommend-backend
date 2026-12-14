package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.domain.RecommendationProvenance;
import com.example.recommend.chat.dto.ChatResponse;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import tools.jackson.databind.json.JsonMapper;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class RecoveryBoundaryTest {
    @Test void singleMissingDetailKeepsTheLatestFiltersForDirectAndOwnedReferencesWithoutGrantingWorkSlots() {
        var client=mock(AiClient.class);var rec=mock(CatalogRecommendations.class);var details=mock(CatalogDetails.class);var lists=mock(ChatInteractionReader.class);
        var router=new ChatRouter(client,rec,lists,details,new AiProperties());
        var old=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        doReturn(new ChatResponse("정확한 등록 제목이나 카탈로그 ID를 알려 주세요.",null,false)).when(details).reply(any(),anyString(),any());
        for(var latest:List.of(List.of(genre),List.<RecommendationConstraint>of()))for(boolean referenced:List.of(false,true)) {
            String question=referenced?"원래 첫 번째 상세":"ID 42 상세";
            var context=List.of(new AiMessage(AiMessage.Role.USER,"코미디 추천"),
                    new AiMessage(AiMessage.Role.ASSISTANT,"PRIVATE_과거 추천 ID999",List.of(42L),List.of(),List.of(old)),
                    new AiMessage(AiMessage.Role.USER,"조건 변경"),new AiMessage(AiMessage.Role.ASSISTANT,"최신 검증 상태",List.of(),List.of(),latest),new AiMessage(AiMessage.Role.USER,question));
            var plan=ChatPlan.single(referenced?new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,2,1,null)
                    :new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,42L,null));
            doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(new ChatResponse.Usage(10,3,13));return plan;}).when(client).classify(eq(context),any(TurnBudget.class));
            var result=router.reply(7,context);assertFalse(result.catalogGrounded());assertTrue(result.contentIds().isEmpty());assertTrue(result.externalReferences().isEmpty());
            assertNotNull(result.provenance());assertTrue(result.provenance().carriedConditions());assertTrue(result.provenance().conditionOnly());
            assertEquals(latest,result.provenance().conditions());assertEquals(question,result.provenance().request());assertNull(result.provenance().positiveHistory());
            assertEquals(13,result.usage().totalTokens());assertTrue(result.message().contains(referenced?"새 추천을 받거나 다른 작품을 골라":"정확한 등록 제목"));
            verify(client).classify(eq(context),any());verifyNoMoreInteractions(client);clearInvocations(client);
        }
        verify(details,times(4)).reply(argThat(i->Long.valueOf(42).equals(i.contentId())),anyString(),any());verifyNoMoreInteractions(details);verifyNoInteractions(rec,lists);
    }

    @Test void singleWorkTargetRecoveriesCarryTheLatestFiltersWithoutGrantingCatalogOrExternalSlots() {
        var client=mock(AiClient.class);var rec=mock(CatalogRecommendations.class);var details=mock(CatalogDetails.class);var lists=mock(ChatInteractionReader.class);
        var router=new ChatRouter(client,rec,lists,details,new AiProperties());
        var old=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        var external=new com.example.recommend.chat.domain.ExternalWorkReference(com.example.recommend.chat.tmdb.TmdbMetadata.Media.MOVIE,7,"합성 외부",java.time.LocalDate.of(2020,1,1));
        String question="그 작품 세 번째 상세";
        for(var latest:List.of(List.of(genre),List.<RecommendationConstraint>of()))for(int mode=0;mode<3;mode++) {
            var prior=mode==2?new AiMessage(AiMessage.Role.ASSISTANT,"PRIVATE_과거 본문 ID999",List.of(),List.of(external),List.of(old))
                    :new AiMessage(AiMessage.Role.ASSISTANT,"PRIVATE_과거 본문 ID999",List.of(42L,73L),List.of(),List.of(old));
            var context=List.of(new AiMessage(AiMessage.Role.USER,"SF 추천"),prior,new AiMessage(AiMessage.Role.USER,"최신 조건 변경"),
                    new AiMessage(AiMessage.Role.ASSISTANT,"검증한 최신 조건",List.of(),List.of(),latest),new AiMessage(AiMessage.Role.USER,question));
            var plan=mode==0?ClassifierPlan.parseProvider(wire("WORK_TARGET",question),context)
                    :ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,2,3,null));
            doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(new ChatResponse.Usage(10,3,13));return plan;}).when(client).classify(eq(context),any(TurnBudget.class));
            var result=router.reply(7,context);assertFalse(result.catalogGrounded());assertTrue(result.contentIds().isEmpty());assertTrue(result.externalReferences().isEmpty());
            assertNotNull(result.provenance());assertTrue(result.provenance().conditionOnly());assertTrue(result.provenance().carriedConditions());
            assertEquals(latest,result.provenance().conditions());assertEquals(question,result.provenance().request());assertNull(result.provenance().positiveHistory());
            assertFalse(result.message().contains("PRIVATE_"));assertEquals(13,result.usage().totalTokens());
            if(mode==0)assertTrue(result.message().contains("어떤 작품"));
            else assertTrue(result.message().contains(mode==1?"공개 작품이 2개":"TMDB 외부 작품이 1개"));
            verify(client).classify(eq(context),any());verifyNoMoreInteractions(client);clearInvocations(client);
        }
        verifyNoInteractions(rec,details,lists);
    }

    @Test void unresolvedCompoundCarriesFiltersWhileSingleRequestGoalClarificationDoesNot() {
        var client=mock(AiClient.class);var rec=mock(CatalogRecommendations.class);var details=mock(CatalogDetails.class);var lists=mock(ChatInteractionReader.class);
        var router=new ChatRouter(client,rec,lists,details,new AiProperties());
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        String first="내 찜 보여주고",second=" 세 번째 상세",question=first+second;
        var context=List.of(new AiMessage(AiMessage.Role.USER,"SF 추천"),
                new AiMessage(AiMessage.Role.ASSISTANT,"공개 작품",List.of(42L,73L),List.of(),List.of(genre)),new AiMessage(AiMessage.Role.USER,question));
        var compound=new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.LIST_BOOKMARK,ChatIntent.Media.ANY,null,null,null,null,null,first),
                new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,3,second)),false);
        for(var plan:List.of(compound,ClassifierPlan.parseProvider(wire("REQUEST_GOAL",question),context))) {
            doReturn(plan).when(client).classify(eq(context),any());var result=router.reply(7,context);
            var expected = plan == compound ? RecommendationProvenance.carryConditions(question, List.of(genre)) : null;
            assertEquals(expected, result.provenance());assertTrue(result.contentIds().isEmpty());assertTrue(result.externalReferences().isEmpty());
            assertFalse(result.catalogGrounded());
        }
        verify(client,times(2)).classify(eq(context),any());verifyNoMoreInteractions(client);verifyNoInteractions(rec,details,lists);
    }

    @Test void missingTrustedReferenceOffersAlternativesWhileDirectLocatorMissKeepsItsOriginalGuidance(){
        var client=mock(AiClient.class);var rec=mock(CatalogRecommendations.class);var details=mock(CatalogDetails.class);var lists=mock(ChatInteractionReader.class);
        var router=new ChatRouter(client,rec,lists,details,new AiProperties());
        String miss="정확한 등록 제목이나 카탈로그 ID를 알려 주세요.";
        doReturn(new ChatResponse(miss,null,false)).when(details).reply(any(),anyString(),any());
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,42L,null))).when(client).classify(anyList(),any());
        var direct=router.reply(7,List.of(new AiMessage(AiMessage.Role.USER,"ID 42 상세")));assertEquals(miss,direct.message());
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null))).when(client).classify(anyList(),any());
        var context=List.of(new AiMessage(AiMessage.Role.USER,"합성 안내"),new AiMessage(AiMessage.Role.ASSISTANT,"공개 후보",List.of(42L)),new AiMessage(AiMessage.Role.USER,"첫 번째 상세"));
        var referenced=router.reply(7,context);assertTrue(referenced.message().contains("새 추천을 받거나 다른 작품을 골라"));assertFalse(referenced.message().contains("제목이나 카탈로그 ID"));
        assertFalse(referenced.catalogGrounded());assertTrue(referenced.contentIds().isEmpty());assertTrue(referenced.externalReferences().isEmpty());assertNull(referenced.provenance());
        verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);verify(details,times(2)).reply(argThat(i->Long.valueOf(42).equals(i.contentId())),anyString(),any());verifyNoMoreInteractions(details);verifyNoInteractions(rec,lists);
    }

    @Test void unresolvedCatalogOrdinalUsesOnlyTheRequestedPublicSlotCountWithoutGrantingIds(){
        var client=mock(AiClient.class);var rec=mock(CatalogRecommendations.class);var details=mock(CatalogDetails.class);var lists=mock(ChatInteractionReader.class);
        var router=new ChatRouter(client,rec,lists,details,new AiProperties());
        var context=List.of(new AiMessage(AiMessage.Role.USER,"합성 공개 추천"),new AiMessage(AiMessage.Role.ASSISTANT,"본문에 가짜 ID999와 세 작품이라고 써도 무시",List.of(42L,73L)),new AiMessage(AiMessage.Role.USER,"그 작품 상세"));
        for(int position:List.of(0,3)){
            when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,position,null)));
            var result=router.reply(7,context);assertTrue(result.message().contains("공개 작품이 2개"));assertTrue(result.message().contains("1~2번째"));
            if(position==3)assertTrue(result.message().contains("3번째 작품은 없어요"));
            assertFalse(result.message().contains("제목"));assertFalse(result.message().contains("ID"));assertFalse(result.catalogGrounded());assertTrue(result.contentIds().isEmpty());assertTrue(result.externalReferences().isEmpty());assertNull(result.provenance());
        }
        verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);verifyNoInteractions(rec,details,lists);
    }
    @Test void missingTurnAndPrivateTextDoNotBorrowOlderPublicCountsOrParseWorkNames(){
        var client=mock(AiClient.class);var rec=mock(CatalogRecommendations.class);var details=mock(CatalogDetails.class);var lists=mock(ChatInteractionReader.class);
        var router=new ChatRouter(client,rec,lists,details,new AiProperties());
        var context=List.of(new AiMessage(AiMessage.Role.USER,"합성 추천"),new AiMessage(AiMessage.Role.ASSISTANT,"공개",List.of(42L,73L,91L)),
                new AiMessage(AiMessage.Role.USER,"내 찜"),new AiMessage(AiMessage.Role.ASSISTANT,"비공개 목록 1. ID999 2. ID888"),new AiMessage(AiMessage.Role.USER,"세 번째 상세"));
        for(int turn:List.of(1,3)){
            when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,turn,3,null)));
            var result=router.reply(7,context);assertTrue(result.message().contains("어떤 작품"));assertFalse(result.message().contains("1~"));assertFalse(result.message().contains("999"));assertTrue(result.contentIds().isEmpty());
        }
        verifyNoInteractions(rec,details,lists);
    }
    @Test void unresolvedOrdinalInCompoundPreventsEvenAnEarlierPrivateListFromExecuting(){
        var client=mock(AiClient.class);var rec=mock(CatalogRecommendations.class);var details=mock(CatalogDetails.class);var lists=mock(ChatInteractionReader.class);
        var router=new ChatRouter(client,rec,lists,details,new AiProperties());String first="내 찜 보여주고",second=" 세 번째 상세";
        when(client.classify(anyList(),any())).thenReturn(new ChatPlan(List.of(
                new ChatIntent(ChatIntent.Route.LIST_BOOKMARK,ChatIntent.Media.ANY,null,null,null,null,null,first),
                new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,3,second)),false));
        var context=List.of(new AiMessage(AiMessage.Role.USER,"합성 추천"),new AiMessage(AiMessage.Role.ASSISTANT,"공개",List.of(42L,73L)),new AiMessage(AiMessage.Role.USER,first+second));
        var result=router.reply(7,context);assertTrue(result.message().contains("1~2번째"));assertTrue(result.contentIds().isEmpty());verifyNoInteractions(rec,details,lists);
    }
    static final JsonMapper JSON = JsonMapper.builder().build();
    static String wire(String reason, String source) {
        var composition = new LinkedHashMap<String, Object>();
        composition.put("requests", List.of(Map.of("route", "CLARIFY", "reason", reason, "source", source)));
        composition.put("comparison", false); composition.put("splitAfter", null);
        return JSON.writeValueAsString(Map.of("composition", composition, "constraints", List.of()));
    }

    // Fixed semantic outputs exercise execution; this is not a live-model language score.
    @ParameterizedTest @CsvSource(delimiter = '|', value = {
            "요즘 유행하는 거 추천해줘|LATEST_DISCOVERY|최신 유행 조건",
            "지금 인기 있는 시리즈 알려줘|LATEST_DISCOVERY|최신 유행 조건",
            "what is trending to watch?|LATEST_DISCOVERY|최신 유행 조건",
            "그 영화는 제외하고 싶어|WORK_TARGET|어떤 작품",
            "찜 목록과 좋아요 목록과 싫어요 목록 보여줘|REQUEST_LIMIT|최대 두 가지",
            "그거 해줘|REQUEST_GOAL|어떤 도움이"})
    void asksOnlyForTheMissingDecisionAndDoesNoLookupOrAlternativeExecution(String question, String reason, String expected) {
        for (boolean web : List.of(false, true)) {
            var client = mock(AiClient.class); var recs = mock(CatalogRecommendations.class);
            var details = mock(CatalogDetails.class); var lists = mock(ChatInteractionReader.class);
            var p = new AiProperties(); p.setWebSearchEnabled(web);
            var context = List.of(new AiMessage(AiMessage.Role.USER, question));
            when(client.classify(eq(context), any())).thenAnswer(call -> {
                ((TurnBudget)call.getArgument(1)).consume(new ChatResponse.Usage(10, 3, 13));
                return ClassifierPlan.parseProvider(wire(reason, question), context);
            });
            var result = new ChatRouter(client, recs, lists, details, p).reply(7, context);
            assertTrue(result.message().contains(expected));
            if (!reason.equals("WORK_TARGET")) { assertFalse(result.message().contains("제목")); assertFalse(result.message().contains("ID")); }
            assertFalse(result.catalogGrounded()); assertTrue(result.contentIds().isEmpty()); assertNull(result.provenance());
            assertEquals(13, result.usage().totalTokens());
            verify(client).classify(eq(context), any()); verifyNoMoreInteractions(client);
            verifyNoInteractions(recs, details, lists);
        }
    }

    @Test void specificRecoveryStillRejectsInventedHistoricalAndMalformedEvidence() {
        var context = List.of(new AiMessage(AiMessage.Role.USER, "요즘 유행"),
                new AiMessage(AiMessage.Role.ASSISTANT, "인기 순위"), new AiMessage(AiMessage.Role.USER, "다시 해줘"));
        for (String source : List.of("요즘 유행", "인기 순위", "새로 만든 근거"))
            assertThrows(ChatException.class, () -> ClassifierPlan.parseProvider(wire("LATEST_DISCOVERY", source), context));
        String valid = wire("LATEST_DISCOVERY", "요즘 유행");
        var latest = List.of(new AiMessage(AiMessage.Role.USER, "요즘 유행하는 거 추천"));
        for (String invalid : List.of(valid.replace("LATEST_DISCOVERY", "UNBOUNDED_SEARCH"),
                valid.replace("\"source\":", "\"contentId\":42,\"source\":"),
                valid.replace("\"source\":", "\"answer\":\"가짜 최신 순위\",\"source\":"),
                valid.replace("\"source\":\"요즘 유행\"", "\"source\":null"), valid + "{}"))
            assertThrows(ChatException.class, () -> ClassifierPlan.parseProvider(invalid, latest));
    }

    @Test void unsupportedFeatureOffersSupportedChoicesWithoutDemandingAWorkInEitherWebMode() {
        for (boolean web : List.of(false, true)) {
            var client = mock(AiClient.class); var recs = mock(CatalogRecommendations.class);
            var details = mock(CatalogDetails.class); var lists = mock(ChatInteractionReader.class);
            var p = new AiProperties(); p.setWebSearchEnabled(web);
            when(client.classify(anyList(), any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.UNSUPPORTED, ChatIntent.Media.ANY)));
            var result = new ChatRouter(client, recs, lists, details, p).reply(7,
                    List.of(new AiMessage(AiMessage.Role.USER, "내 찜을 전부 삭제해줘")));
            assertTrue(result.message().contains("지원하지 않아요")); assertTrue(result.message().contains("대신"));
            assertFalse(result.message().contains("제목")); assertFalse(result.message().contains("ID"));
            verifyNoInteractions(recs, details, lists); verify(client).classify(anyList(), any()); verifyNoMoreInteractions(client);
        }
    }

    RecommendationConstraint c(RecommendationConstraint.Kind kind, String value, String source) {
        return new RecommendationConstraint(kind, value, source, List.of());
    }
    RecommendationCriteria criteria(RecommendationConstraint... conditions) {
        return new RecommendationCriteria(List.of(conditions), Set.of(), Set.of(), false);
    }

    @Test void conflictingFieldsAskOnlyAboutTheActualConflict() {
        assertTrue(criteria(c(RecommendationConstraint.Kind.YEAR_MIN, "2020", "2020년 이후"),
                c(RecommendationConstraint.Kind.YEAR_MAX, "2010", "2010년 이전")).clarification().contains("공개 연도 범위"));
        assertTrue(criteria(c(RecommendationConstraint.Kind.MINUTES_MIN, "120", "2시간 이상"),
                c(RecommendationConstraint.Kind.MINUTES_MAX, "90", "90분 이하")).clarification().contains("영화 길이 범위"));
        assertTrue(criteria(c(RecommendationConstraint.Kind.EPISODE_MINUTES_MIN, "60", "회당 1시간 이상"),
                c(RecommendationConstraint.Kind.EPISODE_MINUTES_MAX, "20", "회당 20분 이하")).clarification().contains("회당 길이 범위"));
        var genres = criteria(c(RecommendationConstraint.Kind.GENRE_ALL, "horror", "공포 포함"),
                c(RecommendationConstraint.Kind.GENRE_EXCLUDE, "horror", "공포 제외")).clarification();
        assertTrue(genres.contains("포함할까요, 제외할까요")); assertFalse(genres.contains("제목")); assertFalse(genres.contains("시간"));
    }

    @Test void recoveryQuestionUsesOnlyAppliedFilterFamiliesAndDeduplicatesBoundsWithoutRelaxation() {
        var criteria=criteria(c(RecommendationConstraint.Kind.MINUTES_MIN,"60","60분 이상"),c(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하"),
                c(RecommendationConstraint.Kind.YEAR_MIN,"2010","2010년 이후"),c(RecommendationConstraint.Kind.YEAR_MAX,"2020","2020년 이전"),
                c(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF 포함"),c(RecommendationConstraint.Kind.GENRE_EXCLUDE,"horror","공포 제외"));
        var before=criteria.constraints();String question=criteria.recoveryQuestion();
        assertEquals("영화 길이 · 공개 연도 · 장르 범위 중 바꾸고 싶은 범위가 있나요?",question);
        assertEquals(before,criteria.constraints());assertTrue(criteria.noMatch().contains(question));
        assertFalse(criteria.matches(new CatalogCandidate(1,"긴 작품","MOVIE","Science Fiction","2015-01-01","",100,null)));
        var other=criteria(c(RecommendationConstraint.Kind.MEDIA,"TV","시리즈"),c(RecommendationConstraint.Kind.EPISODE_MINUTES_MAX,"30","회당 30분 이하"),
                c(RecommendationConstraint.Kind.ORDER,"SHORTER_EPISODE","짧은 순"),new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC,"요리","요리",List.of("요리")),
                new RecommendationConstraint(RecommendationConstraint.Kind.SETTING,"서울","서울 배경",List.of("서울")),c(RecommendationConstraint.Kind.REFERENCE,"EXCLUDE_RECENT","이전 추천 제외"),
                c(RecommendationConstraint.Kind.TITLE_EXCLUDE,"XYZ","XYZ 제외"));
        assertEquals("영화·시리즈 유형 · 회당 길이 · 주제 · 배경 · 이전 추천 범위 · 제외 작품 중 바꾸고 싶은 범위가 있나요?",other.recoveryQuestion());
    }

    @Test void preferenceOnlyRecoveryDoesNotInventHardFiltersOrTreatPreferencesAsTheKnownFailureCause() {
        var mood=new RecommendationConstraint(RecommendationConstraint.Kind.MOOD,"uplifting","기분 전환",List.of("유쾌"));
        var situation=new RecommendationConstraint(RecommendationConstraint.Kind.SITUATION,"family","가족과 함께",List.of());
        for(var preferences:List.of(criteria(mood,situation),criteria(c(RecommendationConstraint.Kind.ORDER,"NEWER","최신작 우선")))) {
            String question=preferences.recoveryQuestion();assertTrue(question.contains("선호에서 우선할 점"));
            for(String invented:List.of("영화 길이","회당 길이","공개 연도","장르 범위","때문"))assertFalse(question.contains(invented));
            assertFalse(preferences.noMatch().contains("유지한 필수 조건:"));
        }
        assertEquals("우선하는 선호를 더 알려 주시거나, 바꾸고 싶은 조건을 선택해 주세요.",RecommendationCriteria.NONE.recoveryQuestion());
    }

    @Test void noMatchSeparatesHardConditionsFromInterpretivePreferencesWithoutChangingEither() {
        var hard = c(RecommendationConstraint.Kind.MINUTES_MAX, "90", "90분 이하");
        var mood = new RecommendationConstraint(RecommendationConstraint.Kind.MOOD, "uplifting", "기분 전환", List.of("유쾌"));
        var criteria = criteria(hard, mood);
        var before = criteria.constraints();
        String text = criteria.noMatch();
        assertTrue(text.contains("유지한 필수 조건: 90분 이하")); assertTrue(text.contains("선호로 참고한 조건: 기분 전환"));
        assertTrue(text.contains("말씀하시기 전에는")); assertEquals(before, criteria.constraints());
        assertFalse(criteria.matches(new CatalogCandidate(1, "긴 작품", "MOVIE", "comedy", "", "유쾌", 120, null)));
        var unverifiable = criteria(c(RecommendationConstraint.Kind.UNVERIFIABLE, "safe", "잔인한 장면이 전혀 없는"));
        assertTrue(unverifiable.clarification().contains("해당 정보가 없다는 것을 조건 충족으로 간주하지 않아요"));
    }
}
