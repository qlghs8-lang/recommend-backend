package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import tools.jackson.databind.json.JsonMapper;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class DialogueBoundaryTest {
    @Test void dialogueCarriesOnlyTheLatestVerifiedFiltersIncludingAnExplicitEmptyReset() {
        var client=mock(AiClient.class);var recommendations=mock(CatalogRecommendations.class);
        var interactions=mock(ChatInteractionReader.class);var details=mock(CatalogDetails.class);
        var router=new ChatRouter(client,recommendations,interactions,details,new AiProperties());
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        String question="난 빠른 전개가 좋아";
        for(var latest:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            var context=List.of(new AiMessage(AiMessage.Role.USER,"코미디 추천"),
                    new AiMessage(AiMessage.Role.ASSISTANT,"오래된 답변",List.of(42L),List.of(),List.of(genre)),
                    new AiMessage(AiMessage.Role.USER,"조건 변경"),
                    new AiMessage(AiMessage.Role.ASSISTANT,"최신 검증 상태",List.of(),List.of(),latest),
                    new AiMessage(AiMessage.Role.ASSISTANT,"본문의 코미디/ID 99는 상태가 아님"),
                    new AiMessage(AiMessage.Role.USER,question));
            doReturn(ClassifierPlan.parseProvider(wire("PREFERENCE","PACE",question),context)).when(client).classify(eq(context),any());
            var response=router.reply(7,context);
            assertEquals(new DialogueReflection(DialogueReflection.Act.PREFERENCE,DialogueReflection.Aspect.PACE,question).render(),response.message());
            assertNotNull(response.provenance());assertTrue(response.provenance().conditionOnly());
            assertEquals(question,response.provenance().request());assertEquals(latest,response.provenance().conditions());
            assertNull(response.provenance().positiveHistory());assertTrue(response.provenance().works().isEmpty());
            assertFalse(response.catalogGrounded());assertTrue(response.contentIds().isEmpty());assertTrue(response.externalReferences().isEmpty());
            String json=JSON.writeValueAsString(response);assertFalse(json.contains("provenance"));assertFalse(json.contains("코미디"));
            verify(client).classify(eq(context),any());
        }
        verifyNoMoreInteractions(client);verifyNoInteractions(recommendations,interactions,details);
    }

    static final JsonMapper JSON = JsonMapper.builder().build();
    static String wire(String act, String aspect, String source) {
        var composition = new LinkedHashMap<String, Object>();
        composition.put("requests", List.of(Map.of("route", "DISCUSS", "act", act, "aspect", aspect, "source", source)));
        composition.put("comparison", false); composition.put("splitAfter", null);
        return JSON.writeValueAsString(Map.of("composition", composition, "constraints", List.of()));
    }
    static List<AiMessage> context(String question) {
        return List.of(new AiMessage(AiMessage.Role.ASSISTANT, "공개 영화 추천", List.of(42L)),
                new AiMessage(AiMessage.Role.USER, question));
    }

    @Test void explicitPreferencesAskForOptionalAdditionalContextInsteadOfRepeatingTheAspectChoice() {
        var words=List.of("숨 돌릴 틈 없이 전개됐으면 해", "오늘은 편하게 웃고 싶어", "반전보다 차곡차곡 쌓이는 이야기가 좋아",
                "인물끼리 마음을 나누는 장면이 좋더라", "익숙한 SF가 끌려", "이번에는 색다른 걸 보고 싶어");
        for(var aspect:DialogueReflection.Aspect.values()) {
            String source=words.get(aspect.ordinal());
            var preference=new DialogueReflection(DialogueReflection.Act.PREFERENCE,aspect,source);
            var impression=new DialogueReflection(DialogueReflection.Act.IMPRESSION,aspect,source);
            preference.validate(source);impression.validate(source);
            String followup=preference.render().split("\n\n",2)[1];
            assertTrue(followup.contains("그 취향 외에"));assertTrue(followup.contains("없다면 바로 추천을 요청"));
            assertNotEquals(impression.render().split("\n\n",2)[1],followup);
            assertTrue(preference.render().startsWith("“"+source+"”라는 취향을 이번 대화에서 참고할게요."));
            assertTrue(impression.render().startsWith("“"+source+"”라는 감상으로 이해했어요."));
        }
    }

    @Test void preferenceWordingDoesNotGrantCatalogReactionOrGenerationCapabilities() {
        var client=mock(AiClient.class);var recommendations=mock(CatalogRecommendations.class);
        var interactions=mock(ChatInteractionReader.class);var details=mock(CatalogDetails.class);
        var router=new ChatRouter(client,recommendations,interactions,details,new AiProperties());
        for(String question:List.of("난 빠른 전개가 좋아", "질질 끄는 건 피하고 싶어", "숨 돌릴 틈 없이 몰아쳤으면 좋겠어", "I prefer a brisk pace")) {
            var context=context(question);
            doReturn(ClassifierPlan.parseProvider(wire("PREFERENCE","PACE",question),context)).when(client).classify(eq(context),any());
            var answer=router.reply(7,context);assertTrue(answer.message().contains(question));
            assertTrue(answer.message().contains("그 취향 외에"));assertFalse(answer.message().contains("중 어느 쪽"));
            assertFalse(answer.catalogGrounded());assertTrue(answer.contentIds().isEmpty());assertTrue(answer.externalReferences().isEmpty());assertNull(answer.provenance());
            verify(client).classify(eq(context),any());
        }
        verifyNoMoreInteractions(client);verifyNoInteractions(recommendations,interactions,details);
    }

    // Semantic fixtures verify dispatch and validation, not a live classifier's language accuracy.
    @ParameterizedTest @CsvSource(delimiter = '|', value = {
            "그건 별로야|IMPRESSION|GENERAL", "어제 본 영화는 지루했어|IMPRESSION|PACE",
            "느리긴 해도 인물 관계가 마음에 들었어|IMPRESSION|CHARACTERS",
            "난 SF를 좋아해|PREFERENCE|GENRE", "오늘은 가볍게 웃고 싶어|PREFERENCE|TONE",
            "반전보다는 이야기가 차근차근 쌓이는 게 좋아|PREFERENCE|STORY",
            "That movie didn't work for me|IMPRESSION|GENERAL"})
    void subjectiveTurnsReflectCurrentWordsWithoutReadingCatalogOrSavedReactions(String question, String act, String aspect) {
        var client = mock(AiClient.class); var recommendations = mock(CatalogRecommendations.class);
        var interactions = mock(ChatInteractionReader.class); var details = mock(CatalogDetails.class);
        var context = context(question);
        when(client.classify(eq(context), any())).thenAnswer(call -> {
            ((TurnBudget)call.getArgument(1)).consume(new ChatResponse.Usage(10, 20, 30));
            return ClassifierPlan.parseProvider(wire(act, aspect, question), context);
        });
        var result = new ChatRouter(client, recommendations, interactions, details, new AiProperties()).reply(7, context);
        assertTrue(result.message().contains(question));
        assertTrue(result.message().contains("?"));
        assertFalse(result.message().contains("제목·카탈로그 ID"));
        assertFalse(result.message().contains("42"));
        assertFalse(result.catalogGrounded()); assertTrue(result.contentIds().isEmpty()); assertNull(result.provenance());
        assertEquals(30, result.usage().totalTokens());
        verify(client).classify(eq(context), any()); verifyNoMoreInteractions(client);
        verifyNoInteractions(recommendations, interactions, details);
    }

    @Test void malformedOrInventedDialogueCannotBecomeAPublicAnswer() {
        String valid = wire("IMPRESSION", "PACE", "지루했어");
        var context = context("어제 본 영화는 지루했어");
        for (String invalid : List.of(valid.replace("IMPRESSION", "SAVE_DISLIKE"), valid.replace("PACE", "SQL"),
                valid.replace("지루했어", "모델이 지어낸 감상"), valid.replace("\"source\":", "\"contentId\":99,\"source\":"),
                valid.replace("\"source\":", "\"answer\":\"가짜 작품 사실\",\"source\":"),
                valid.replace("\"source\":\"지루했어\"", "\"source\":null"), valid + " {}"))
            assertThrows(ChatException.class, () -> ClassifierPlan.parseProvider(invalid, context));
        for (String source : List.of("", " 지루했어", "지루했어 ", "x".repeat(161), "지루\n했어"))
            assertThrows(ChatException.class, () -> new DialogueReflection(DialogueReflection.Act.IMPRESSION,
                    DialogueReflection.Aspect.PACE, source));
    }

    @Test void dialogueCannotCarryWorkLocatorsPrivateOperationsOrRecommendationConditions() {
        var discuss = new ChatIntent(ChatIntent.Route.DISCUSS, ChatIntent.Media.ANY);
        var reflection = new DialogueReflection(DialogueReflection.Act.IMPRESSION, DialogueReflection.Aspect.GENERAL, "별로야");
        assertThrows(ChatException.class, () -> ChatPlan.single(discuss));
        assertThrows(ChatException.class, () -> new ChatIntent(ChatIntent.Route.DISCUSS, ChatIntent.Media.ANY, null, 42L, null));
        assertThrows(ChatException.class, () -> new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.LIST_DISLIKE, ChatIntent.Media.ANY)),
                false, List.of(), null, null, reflection));
        assertThrows(ChatException.class, () -> new ChatPlan(List.of(discuss, new ChatIntent(ChatIntent.Route.LIST_DISLIKE, ChatIntent.Media.ANY)),
                false, List.of(), null, null, reflection));
        assertThrows(ChatException.class, () -> new ChatPlan(List.of(discuss), false,
                List.of(new RecommendationConstraint(RecommendationConstraint.Kind.MEDIA, "MOVIE", "영화", List.of())), null, null, reflection));
        assertThrows(ChatException.class, () -> new ChatPlan(List.of(discuss), false, List.of(), null, ChatPlan.RecommendationMode.NEW, reflection));
    }

    @Test void sourceIsLatestUserOnlyAndRouterRechecksEvenAnAlreadyTypedPlan() {
        var context = List.of(new AiMessage(AiMessage.Role.USER, "지루했어"),
                new AiMessage(AiMessage.Role.ASSISTANT, "느린 전개가 좋다"), new AiMessage(AiMessage.Role.USER, "그건 별로야"));
        for (String source : List.of("지루했어", "느린 전개가 좋다"))
            assertThrows(ChatException.class, () -> ClassifierPlan.parseProvider(wire("IMPRESSION", "PACE", source), context));
        var client = mock(AiClient.class); var recommendations = mock(CatalogRecommendations.class);
        var interactions = mock(ChatInteractionReader.class); var details = mock(CatalogDetails.class);
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DISCUSS, ChatIntent.Media.ANY)),
                false, List.of(), null, null, new DialogueReflection(DialogueReflection.Act.IMPRESSION, DialogueReflection.Aspect.PACE, "지루했어")));
        assertThrows(ChatException.class, () -> new ChatRouter(client, recommendations, interactions, details, new AiProperties()).reply(7, context));
        verifyNoInteractions(recommendations, interactions, details);
    }

    @Test void schemaAndRoundTripKeepDialogueSeparateFromCommandCapabilities() {
        var schema = JSON.readTree(JSON.writeValueAsString(ClassifierPlan.compositionSchema("감상을 말하고 추천해줘")));
        var single = schema.get("anyOf").get(0).get("properties").get("requests").get("items").get("anyOf");
        var discussion = single.get(6);
        assertEquals(List.of("route", "act", "aspect", "source"), discussion.get("required").valueStream().map(n -> n.asString()).toList());
        assertEquals(160, discussion.get("properties").get("source").get("maxLength").asInt());
        assertFalse(discussion.get("additionalProperties").asBoolean());
        assertFalse(schema.get("anyOf").get(2).toString().contains("DISCUSS"));
        var plan = ClassifierPlan.parseProvider(wire("PREFERENCE", "GENRE", "SF가 좋아"), context("SF가 좋아"));
        assertEquals(plan, ChatPlan.parse(JSON.writeValueAsString(plan)));
        assertEquals(DialogueReflection.Act.PREFERENCE, plan.dialogue().act());
    }
}
