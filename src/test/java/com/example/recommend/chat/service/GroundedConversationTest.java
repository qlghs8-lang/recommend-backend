package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.domain.*;
import com.example.recommend.repository.*;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.*;
import org.springframework.transaction.annotation.*;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

@DataJpaTest(showSql = false, properties = {"spring.jpa.hibernate.ddl-auto=create-drop",
        "spring.jpa.database-platform=org.hibernate.dialect.H2Dialect", "app.ai.enabled=true",
        "app.ai.global-requests-per-minute=600"}) // Shared-context service scenarios; quota boundaries live in ChatServiceTest.
@Import({ChatHistoryStore.class, ConversationService.class, ChatRouter.class, CatalogDetails.class, CatalogRecommendations.class, CatalogRetriever.class, CatalogToolService.class, ChatInteractionReader.class,
        ChatRequestLimiter.class, GroundedConversationTest.Dependencies.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class GroundedConversationTest {

    private CatalogSelection selection(List<Long> ids, ChatResponse.Usage usage) {
        var reasons = new HashMap<Long, CatalogRationale>();
        for (Long id : ids) if (id != null) reasons.put(id, new CatalogRationale(List.of(), "근거가 부족해요."));
        return new CatalogSelection(ids, usage, reasons);
    }

    @TestConfiguration static class Dependencies {
        @Bean AiClient client() { return mock(AiClient.class); }
        @Bean AiProperties properties() {
            var p = new AiProperties(); p.setEnabled(true); return p;
        }
    }
    @Autowired ConversationService service;
    @Autowired ChatHistoryStore history;
    @Autowired ContentRepository contents;
    @Autowired UserRepository users;
    @Autowired AiClient client;
    @Autowired UserContentInteractionRepository interactions;
    long user, room, content;
    long otherUser;
    List<Long> interactionIds = new ArrayList<>();
    List<Long> extraContents = new ArrayList<>();
    ChatResponse.Usage usage = new ChatResponse.Usage(10, 3, 13);

    @BeforeEach void setup() {
        reset(client);
        when(client.classify(anyList(), any(TurnBudget.class))).thenAnswer(call -> {
            ((TurnBudget) call.getArgument(1)).consume(new ChatResponse.Usage(10, 3, 13));
            return ChatPlan.single(new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY));
        });
        String key = UUID.randomUUID().toString();
        user = users.saveAndFlush(User.builder().email(key + "@example.com").nickname(key).password("hash").build()).getId();
        room = history.create(user).id();
        content = contents.saveAndFlush(Content.builder().title("우주 탐험").type("MOVIE").genres("Science Fiction")
                .overview("우주를 탐험하는 이야기").build()).getId();
    }

    @AfterEach void cleanup() {
        interactions.deleteAllById(interactionIds);
        if (otherUser > 0) users.deleteById(otherUser);
        history.delete(user, room);
        users.deleteById(user);
        contents.deleteById(content);
        contents.deleteAllById(extraContents);
    }

    private void dialoguePlan(String act, String aspect) {
        doAnswer(call -> {
            List<AiMessage> context = call.getArgument(0);
            ((TurnBudget) call.getArgument(1)).consume(usage);
            String question = context.get(context.size() - 1).text();
            return ClassifierPlan.parseProvider(DialogueBoundaryTest.wire(act, aspect, question), context);
        }).when(client).classify(anyList(), any(TurnBudget.class));
    }

    private void explanationPlan() {
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);
            return ChatPlan.single(new ChatIntent(ChatIntent.Route.EXPLAIN,ChatIntent.Media.ANY));
        }).when(client).classify(anyList(),any(TurnBudget.class));
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);return new ChatResponse("일반 형식 설명",usage,false);
        }).when(client).explainWithContext(anyList(),any());
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);return new ChatResponse("일반 형식 설명",usage,false);
        }).when(client).explain(anyString(),any());
    }

    private void recoveryPlan(Clarification.Reason reason, String source) {
        doAnswer(call -> {
            ((TurnBudget)call.getArgument(1)).consume(usage);
            return ClassifierPlan.parseProvider(RecoveryBoundaryTest.wire(reason.name(), source), call.getArgument(0));
        }).when(client).classify(anyList(), any(TurnBudget.class));
    }

    private void presented(ChatIntent intent, ResponsePresentation style) {
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);
            return new ChatPlan(List.of(intent),false,List.of(),null,intent.route()==ChatIntent.Route.RECOMMEND?ChatPlan.RecommendationMode.NEW:null,null,style);
        }).when(client).classify(anyList(),any());
    }
    @Test void diagnosticsFollowActualRetrievalToolGroundingRenderingAndAtomicSaveWithoutPrivateText() {
        doAnswer(call -> new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY)), false,
                List.of(), null, ChatPlan.RecommendationMode.NEW)).when(client).classify(anyList(),any());
        doAnswer(call -> {
            CatalogTools session=call.getArgument(1);
            session.execute("get_content", "{\"contentId\":"+content+"}");
            return selection(List.of(content),usage);
        }).when(client).recommendWithTools(anyList(),any(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var turn=service.reply(user,room,"PRIVATE_QUESTION 아무거나 추천해줘");
            assertEquals(List.of(content),turnIds(turn));
            var report=logs.summaries().get(0); assertEquals(1,logs.summaries().size());
            assertEquals("COMPLETED",report.outcome()); assertEquals(List.of(ChatIntent.Route.RECOMMEND),report.routes());
            assertEquals(1,report.retrievals()); assertEquals(0,report.queryTerms()); assertTrue(report.candidates()>0);
            assertEquals(1,report.selected()); assertEquals(ChatDiagnostics.Tool.GET_CONTENT,report.tools().get(0).tool());
            var phases=report.stages().stream().map(ChatDiagnostics.Event::stage).toList();
            assertTrue(phases.containsAll(List.of(ChatDiagnostics.Stage.CLASSIFY,ChatDiagnostics.Stage.PLAN_VALIDATION,
                    ChatDiagnostics.Stage.RETRIEVAL,ChatDiagnostics.Stage.TOOL,ChatDiagnostics.Stage.SELECTION,
                    ChatDiagnostics.Stage.GROUNDING,ChatDiagnostics.Stage.RENDER,ChatDiagnostics.Stage.PERSIST)));
            assertTrue(report.stages().stream().allMatch(e->e.elapsedMicros()>=0));
            assertEquals("NOT_OBSERVED",report.tokenUsage()); // Mock AI is not actual SDK/provider usage.
            assertFalse(logs.lines.toString().contains("PRIVATE_")); assertFalse(logs.lines.toString().contains("우주 탐험"));
        }
    }

    @Test void diagnosticsSeparateEmptyRetrievalFromInvalidSelectionWithoutSavingFailure() {
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            service.reply(user,room,"PRIVATE_UNMATCHABLE_ZXQ");
            var empty=logs.summaries().get(0); assertEquals(List.of(ChatDiagnostics.Reason.NO_CANDIDATES),empty.reasons());
            assertEquals(0,empty.candidates()); assertEquals(1,empty.retrievals()); assertTrue(empty.queryTerms()>0);
            verify(client,never()).recommendWithTools(anyList(),any(),any());
            var before=history.history(user,room,null).messages();
            doAnswer(call -> new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY)),false,
                    List.of(),null,ChatPlan.RecommendationMode.NEW)).when(client).classify(anyList(),any());
            doReturn(selection(List.of(Long.MAX_VALUE),usage)).when(client).recommendWithTools(anyList(),any(),any());
            assertThrows(ChatException.class,()->service.reply(user,room,"아무거나 추천해줘"));
            var failed=logs.summaries().get(1); assertEquals(ChatDiagnostics.Stage.GROUNDING,failed.failedStage());
            assertEquals(ChatDiagnostics.Failure.AI_INVALID_RESPONSE,failed.failure());
            assertEquals(before,history.history(user,room,null).messages()); assertFalse(logs.lines.toString().contains("PRIVATE_"));
        }
    }

    @Test void emptyRetrievalOffersAppliedFilterChoicesAndWaitsForExplicitChangeWithoutRevivingTheOldLimit() {
        var work=contents.findById(content).orElseThrow();work.setRuntimeMinutes(100);work.setReleaseDate(java.time.LocalDate.of(2020,1,1));contents.saveAndFlush(work);
        var limit=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        var year=new RecommendationConstraint(RecommendationConstraint.Kind.YEAR_MIN,"2010","2010년 이후",List.of());
        openChoicePlan("NEW","ANY",null,List.of(limit,year));
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var empty=service.reply(user,room,"2010년 이후 90분 이하 추천");String text=empty.messages().get(1).text();
            assertTrue(text.contains("영화 길이 · 공개 연도 중 바꾸고 싶은 범위"));assertTrue(text.contains("유지한 필수 조건: 90분 이하 · 2010년 이후"));
            assertFalse(text.contains("후보는 찾았지만"));assertTrue(turnIds(empty).isEmpty());assertFalse(empty.catalogGrounded());
            verify(client,never()).recommendWithTools(anyList(),any(),any());
            var state=history.prepare(user,room,"더");assertEquals(List.of(limit,year),state.context().get(1).recommendationConditions());assertTrue(state.provenance().get(1).conditionOnly());
            var wider=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"110","110분 이하",List.of());
            openChoicePlan("CONTINUE","ANY",null,List.of(wider,year));selectVisibleCandidates();
            assertEquals(List.of(content),turnIds(service.reply(user,room,"영화 길이는 110분 이하로 바꿔서 추천")));
            assertEquals(2,logs.summaries().size());assertEquals(List.of(ChatDiagnostics.Reason.NO_CANDIDATES),logs.summaries().get(0).reasons());
            assertTrue(logs.summaries().stream().allMatch(r->r.retrievals()==1));
            var next=history.prepare(user,room,"그대로");assertEquals(List.of(wider,year),next.context().get(3).recommendationConditions());
        }
        var before=history.history(user,room,null).messages();openChoicePlan("CONTINUE","ANY",null,List.of(limit,year));
        assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더 추천"));assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(3)).classify(anyList(),any());verify(client,times(1)).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void emptySelectionKeepsItsDistinctReasonAndSameFilterChoicesWithoutRetryOrInventedReferences() {
        var work=contents.findById(content).orElseThrow();work.setRuntimeMinutes(85);work.setReleaseDate(java.time.LocalDate.of(2020,1,1));contents.saveAndFlush(work);
        var limit=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        var year=new RecommendationConstraint(RecommendationConstraint.Kind.YEAR_MIN,"2010","2010년 이후",List.of());
        openChoicePlan("NEW","ANY",null,List.of(limit,year));doReturn(selection(List.of(),usage)).when(client).recommendWithTools(anyList(),any(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var empty=service.reply(user,room,"2010년 이후 90분 이하 추천");String text=empty.messages().get(1).text();
            assertTrue(text.contains("후보는 찾았지만"));assertTrue(text.contains("영화 길이 · 공개 연도 중 바꾸고 싶은 범위"));assertTrue(text.contains("필수 조건은 자동으로 완화하지 않아요"));
            assertTrue(turnIds(empty).isEmpty());assertFalse(empty.catalogGrounded());
            var state=history.prepare(user,room,"다시");assertEquals(List.of(limit,year),state.context().get(1).recommendationConditions());
            assertTrue(state.context().get(1).contentIds().isEmpty());assertTrue(state.context().get(1).externalReferences().isEmpty());assertTrue(state.provenance().get(1).conditionOnly());
            assertEquals(List.of(ChatDiagnostics.Reason.NO_SELECTION),logs.summaries().get(0).reasons());assertEquals(1,logs.summaries().get(0).retrievals());
            assertEquals(0,logs.summaries().get(0).selected());assertTrue(logs.summaries().get(0).candidates()>0);
        }
        verify(client,times(1)).recommendWithTools(anyList(),any(),any());clearInvocations(client);
        var before=history.history(user,room,null).messages();assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"같은 조건으로")).status());
        verifyNoInteractions(client);assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of(limit,year));selectVisibleCandidates();
        assertEquals(List.of(content),turnIds(service.reply(user,room,"조건은 그대로 다시 추천")));
        verify(client,times(1)).classify(anyList(),any());verify(client,times(1)).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    private long duplicateChoiceWork(int position){
        long id=contents.saveAndFlush(Content.builder().title("합성 동명").type(position%2==0?"TV":"MOVIE").genres("Drama")
                .releaseDate(java.time.LocalDate.of(2000+position,1,1)).overview("UNSHOWN_CHOICE_PLOT_"+position).build()).getId();
        extraContents.add(id);return id;
    }
    @Test void duplicateTitleChoiceMovesDirectlyFromNumberedCandidatesToAnOwnedOrdinalWithoutRetypingTitleOrId(){
        long first=duplicateChoiceWork(1),second=duplicateChoiceWork(2);
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"합성 동명",null,null))).when(client).classify(anyList(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var choice=service.reply(user,room,"\"합성 동명\" 상세");String text=choice.messages().get(1).text();
            assertEquals(List.of(first,second),turnIds(choice));assertTrue(text.contains("1~2번째"));assertTrue(text.contains("\n[1] 합성 동명"));assertTrue(text.contains("\n[2] 합성 동명"));
            assertFalse(text.contains("UNSHOWN_CHOICE_PLOT"));assertFalse(text.contains("ID를 명시해서 다시"));
            var snapshot=history.prepare(user,room,"다음");assertEquals(List.of(first,second),snapshot.context().get(1).contentIds());assertTrue(snapshot.provenance().isEmpty());
            assertTrue(snapshot.context().get(1).externalReferences().isEmpty());assertNull(snapshot.context().get(1).recommendationConditions());
            var detail=service.reply(user,room,"두 번째 작품으로 알려줘");assertEquals(List.of(second),turnIds(detail));assertTrue(detail.messages().get(1).text().contains("UNSHOWN_CHOICE_PLOT_2"));
            assertFalse(detail.messages().get(1).text().contains("UNSHOWN_CHOICE_PLOT_1"));assertEquals(4,history.history(user,room,null).messages().size());
            assertEquals(List.of(ChatDiagnostics.Reason.AMBIGUOUS_WORK),logs.summaries().get(0).reasons());
            assertEquals(2,logs.summaries().size());assertTrue(logs.summaries().stream().allMatch(r->r.retrievals()==1));
        }
        verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }
    @Test void compareOnlyDisplayedChoicesInRequestedOrderWithoutReclassification(){
        var ids=new ArrayList<Long>();
        for(int i=1;i<=6;i++) ids.add(duplicateChoiceWork(i));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"합성 동명",null,null))).when(client).classify(anyList(),any());
        var displayed=ids.subList(0,5);
        assertEquals(displayed,turnIds(service.reply(user,room,"\"합성 동명\" 상세")));
        clearInvocations(client);
        assertEquals(displayed,turnIds(service.reply(user,room,"1번과 6번 비교")));
        assertEquals(displayed,turnIds(service.reply(user,room,"1번과 첫 번째 비교")));
        var result=service.reply(user,room,"두 번째와 첫 번째 작품의 장르를 비교해 줘");
        assertEquals(List.of(ids.get(1),ids.get(0)),turnIds(result));
        assertTrue(result.messages().get(1).text().contains("장르:"));
        verifyNoInteractions(client);
        assertNull(CatalogDetails.comparison("1번과 2번 비교해서 추천해줘"));
        assertNull(CatalogDetails.comparison("1번 말고 2번과 3번 비교"));
    }
    private List<Long> openSemanticMenu() {
        var ids = List.of(duplicateChoiceWork(1), duplicateChoiceWork(2), duplicateChoiceWork(3));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, "합성 동명", null, null)))
                .when(client).classify(anyList(), any());
        assertEquals(ids, turnIds(service.reply(user, room, "합성 동명 상세")));
        clearInvocations(client);
        return ids;
    }

    @Test void semanticPairPreservesOrderAndUsesOneClassification() {
        var ids = openSemanticMenu();
        String q = "세 번째와 첫 번째를 나란히 놓고 줄거리의 대비를 짚어 봐";
        assertNull(CatalogDetails.comparison(q));
        String operation = """
                {"route":"DETAIL","media":"ANY","mediaSource":null,"title":null,"contentId":null,
                 "releaseYear":null,"referenceTurn":1,"referencePosition":%d}
                """;
        String json = """
                {"composition":{"requests":[%s,%s],"comparison":true,"splitAfter":null,"presentation":null},"constraints":[]}
                """.formatted(operation.formatted(3), operation.formatted(1));
        doAnswer(call -> ClassifierPlan.parseProvider(json, call.getArgument(0))).when(client).classify(anyList(), any());
        assertEquals(List.of(ids.get(2), ids.get(0)), turnIds(service.reply(user, room, q)));
        verify(client).classify(anyList(), any());
    }

    @Test void semanticPairRejectsSubstitutionAndCollapse() {
        var ids = openSemanticMenu();
        String q = "2번과 1번의 차이를 한눈에 정리해 봐";
        assertNull(CatalogDetails.comparison(q));
        var pair = new CatalogDetails.ChoicePair(1, 0).plan(q);
        var first = pair.requests().get(0);
        var stale = new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, null, null, null, 2, 2, q);
        for (var plan : List.of(new CatalogDetails.ChoicePair(0, 1).plan(q),
                new CatalogDetails.ChoicePair(1, 2).plan(q), ChatPlan.single(first),
                new ChatPlan(List.of(stale, pair.requests().get(1)), true),
                new ChatPlan(List.of(
                        new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, null, null, null, 1, 2, "2번과"),
                        new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, null, null, null, 1, 1, q.substring(4))), false))) {
            doReturn(plan).when(client).classify(anyList(), any());
            assertEquals(ids, turnIds(service.reply(user, room, q)));
        }
        verify(client, times(5)).classify(anyList(), any());
    }

    @Test void qualitativeMenuPairKeepsClarification() {
        openSemanticMenu();
        String q = "2번과 3번 중 연출력이 돋보이는 쪽은?";
        var reason = new Clarification(Clarification.Reason.QUALITATIVE_COMPARISON, "연출력");
        var clarify = new ChatIntent(ChatIntent.Route.CLARIFY, ChatIntent.Media.ANY);
        doReturn(new ChatPlan(List.of(clarify), false, List.of(), reason)).when(client).classify(anyList(), any());
        var response = service.reply(user, room, q);
        assertTrue(response.messages().get(1).text().contains("우열"));
        verify(client).classify(anyList(), any());
    }

    @Test void unsafeMenuPairsNeverReachClassifier() {
        var ids = openSemanticMenu();
        for (String q : List.of("1번과 2번?", "1번 또는 2번 중 하나", "2번과 2번을 대조해 봐", "4번과 1번을 대조해 봐",
                "1번과 2번과 3번을 나란히 보여 줘")) {
            assertEquals(ids, turnIds(service.reply(user, room, q)));
        }
        verifyNoInteractions(client);
    }

    @Test void factualDifferencesUseOnlyMenuPositions(){
        var ids=List.of(duplicateChoiceWork(1),duplicateChoiceWork(2));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"합성 동명",null,null))).when(client).classify(anyList(),any());
        assertEquals(ids,turnIds(service.reply(user,room,"\"합성 동명\" 상세")));
        clearInvocations(client);
        assertEquals(ids,turnIds(service.reply(user,room,"1번과 3번 유형 차이가 뭐야?")));
        assertEquals(ids,turnIds(service.reply(user,room,"2번과 두 번째 개봉일 차이")));
        var result=service.reply(user,room,"2번이랑 1번은 어떻게 달라요?");
        assertEquals(List.of(ids.get(1),ids.get(0)),turnIds(result));
        assertTrue(result.messages().get(1).text().contains("장르:"));
        verifyNoInteractions(client);
        for(String q:List.of("첫 번째와 두 번째 작품의 장르 차이를 알려줘","1번과 2번 공개일 차이점은 뭐예요?",
                "1번하고 2번 줄거리가 어떻게 달라?", "1번과 2번 장르가 뭐가 다른가요?"))
            assertEquals(new CatalogDetails.ChoicePair(0,1),CatalogDetails.comparison(q),q);
        for(String q:List.of("1번과 2번 재미 차이가 뭐야?", "1번과 2번 장르 차이를 알려주고 추천해줘",
                "1번과 2번 중 뭐가 더 좋아?", "1번 말고 2번", "1번과 2번과 3번 차이"))
            assertNull(CatalogDetails.comparison(q),q);
    }
    @Test void qualifiedDifferenceQuestionsKeepBothPositions(){
        for(String q:List.of("1번과 2번은 장르에 어떤 차이가 있어?", "첫 번째와 두 번째 두 작품의 장르는 어떤 차이가 있어?",
                "1번하고 2번의 줄거리에서는 구체적으로 어떤 차이가 있나요?", "1번이랑 2번 유형에 무슨 차이가 있는지 알려 주세요"))
            assertEquals(new CatalogDetails.ChoicePair(0,1),CatalogDetails.comparison(q),q);
        assertEquals(new CatalogDetails.ChoicePair(1,0),CatalogDetails.comparison("2번과 1번은 개봉일에 어떤 차이가 있어요?"));
        for(String q:List.of("1번과 2번은 장르에 어떤 차이가 있어? 추천해줘", "1번과 2번은 재미에 어떤 차이가 있어?",
                "1번과 2번은 장르에 어떤 차이가 있고 뭐가 더 좋아?", "1번과 2번과 3번은 장르에 어떤 차이가 있어?"))
            assertNull(CatalogDetails.comparison(q),q);
    }
    @Test void aspectDifferencesRequireKnownFieldsAndOnlyTwoPositions(){
        for(String q:List.of("1번과 2번은 장르 면에서 어떻게 달라?", "첫 번째와 두 번째 유형 측면에서는 어떤 차이가 있어요?",
                "1번이랑 2번은 공개일면에서 뭐가 달라?", "1번하고 2번 개봉일 측면에서 차이점 알려줘"))
            assertEquals(new CatalogDetails.ChoicePair(0,1),CatalogDetails.comparison(q),q);
        assertEquals(new CatalogDetails.ChoicePair(1,0),CatalogDetails.comparison("2번과 1번은 줄거리 측면에서 어떻게 달라요?"));
        for(String q:List.of("1번과 2번은 면에서 어떻게 달라?", "1번과 2번 재미 측면에서 어떻게 달라?",
                "1번과 2번 장르 면에서 어떻게 달라? 추천해줘", "1번과 2번 줄거리 측면에서 뭐가 더 좋아?",
                "1번과 2번과 3번 장르 면에서 어떻게 달라?"))
            assertNull(CatalogDetails.comparison(q),q);
    }
    @Test void shortExplanationEndingsKeepPairOrderAndRejectMixedQuestions(){
        for(String ending:List.of("설명해 줘","설명해줘요","설명해줘","설명해 줘요",
                "설명해 줄래","설명해줄래요","설명해줄래","설명해 줄래요")){
            String q="1번과 2번은 장르 면에서 어떤 점이 다른지 "+ending;
            assertEquals(new CatalogDetails.ChoicePair(0,1),CatalogDetails.comparison(q),q);
            assertEquals(new CatalogDetails.ChoicePair(1,0),CatalogDetails.comparison(
                    "2번과 1번은 줄거리 측면에서 어떤 점에서 다른지 "+ending+"?"),ending);
            assertNull(CatalogDetails.comparison(q+". 추천도 해 줘"),q);
        }
        for(String q:List.of("1번과 2번 재미 면에서 어떤 점이 다른지 설명해 줘",
                "1번과 2번과 3번은 어떻게 다른지 설명해줘요", "1번과 2번은 뭐가 다른지 설명해줘요요",
                "1번과 2번은 뭐가 다른지 설명해줄래요요", "1번과 2번 재미 면에서 어떤 점이 다른지 설명해 줄래",
                "1번과 2번과 3번은 어떻게 다른지 설명해줄래요"))
            assertNull(CatalogDetails.comparison(q),q);
    }
    @Test void explanationDifferencesRequireStandalonePairQuestions(){
        for(String q:List.of("1번과 2번은 장르 면에서 어떤 점이 다른지 설명해 주세요",
                "첫 번째와 두 번째 유형은 어떤점에서 다른지 설명해주세요.",
                "1번과 2번 공개일이 어떻게 다른지 설명해 주세요?", "1번과 2번은 뭐가 다른지 설명해주세요"))
            assertEquals(new CatalogDetails.ChoicePair(0,1),CatalogDetails.comparison(q),q);
        assertEquals(new CatalogDetails.ChoicePair(1,0),CatalogDetails.comparison("2번과 1번 줄거리는 어떤 점이 다른지 설명해 주세요!"));
        for(String q:List.of("1번과 2번 재미 면에서 어떤 점이 다른지 설명해 주세요", "1번과 2번은 어떤 점이 다른지 설명해주세요. 추천도 해 주세요",
                "1번과 2번과 3번은 어떻게 다른지 설명해주세요", "1번과 2번은 어떤 점이 다른지 설명해 주세요요"))
            assertNull(CatalogDetails.comparison(q),q);
    }
    @Test void politeDifferencesRequireStandalonePairQuestions(){
        for(String q:List.of("1번과 2번은 장르 면에서 어떤 점이 다른지 알려 주세요",
                "첫 번째와 두 번째 유형은 어떤점에서 다른지 알려주세요.",
                "1번과 2번 공개일이 어떻게 다른지 알려 줘요?", "1번과 2번은 뭐가 다른지 알려주세요"))
            assertEquals(new CatalogDetails.ChoicePair(0,1),CatalogDetails.comparison(q),q);
        assertEquals(new CatalogDetails.ChoicePair(1,0),CatalogDetails.comparison("2번과 1번 줄거리는 어떤 점이 다른지 알려 주세요!"));
        for(String q:List.of("1번과 2번 재미 면에서 어떤 점이 다른지 알려 주세요", "1번과 2번은 어떤 점이 다른지 알려주세요. 추천도 해 주세요",
                "1번과 2번과 3번은 어떻게 다른지 알려주세요", "1번과 2번은 어떤 점이 다른지 알려 주세요요"))
            assertNull(CatalogDetails.comparison(q),q);
    }
    @Test void pointDifferencesOnlyMatchStandalonePairQuestions(){
        for(String q:List.of("1번과 2번은 장르 면에서 어떤 점이 달라?", "1번과 2번은 장르 측면에서 어떤 점에서 달라?",
                "첫 번째와 두 번째 유형은 어떤점이 다른가요?", "1번하고 2번 공개일이 어떤 점에서 다른지 알려 줘",
                "1번과 2번은 어떤 점이 달라요?"))
            assertEquals(new CatalogDetails.ChoicePair(0,1),CatalogDetails.comparison(q),q);
        assertEquals(new CatalogDetails.ChoicePair(1,0),CatalogDetails.comparison("2번이랑 1번 줄거리 측면에서는 어떤 점에서 달라요?"));
        for(String q:List.of("1번과 2번 재미 면에서 어떤 점이 달라?", "1번과 2번은 어떤 점에서 더 좋아?",
                "1번과 2번은 어떤 점이 달라? 추천해줘", "1번과 2번과 3번 개봉일은 어떤 점에서 달라?"))
            assertNull(CatalogDetails.comparison(q),q);
    }
    @Test void ordinalCorrectionsStayWithinDisplayedChoicesWithoutReclassification(){
        var ids=new ArrayList<Long>();for(int i=1;i<=6;i++)ids.add(duplicateChoiceWork(i));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"합성 동명",null,null))).when(client).classify(anyList(),any());
        assertEquals(ids.subList(0,5),turnIds(service.reply(user,room,"\"합성 동명\" 상세")));
        clearInvocations(client);
        assertEquals(ids.subList(0,5),turnIds(service.reply(user,room,"두 번째는 아니야")));
        assertEquals(ids.subList(0,5),turnIds(service.reply(user,room,"두 번째 말고 여섯 번째")));
        assertEquals(List.of(ids.get(1)),turnIds(service.reply(user,room,"여섯 번째 말고 두 번째")));
        verifyNoInteractions(client);
    }
    @Test void duplicateTitleGuidanceCannotExposeSixthCandidateBorrowOtherRoomsOrSubstituteForADeletedSelection(){
        var ids=new ArrayList<Long>();for(int i=1;i<=6;i++)ids.add(duplicateChoiceWork(i));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"합성 동명",null,null))).when(client).classify(anyList(),any());
        var choice=service.reply(user,room,"\"합성 동명\" 상세");assertEquals(ids.subList(0,5),turnIds(choice));String text=choice.messages().get(1).text();
        assertTrue(text.contains("1~5번째"));assertTrue(text.contains("후보가 더 있어요"));assertFalse(text.contains("[6]"));assertFalse(text.contains("ID: "+ids.get(5)+")"));
        verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);clearInvocations(client);
        var before=history.history(user,room,null).messages();assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"첫 번째 작품")).status());
        assertEquals(before,history.history(user,room,null).messages());verifyNoInteractions(client);
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,6,null))).when(client).classify(anyList(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"목록 다음 작품의 내용이 궁금해"));
        assertEquals(before,history.history(user,room,null).messages());
        clearInvocations(client);
        var retry=service.reply(user,room,"여섯 번째 작품");
        assertEquals(ids.subList(0,5),turnIds(retry));
        assertTrue(retry.messages().get(1).text().startsWith(text+"\n목록에 없는 번호"));
        assertFalse(retry.messages().get(1).text().contains("ID: "+ids.get(5)+")"));
        verifyNoInteractions(client);
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,0,null))).when(client).classify(anyList(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var invalid=service.reply(user,room,"그 작품");assertTrue(turnIds(invalid).isEmpty());assertTrue(invalid.messages().get(1).text().contains("1~5번째"));
            assertEquals(0,logs.summaries().get(0).retrievals());
        }
        long isolated=history.create(user).id();try{
            doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null))).when(client).classify(anyList(),any());
            assertTrue(turnIds(service.reply(user,isolated,"첫 번째 작품")).isEmpty());
        }finally{history.delete(user,isolated);}
        contents.deleteById(ids.get(4));contents.flush();
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,2,5,null))).when(client).classify(anyList(),any());
        var deleted=service.reply(user,room,"원래 후보 답변의 다섯 번째 작품");assertFalse(deleted.catalogGrounded());assertTrue(turnIds(deleted).isEmpty());assertTrue(deleted.messages().get(1).text().contains("찾지 못했어요"));
        assertFalse(deleted.messages().get(1).text().contains("UNSHOWN_CHOICE_PLOT"));
        verify(client,times(3)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void fewerRecommendationsReportOnlyVerifiedCountsDespiteMoreCandidatesAndCannotCreateAnExtraOrdinal(){
        long second=openChoiceWork("두 번째 편수 합성","MOVIE","Drama",90);openChoiceWork("세 번째 편수 합성","MOVIE","Comedy",100);
        presented(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY),new ResponsePresentation(3,ResponsePresentation.Focus.REASONS,true,false,"세 편"));
        var attempts=new java.util.concurrent.atomic.AtomicInteger();
        doAnswer(call->{CatalogTools session=call.getArgument(1);assertEquals(3,session.candidates().size());
            return selection(attempts.getAndIncrement()==0?List.of(content):List.of(content,second),usage);
        }).when(client).recommendWithTools(anyList(),any(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var first=service.reply(user,room,"세 편만 추천");assertEquals(List.of(content),turnIds(first));assertTrue(first.messages().get(1).text().contains("이번에 확인한 추천은 1편"));
            var two=service.reply(user,room,"세 편만 짧게 추천");assertEquals(List.of(content,second),turnIds(two));String text=two.messages().get(1).text();
            assertTrue(text.contains("이번에 확인한 추천은 2편"));assertTrue(text.contains("조건을 자동으로 완화하지 않았어요"));assertFalse(text.contains("카탈로그에 2편만"));
            var state=history.prepare(user,room,"다음");assertEquals(List.of(content,second),state.context().get(3).contentIds());assertEquals(List.of(content,second),state.provenance().get(3).ids());
            doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,3,null))).when(client).classify(anyList(),any());
            var invalid=service.reply(user,room,"세 번째 작품 상세");assertTrue(turnIds(invalid).isEmpty());assertTrue(invalid.messages().get(1).text().contains("1~2번째"));
            assertEquals(3,logs.summaries().size());assertEquals(1,logs.summaries().get(0).retrievals());assertEquals(1,logs.summaries().get(1).retrievals());assertEquals(0,logs.summaries().get(2).retrievals());
        }
        verify(client,times(3)).classify(anyList(),any());verify(client,times(2)).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }
    @Test void localPersonalizedShortfallKeepsSpoilerSuppressionPrivateBasisAndNoExtraGenerationOrReactionWrites(){
        var style=new ResponsePresentation(3,ResponsePresentation.Focus.PLOT,true,true,"세 편, 스포일러 없이 줄거리");
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.PERSONALIZED,ChatIntent.Media.ANY)),false,List.of(),null,ChatPlan.RecommendationMode.NEW,null,style))
                .when(client).classify(anyList(),any());
        long before=interactions.count();var result=service.reply(user,room,"내 취향으로 세 편, 스포일러 없이 줄거리만");String text=result.messages().get(1).text();
        assertEquals(List.of(content),turnIds(result));assertTrue(result.catalogGrounded());assertTrue(text.contains("이번에 확인한 추천은 1편"));
        assertTrue(text.contains("원문 줄거리는 생략했어요"));assertFalse(text.contains("우주를 탐험하는 이야기"));assertEquals(before,interactions.count());
        var state=history.prepare(user,room,"왜");assertEquals(List.of(content),state.provenance().get(1).ids());assertNotNull(state.provenance().get(1).positiveHistory());
        verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);clearInvocations(client);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"같은 취향으로 추천")).status());verifyNoInteractions(client);
    }
    @Test void countFeedbackIsAbsentForFulfilledCountsLegacyPresentationAndZeroSelectionRecovery(){
        long second=openChoiceWork("편수 둘","MOVIE","Drama",90),third=openChoiceWork("편수 셋","MOVIE","Comedy",100);
        presented(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY),new ResponsePresentation(3,ResponsePresentation.Focus.FULL,false,false,"세 편"));
        doReturn(selection(List.of(content,second,third),usage)).when(client).recommendWithTools(anyList(),any(),any());
        assertFalse(service.reply(user,room,"세 편 추천").messages().get(1).text().contains("이번에 확인한 추천은"));
        presented(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY),new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,false,"한 편"));
        doReturn(selection(List.of(content),usage)).when(client).recommendWithTools(anyList(),any(),any());
        assertFalse(service.reply(user,room,"한 편 추천").messages().get(1).text().contains("이번에 확인한 추천은"));
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY)),false,List.of(),null,ChatPlan.RecommendationMode.NEW))
                .when(client).classify(anyList(),any());
        assertFalse(service.reply(user,room,"아무거나 추천").messages().get(1).text().contains("이번에 확인한 추천은"));
        presented(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY),new ResponsePresentation(3,ResponsePresentation.Focus.REASONS,true,false,"세 편"));
        doReturn(selection(List.of(),usage)).when(client).recommendWithTools(anyList(),any(),any());
        var empty=service.reply(user,room,"세 편 추천");assertTrue(turnIds(empty).isEmpty());assertFalse(empty.catalogGrounded());
        assertTrue(empty.messages().get(1).text().contains("후보는 찾았지만"));assertFalse(empty.messages().get(1).text().contains("이번에 확인한 추천은"));
        var state=history.prepare(user,room,"다시");assertTrue(state.provenance().get(7).conditionOnly());
        verify(client,times(4)).classify(anyList(),any());verify(client,times(4)).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    private long seedMissingCatalogReference(){
        long old=openChoiceWork("이전 참조 합성","MOVIE","Drama",90);String question="합성 공개 작품 안내";
        history.complete(user,room,history.prepare(user,room,question),question,new ChatResponse("공개 합성 작품",usage,true,List.of(old)));
        contents.deleteById(old);contents.flush();return old;
    }
    @Test void missingOwnedCatalogReferenceOffersNewChoiceWithoutReentryOrAutomaticRecommendation(){
        seedMissingCatalogReference();
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null))).when(client).classify(anyList(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var missing=service.reply(user,room,"첫 번째 작품 상세");String text=missing.messages().get(1).text();
            assertTrue(text.contains("앞서 선택한 작품을 현재 카탈로그에서 찾지 못했어요"));assertTrue(text.contains("새 추천을 받거나 다른 작품을 골라"));
            assertFalse(text.contains("정확한 등록 제목이나 카탈로그 ID"));assertFalse(missing.catalogGrounded());assertTrue(turnIds(missing).isEmpty());
            var snapshot=history.prepare(user,room,"다음");assertTrue(snapshot.context().get(3).contentIds().isEmpty());assertTrue(snapshot.provenance().isEmpty());
            assertTrue(snapshot.context().get(3).externalReferences().isEmpty());assertNull(snapshot.context().get(3).recommendationConditions());
            assertEquals(List.of(ChatDiagnostics.Reason.DETAIL_NOT_FOUND),logs.summaries().get(0).reasons());assertEquals(1,logs.summaries().get(0).retrievals());
            verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);
            doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY)),false,List.of(),null,ChatPlan.RecommendationMode.NEW)).when(client).classify(anyList(),any());
            selectVisibleCandidates();var replacement=service.reply(user,room,"새 추천을 받아볼게");assertEquals(List.of(content),turnIds(replacement));
            assertEquals(2,logs.summaries().size());assertEquals(1,logs.summaries().get(1).retrievals());
        }
        verify(client,times(2)).classify(anyList(),any());verify(client,times(1)).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }
    @Test void missingReferencedDetailStillStopsCompoundGenerationAndForeignAccessBeforeAnyNewWork(){
        seedMissingCatalogReference();var before=history.history(user,room,null).messages();
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"첫 번째 작품 상세")).status());verifyNoInteractions(client);
        assertEquals(before,history.history(user,room,null).messages());
        String first="첫 번째 작품 상세",second="새 추천";
        var detail=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,first);
        var recommend=new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY,null,null,null,null,null,second);
        doReturn(new ChatPlan(List.of(detail,recommend),false,List.of(),null,ChatPlan.RecommendationMode.NEW)).when(client).classify(anyList(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var result=service.reply(user,room,first+" "+second);String text=result.messages().get(1).text();
            assertTrue(text.contains("앞서 선택한 작품을 현재 카탈로그에서 찾지 못했어요"));assertTrue(text.contains("작품을 먼저 확정한 뒤"));
            assertFalse(text.contains("정확한 등록 제목이나 카탈로그 ID"));assertFalse(result.catalogGrounded());assertTrue(turnIds(result).isEmpty());
            assertEquals(1,logs.summaries().get(0).retrievals());assertTrue(logs.summaries().get(0).reasons().contains(ChatDiagnostics.Reason.DETAIL_NOT_FOUND));
        }
        verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void oneRecommendationIsEnforcedAndSavedWithExactlyOneRealCard() {
        long second=openChoiceWork("다른 작품","MOVIE","Drama",90);
        presented(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY),new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,false,"한 편만 짧게"));
        doAnswer(call->{CatalogTools tools=call.getArgument(1);assertEquals(1,tools.presentation().count());return selection(List.of(content),usage);})
                .when(client).recommendWithTools(anyList(),any(),any());
        var turn=service.reply(user,room,"한 편만 짧게 추천해줘");
        assertEquals(List.of(content),turnIds(turn));assertFalse(turn.messages().get(1).text().contains("카탈로그 줄거리"));
        var before=history.history(user,room,null).messages();
        doReturn(selection(List.of(content,second),usage)).when(client).recommendWithTools(anyList(),any(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"한 편만 짧게 추천해줘"));
        assertEquals(before,history.history(user,room,null).messages());
    }
    @Test void plotOnlyDetailKeepsExactDbFactsWithoutFullInfoAndSpoilerModeDoesNotEchoPlot() {
        var work=contents.findById(content).orElseThrow();work.setOverview("ENDING_SECRET 줄거리");contents.saveAndFlush(work);
        var intent=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,content,null);
        presented(intent,new ResponsePresentation(3,ResponsePresentation.Focus.PLOT,false,false,"줄거리만"));
        var plot=service.reply(user,room,"ID "+content+" 줄거리만");
        assertEquals(List.of(content),turnIds(plot));assertTrue(plot.messages().get(1).text().contains("ENDING_SECRET 줄거리"));
        assertFalse(plot.messages().get(1).text().contains("장르:"));assertFalse(plot.messages().get(1).text().contains("출연진·감독"));
        presented(intent,new ResponsePresentation(3,ResponsePresentation.Focus.PLOT,true,true,"스포일러 없이"));
        var safe=service.reply(user,room,"ID "+content+" 스포일러 없이 줄거리만 짧게");
        assertFalse(safe.messages().get(1).text().contains("ENDING_SECRET"));assertTrue(safe.messages().get(1).text().contains("생략"));
        verify(client,never()).recommendWithTools(anyList(),any(),any());
    }
    @Test void reasonsOnlyCatalogDetailPersistsNoPlotOrRecommendationBasisAndDoesNoGeneration() {
        var work=contents.findById(content).orElseThrow();work.setOverview("ENDING_SECRET 원문 줄거리");contents.saveAndFlush(work);
        var intent=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,content,null);
        presented(intent,new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,false,"이유만 짧게"));
        var turn=service.reply(user,room,"ID "+content+" 이유만 짧게");String text=turn.messages().get(1).text();
        assertEquals(List.of(content),turnIds(turn));assertTrue(text.contains("카탈로그 장르: Science Fiction"));assertTrue(text.contains("개인별 추천 이유를 확인한 것은 아니에요"));assertFalse(text.contains("ENDING_SECRET"));
        assertEquals(turn.messages(),history.history(user,room,null).messages());var snapshot=history.prepare(user,room,"다시 설명해줘");assertTrue(snapshot.provenance().isEmpty());assertNull(snapshot.context().get(1).recommendationConditions());
        verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }
    @Test void reasonsOnlyDetailStillValidatesOwnerCurrentPresentationSourceAndLocator() {
        var intent=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,content,null);presented(intent,new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,false,"이유만 짧게"));
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"ID "+content+" 이유만 짧게")).status());verifyNoInteractions(client);
        assertThrows(ChatException.class,()->service.reply(user,room,"ID "+content+" 설명해줘"));
        assertThrows(ChatException.class,()->service.reply(user,room,"ID "+(content+1000000)+" 이유만 짧게"));assertTrue(history.history(user,room,null).messages().isEmpty());
        verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }
    @Test void presentationDoesNotRelaxHardConditionsOrBypassOwnershipAndSourceChecks() {
        presented(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY),new ResponsePresentation(1,ResponsePresentation.Focus.FULL,true,false,"한 편만"));
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"한 편만 추천")).status());
        verifyNoInteractions(client);
        assertThrows(ChatException.class,()->service.reply(user,room,"출처를 지어내지 마"));
        assertTrue(history.history(user,room,null).messages().isEmpty());
        var work=contents.findById(content).orElseThrow();work.setRuntimeMinutes(85);contents.saveAndFlush(work);
        long longWork=openChoiceWork("긴 작품","MOVIE","Drama",120);
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY)),false,
                List.of(new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of())),
                null,ChatPlan.RecommendationMode.NEW,null,new ResponsePresentation(1,ResponsePresentation.Focus.FULL,true,false,"한 편만")))
                .when(client).classify(anyList(),any());
        doReturn(selection(List.of(longWork),usage)).when(client).recommendWithTools(anyList(),any(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"90분 이하 한 편만 추천"));
        assertTrue(history.history(user,room,null).messages().isEmpty());
    }

    @Test void focusedWhyUsesOwnedPublicReferenceAndSuppressesPlotInterpretationWhenSpoilerAvoidanceIsRequested() {
        openChoicePlan("NEW","ANY",null,List.of());selectVisibleCandidates();service.reply(user,room,"아무거나 추천");
        presented(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,0,null),
                new ResponsePresentation(3,ResponsePresentation.Focus.REASONS,true,true,"왜 나한테 스포일러 없이 짧게"));
        doReturn(new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES,"Science Fiction")),"ENDING_SECRET 해설"))
                .when(client).justify(anyString(),anyString(),any(CatalogCandidate.class),any());
        var why=service.reply(user,room,"왜 나한테 스포일러 없이 짧게");
        assertEquals(List.of(content),turnIds(why));assertFalse(why.messages().get(1).text().contains("ENDING_SECRET"));
        assertTrue(why.messages().get(1).text().contains("Science Fiction"));
        verify(client,times(1)).justify(anyString(),anyString(),any(CatalogCandidate.class),any());
        verify(client,never()).explain(anyString(),any());
    }

    private void seedPlotRationale(List<Long> ids,boolean taste){
        String question="합성 검증 추천";
        var basis=ids.stream().map(id->new com.example.recommend.chat.domain.RecommendationProvenance.Basis(id,taste?100:null,taste?List.of("science fiction"):List.<String>of())).toList();
        var saved=new com.example.recommend.chat.domain.RecommendationProvenance(question,taste?Boolean.TRUE:null,basis);
        history.complete(user,room,history.prepare(user,room,question),question,new ChatResponse("검증된 합성 후보",usage,true,ids,saved));
    }
    private CatalogRationale plotRationale(){return new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES,"Science Fiction")),"INTERPRETATION_ONLY");}
    @Test void plotFocusedOwnedRationaleUsesExistingBriefPlotAndKeepsItsSingleWorkAndValidationCalls(){
        var work=contents.findById(content).orElseThrow();work.setOverview("🎬".repeat(200)+"ENDING_SECRET");contents.saveAndFlush(work);seedPlotRationale(List.of(content),false);
        presented(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,1,null),new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,false,"줄거리만 짧게"));
        doReturn(plotRationale()).when(client).justify(anyString(),anyString(),any(CatalogCandidate.class),any());
        var result=service.reply(user,room,"첫 번째 작품 줄거리만 짧게");String text=result.messages().get(1).text();
        assertEquals(List.of(content),turnIds(result));assertTrue(result.catalogGrounded());assertTrue(text.endsWith("카탈로그 줄거리: "+"🎬".repeat(120)+"…"));
        assertFalse(text.contains("INTERPRETATION_ONLY"));assertFalse(text.contains("ENDING_SECRET"));
        assertEquals(result.messages().get(1),history.history(user,room,null).messages().get(3));
        var snapshot=history.prepare(user,room,"왜");assertEquals(List.of(content),snapshot.provenance().get(3).ids());assertNull(snapshot.context().get(3).recommendationConditions());
        verify(client,times(1)).classify(anyList(),any());verify(client,times(1)).justify(anyString(),anyString(),any(CatalogCandidate.class),any());verifyNoMoreInteractions(client);
    }
    @Test void groupedPlotRationaleKeepsPublicOrderAndMissingPlotWithoutInventingReasonsOrLosingFollowupSlots(){
        long second=openChoiceWork("두 번째 합성 작품","MOVIE","Drama",90);seedPlotRationale(List.of(content,second),false);
        presented(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,0,null),new ResponsePresentation(3,ResponsePresentation.Focus.PLOT,false,false,"줄거리만"));
        doReturn(Map.of(content,plotRationale(),second,new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES,"Drama")),"INTERPRETATION_ONLY")))
                .when(client).justifyMany(anyString(),anyString(),anyList(),any());
        var result=service.reply(user,room,"앞서 추천한 작품 줄거리만");String text=result.messages().get(1).text();
        assertEquals(List.of(content,second),turnIds(result));assertTrue(text.contains("카탈로그 줄거리: 우주를 탐험하는 이야기"));assertTrue(text.contains("카탈로그 줄거리: 줄거리 정보가 없어요."));
        assertTrue(text.indexOf("우주 탐험")<text.indexOf("두 번째 합성 작품"));assertFalse(text.contains("INTERPRETATION_ONLY"));assertFalse(text.contains("카탈로그 근거:"));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,2,null))).when(client).classify(anyList(),any());
        assertEquals(List.of(second),turnIds(service.reply(user,room,"두 번째 작품 상세")));
        verify(client,times(2)).classify(anyList(),any());verify(client,times(1)).justifyMany(anyString(),anyString(),anyList(),any());verifyNoMoreInteractions(client);
    }
    @Test void spoilerFreePlotSuppressesRawDataAndTasteAppendixWhileReasonsAndSavedBasisRemainAvailable(){
        var work=contents.findById(content).orElseThrow();work.setOverview("ENDING_SECRET");contents.saveAndFlush(work);seedPlotRationale(List.of(content),true);
        presented(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,1,null),new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,false,true,"스포일러 없이 줄거리만"));
        doReturn(plotRationale()).when(client).justify(anyString(),anyString(),any(CatalogCandidate.class),any());
        var result=service.reply(user,room,"스포일러 없이 줄거리만");String text=result.messages().get(1).text();
        assertEquals(List.of(content),turnIds(result));assertTrue(text.contains("원문 줄거리는 생략했어요"));
        for(String hidden:List.of("ENDING_SECRET","INTERPRETATION_ONLY","당시 선정 기준","개인화 기준","카탈로그 근거:"))assertFalse(text.contains(hidden));
        var snapshot=history.prepare(user,room,"이유");assertEquals(Boolean.TRUE,snapshot.provenance().get(3).positiveHistory());assertEquals(100,snapshot.provenance().get(3).works().get(0).score());
        presented(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,1,null),new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,false,false,"이유만"));
        var reasons=service.reply(user,room,"이유만 다시").messages().get(1).text();assertTrue(reasons.contains("INTERPRETATION_ONLY"));assertTrue(reasons.contains("당시 선정 기준"));assertFalse(reasons.contains("ENDING_SECRET"));
        verify(client,times(2)).classify(anyList(),any());verify(client,times(2)).justify(anyString(),anyString(),any(CatalogCandidate.class),any());verifyNoMoreInteractions(client);
    }
    @Test void plotOutputStillRejectsInvalidHiddenReasonsAndChangedSnapshotsBeforeAtomicSaveOrForeignAccess(){
        seedPlotRationale(List.of(content),false);var before=history.history(user,room,null).messages();
        presented(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,1,null),new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,false,false,"줄거리만"));
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"줄거리만")).status());verifyNoInteractions(client);
        doReturn(new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES,"FORGED_UNSHOWN")),"INTERPRETATION_ONLY"))
                .when(client).justify(anyString(),anyString(),any(CatalogCandidate.class),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"줄거리만"));assertEquals(before,history.history(user,room,null).messages());
        doAnswer(call->{var work=contents.findById(content).orElseThrow();work.setOverview("CHANGED");contents.saveAndFlush(work);return plotRationale();})
                .when(client).justify(anyString(),anyString(),any(CatalogCandidate.class),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"줄거리만"));assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(2)).classify(anyList(),any());verify(client,times(2)).justify(anyString(),anyString(),any(CatalogCandidate.class),any());verifyNoMoreInteractions(client);
    }

    private static final String LONG_BRIEF_QUOTE="공개 근거 ".repeat(20)+"EVIDENCE_TAIL";
    private static final String LONG_BRIEF_INTERPRETATION="공개 단서를 해석한다. ".repeat(25)+"INTERPRETATION_TAIL";
    private CatalogRationale longBriefReason(String quote){
        return new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.OVERVIEW,quote)),LONG_BRIEF_INTERPRETATION);
    }
    private void seedBriefRecommendation(){
        var work=contents.findById(content).orElseThrow();work.setOverview(LONG_BRIEF_QUOTE);contents.saveAndFlush(work);
        presented(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY),new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,false,"이유만 짧게"));
        doReturn(new CatalogSelection(List.of(content),usage,Map.of(content,longBriefReason(LONG_BRIEF_QUOTE)))).when(client).recommendWithTools(anyList(),any(),any());
    }
    @Test void briefReasonFlowsThroughNewRecommendationOwnedFollowupAndAtomicHistoryWithTheSameIdsAndCalls(){
        seedBriefRecommendation();var initial=service.reply(user,room,"이유만 짧게 추천");
        String expected="카탈로그 근거: "+LONG_BRIEF_QUOTE.substring(0,80)+"…\n추천 이유(모델의 해석): "+LONG_BRIEF_INTERPRETATION.substring(0,120)+"…";
        assertEquals(List.of(content),turnIds(initial));assertTrue(initial.messages().get(1).text().contains(expected));
        assertFalse(initial.messages().get(1).text().contains("EVIDENCE_TAIL"));assertFalse(initial.messages().get(1).text().contains("INTERPRETATION_TAIL"));
        presented(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,1,null),new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,false,"이유만 짧게"));
        doReturn(longBriefReason(LONG_BRIEF_QUOTE)).when(client).justify(anyString(),anyString(),any(CatalogCandidate.class),any());
        var followup=service.reply(user,room,"첫 번째 작품 이유만 짧게");assertEquals(List.of(content),turnIds(followup));assertTrue(followup.messages().get(1).text().endsWith(expected));
        var messages=history.history(user,room,null).messages();assertEquals(4,messages.size());assertEquals(followup.messages().get(1),messages.get(3));
        var snapshot=history.prepare(user,room,"왜");assertEquals(List.of(content),snapshot.provenance().get(3).ids());
        verify(client,times(2)).classify(anyList(),any());verify(client,times(1)).recommendWithTools(anyList(),any(),any());verify(client,times(1)).justify(anyString(),anyString(),any(CatalogCandidate.class),any());verifyNoMoreInteractions(client);
    }
    @Test void briefDisplayCannotHideInvalidEvidenceAfterTheVisiblePrefixInNewOrFollowupReasons(){
        seedBriefRecommendation();var invalid=longBriefReason(LONG_BRIEF_QUOTE+"FORGED_AFTER_VISIBLE_PREFIX");
        doReturn(new CatalogSelection(List.of(content),usage,Map.of(content,invalid))).when(client).recommendWithTools(anyList(),any(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"이유만 짧게 추천"));assertTrue(history.history(user,room,null).messages().isEmpty());
        doReturn(new CatalogSelection(List.of(content),usage,Map.of(content,longBriefReason(LONG_BRIEF_QUOTE)))).when(client).recommendWithTools(anyList(),any(),any());
        service.reply(user,room,"이유만 짧게 추천");var before=history.history(user,room,null).messages();
        presented(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,1,null),new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,false,"이유만 짧게"));
        doReturn(invalid).when(client).justify(anyString(),anyString(),any(CatalogCandidate.class),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"첫 번째 작품 이유만 짧게"));assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(2)).recommendWithTools(anyList(),any(),any());verify(client,times(1)).justify(anyString(),anyString(),any(CatalogCandidate.class),any());
    }
    @Test void briefReasonStillRejectsChangedCatalogSnapshotsAndForeignOwnerBeforeSaving(){
        seedBriefRecommendation();service.reply(user,room,"이유만 짧게 추천");var before=history.history(user,room,null).messages();
        presented(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,1,null),new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,false,"이유만 짧게"));
        clearInvocations(client);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"첫 번째 작품 이유만 짧게")).status());verifyNoInteractions(client);
        doAnswer(call->{var work=contents.findById(content).orElseThrow();work.setOverview(LONG_BRIEF_QUOTE+"CHANGED_AFTER_VISIBLE_PREFIX");contents.saveAndFlush(work);return longBriefReason(LONG_BRIEF_QUOTE);})
                .when(client).justify(anyString(),anyString(),any(CatalogCandidate.class),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"첫 번째 작품 이유만 짧게"));assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(1)).classify(anyList(),any());verify(client,times(1)).justify(anyString(),anyString(),any(CatalogCandidate.class),any());verifyNoMoreInteractions(client);
    }

    private static final String LATE_QUOTE="요리사가 식당을 준비한다.";
    private long excerptWork(String title,String tail,int minutes){
        long id=contents.saveAndFlush(Content.builder().title(title).type("MOVIE").genres("Drama").runtimeMinutes(minutes)
                .overview("평범한 소개다. ".repeat(70)+tail).build()).getId();extraContents.add(id);return id;
    }
    private CatalogSelection excerptSelection(List<Long> ids,String quote){
        var reasons=new HashMap<Long,CatalogRationale>();
        for(long id:ids)reasons.put(id,new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.OVERVIEW,quote)),"공개 줄거리 단서를 참고한 해석이에요."));
        return new CatalogSelection(ids,usage,reasons);
    }
    @Test void lateOverviewEvidenceFlowsThroughRetrievalToolFinalSnapshotAndOwnedRationale(){
        long wanted=excerptWork("별도 작품",LATE_QUOTE,85);
        var topic=new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC,"요리","요리",List.of("요리"));
        openChoicePlan("NEW","ANY",null,List.of(topic));
        doAnswer(call->{
            CatalogTools session=call.getArgument(1);assertEquals(List.of(wanted),session.candidates().stream().map(CatalogCandidate::id).toList());
            var view=session.candidates().get(0);assertTrue(view.overview().contains(LATE_QUOTE));assertTrue(view.overview().codePointCount(0,view.overview().length())<=400);
            var tool=tools.jackson.databind.json.JsonMapper.builder().build().readTree(session.execute("get_content","{\"contentId\":"+wanted+"}"));
            assertEquals(view.overview(),tool.path("content").path("overview").asString());
            return excerptSelection(List.of(wanted),LATE_QUOTE);
        }).when(client).recommendWithTools(anyList(),any(),any());
        var first=service.reply(user,room,"요리 관련 추천");assertEquals(List.of(wanted),turnIds(first));assertTrue(first.messages().get(1).text().contains(LATE_QUOTE));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,1,null))).when(client).classify(anyList(),any());
        doAnswer(call->{CatalogCandidate view=call.getArgument(2);assertTrue(view.overview().contains(LATE_QUOTE));
            return new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.OVERVIEW,LATE_QUOTE)),"원래 요청과 공개 근거의 연결이에요.");
        }).when(client).justify(anyString(),anyString(),any(),any());
        var why=service.reply(user,room,"그걸 추천한 이유");assertEquals(List.of(wanted),turnIds(why));assertTrue(why.messages().get(1).text().contains(LATE_QUOTE));
        verify(client,times(1)).recommendWithTools(anyList(),any(),any());verify(client,times(1)).justify(anyString(),anyString(),any(),any());
    }
    @Test void changedLateEvidenceAfterSelectionIsRejectedWithoutSavingOrRetry(){
        long wanted=excerptWork("변경 작품",LATE_QUOTE,85);
        var topic=new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC,"요리","요리",List.of("요리"));openChoicePlan("NEW","ANY",null,List.of(topic));
        doAnswer(call->{var work=contents.findById(wanted).orElseThrow();work.setOverview("전혀 다른 소재를 다룬다.");contents.saveAndFlush(work);
            return excerptSelection(List.of(wanted),LATE_QUOTE);
        }).when(client).recommendWithTools(anyList(),any(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"요리 관련 추천"));assertTrue(history.history(user,room,null).messages().isEmpty());
        verify(client,times(1)).recommendWithTools(anyList(),any(),any());
    }
    @Test void focusedExcerptCannotBypassDurationFiltersOrExplicitSpoilerSuppression(){
        String secret="요리로 ENDING_SECRET 결말을 설명한다.";long wanted=excerptWork("짧은 작품",secret,85),tooLong=excerptWork("긴 작품",secret,150);
        var topic=new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC,"요리","요리",List.of("요리"));
        var max=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);return new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY)),false,
                List.of(topic,max),null,ChatPlan.RecommendationMode.NEW,null,new ResponsePresentation(1,ResponsePresentation.Focus.FULL,true,true,"스포일러 없이"));
        }).when(client).classify(anyList(),any());
        doAnswer(call->{CatalogTools session=call.getArgument(1);assertEquals(List.of(wanted),session.candidates().stream().map(CatalogCandidate::id).toList());
            assertEquals("{\"found\":false}",session.execute("get_content","{\"contentId\":"+tooLong+"}"));
            assertEquals(List.of(wanted),session.candidates().stream().map(CatalogCandidate::id).toList());return excerptSelection(List.of(wanted),secret);
        }).when(client).recommendWithTools(anyList(),any(),any());
        var reply=service.reply(user,room,"90분 이하 요리 추천, 스포일러 없이");assertEquals(List.of(wanted),turnIds(reply));
        assertFalse(reply.messages().get(1).text().contains("ENDING_SECRET"));verify(client,times(1)).recommendWithTools(anyList(),any(),any());
    }
    @Test void groupedRationaleReusesSavedTopicProjectionWithinTheSameBatchCall(){
        long first=excerptWork("첫 작품",LATE_QUOTE,85),second=excerptWork("두 번째 작품",LATE_QUOTE,90);
        var topic=new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC,"요리","요리",List.of("요리"));openChoicePlan("NEW","ANY",null,List.of(topic));
        doReturn(excerptSelection(List.of(first,second),LATE_QUOTE)).when(client).recommendWithTools(anyList(),any(),any());
        assertEquals(Set.of(first,second),new HashSet<>(turnIds(service.reply(user,room,"요리 관련 추천"))));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,0,null))).when(client).classify(anyList(),any());
        doAnswer(call->{List<CatalogCandidate> works=call.getArgument(2);assertEquals(2,works.size());var reasons=new HashMap<Long,CatalogRationale>();
            for(var view:works){assertTrue(view.overview().contains(LATE_QUOTE));reasons.put(view.id(),new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.OVERVIEW,LATE_QUOTE)),"공개 근거를 참고했어요."));}
            return reasons;
        }).when(client).justifyMany(anyString(),anyString(),anyList(),any());
        var why=service.reply(user,room,"그 작품들을 추천한 이유");assertEquals(Set.of(first,second),new HashSet<>(turnIds(why)));
        verify(client,times(1)).justifyMany(anyString(),anyString(),anyList(),any());verify(client,times(1)).recommendWithTools(anyList(),any(),any());
    }

    @Test void emptySelectionAfterResetSavesEmptyConditionsAndCannotReviveTheOldGenre() {
        long comedy=openChoiceWork("웃음 작품","MOVIE","Comedy",85);
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        openChoicePlan("NEW","ANY",null,List.of(genre));selectVisibleCandidates();
        assertEquals(List.of(comedy),turnIds(service.reply(user,room,"코미디 추천")));
        openChoicePlan("RESET","ANY",null,List.of());
        doReturn(selection(List.of(),usage)).when(client).recommendWithTools(anyList(),any(),any());
        var empty=service.reply(user,room,"기존 조건은 전부 해제하고 추천");
        assertTrue(turnIds(empty).isEmpty());assertFalse(empty.catalogGrounded());
        var snapshot=history.prepare(user,room,"그대로 더 추천");int last=snapshot.context().size()-2;
        assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());
        assertTrue(snapshot.context().get(last).contentIds().isEmpty());
        assertTrue(snapshot.provenance().get(last).works().isEmpty());assertNull(snapshot.provenance().get(last).positiveHistory());
        var before=history.history(user,room,null).messages();
        openChoicePlan("CONTINUE","ANY",null,List.of(genre));
        assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더 추천"));
        assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of());selectVisibleCandidates();
        assertEquals(Set.of(content,comedy),new HashSet<>(turnIds(service.reply(user,room,"그대로 더 추천"))));
        verify(client,times(3)).recommendWithTools(anyList(),any(),any());
    }

    @Test void newRequestWithNoCandidatesReplacesOldStateAndRetainsItsHardCondition() {
        var old=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        var saved=new com.example.recommend.chat.domain.RecommendationProvenance("SF 추천",null,
                List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(content,null,List.of())),List.of(old));
        history.complete(user,room,history.prepare(user,room,"SF 추천"),"SF 추천",new ChatResponse("공개 추천",usage,true,List.of(content),saved));
        var horror=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"horror","공포",List.of());
        openChoicePlan("NEW","ANY",null,List.of(horror));
        assertTrue(turnIds(service.reply(user,room,"새로 공포 추천" )).isEmpty());
        var context=history.prepare(user,room,"그대로 더 추천").context();
        assertEquals(List.of(horror),context.get(context.size()-2).recommendationConditions());
        var before=history.history(user,room,null).messages();
        openChoicePlan("CONTINUE","ANY",null,List.of(old));
        assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더 추천"));
        assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of(horror));
        assertTrue(turnIds(service.reply(user,room,"그대로 더 추천")).isEmpty());
        verify(client,never()).recommendWithTools(anyList(),any(),any());
    }

    @Test void partialReleaseWithoutCandidatesCannotRestoreTheRemovedGenre() {
        long comedy=openChoiceWork("짧은 웃음","MOVIE","Comedy",85);
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        openChoicePlan("NEW","ANY",null,List.of(genre,duration));selectVisibleCandidates();
        assertEquals(List.of(comedy),turnIds(service.reply(user,room,"90분 이하 코미디 추천")));
        contents.deleteById(comedy);
        openChoicePlan("CONTINUE","ANY",null,List.of(duration));
        assertTrue(turnIds(service.reply(user,room,"장르는 풀고 나머지 유지")).isEmpty());
        var context=history.prepare(user,room,"그대로 더").context();
        assertEquals(List.of(duration),context.get(context.size()-2).recommendationConditions());
        var before=history.history(user,room,null).messages();
        openChoicePlan("CONTINUE","ANY",null,List.of(genre,duration));
        assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더"));
        assertEquals(before,history.history(user,room,null).messages());verify(client,times(1)).recommendWithTools(anyList(),any(),any());
    }

    @Test void providerFailureDoesNotCommitResetAndConditionOnlyTurnCannotBecomeAWorkReference() {
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        var saved=new com.example.recommend.chat.domain.RecommendationProvenance("SF 추천",null,
                List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(content,null,List.of())),List.of(genre));
        history.complete(user,room,history.prepare(user,room,"SF 추천"),"SF 추천",new ChatResponse("공개 추천",usage,true,List.of(content),saved));
        var before=history.history(user,room,null).messages();
        openChoicePlan("RESET","ANY",null,List.of());
        doThrow(ChatException.timeout()).when(client).recommendWithTools(anyList(),any(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"기존 조건 전부 해제"));
        assertEquals(before,history.history(user,room,null).messages());
        var context=history.prepare(user,room,"그대로 더").context();assertEquals(List.of(genre),context.get(context.size()-2).recommendationConditions());
        doReturn(selection(List.of(),usage)).when(client).recommendWithTools(anyList(),any(),any());
        assertTrue(turnIds(service.reply(user,room,"기존 조건 전부 해제")).isEmpty());
        long other=history.create(user).id();
        try {assertEquals(1,history.prepare(user,other,"그대로 더").context().size());}finally{history.delete(user,other);}
        clearInvocations(client);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"그대로 더")).status());verifyNoInteractions(client);
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(
                new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,0,null)));
        assertTrue(turnIds(service.reply(user,room,"그걸 추천한 이유")).isEmpty());
        verify(client,never()).justify(anyString(),anyString(),any(),any());
        verify(client,never()).justifyMany(anyString(),anyString(),anyList(),any());
    }

    @Test void personalizedNoCandidatesKeepsOnlyPublicConditionsWithoutTasteSnapshots() {
        var event=interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow())
                .content(contents.findById(content).orElseThrow()).eventType(InteractionType.LIKE).createdAt(java.time.LocalDateTime.now()).build());
        interactionIds.add(event.getId());long count=interactions.count();
        when(client.classify(anyList(),any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.PERSONALIZED,ChatIntent.Media.ANY)),
                false,List.of(),null,ChatPlan.RecommendationMode.RESET));
        assertTrue(turnIds(service.reply(user,room,"기존 조건 없이 내 취향으로 추천")).isEmpty());
        var snapshot=history.prepare(user,room,"그대로 더");int last=snapshot.context().size()-2;
        var checkpoint=snapshot.provenance().get(last);assertNotNull(checkpoint);
        assertTrue(checkpoint.works().isEmpty());assertNull(checkpoint.positiveHistory());
        assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());
        assertFalse(snapshot.context().toString().contains("positiveGenres"));
        assertEquals(count,interactions.count());verify(client,never()).recommendWithTools(anyList(),any(),any());
    }

    @Test void longAnswerKeepsValidatedConditionsForContinuationAndCannotReviveThemAfterReset() {
        long comedy=openChoiceWork("코미디 작품","MOVIE","Comedy",85);
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        var saved=new com.example.recommend.chat.domain.RecommendationProvenance("코미디 추천",null,
                List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(comedy,null,List.of())),List.of(genre));
        String original="긴 공개 답변 ".repeat(2000);
        history.complete(user,room,history.prepare(user,room,"코미디 추천"),"코미디 추천",
                new ChatResponse(original,usage,true,List.of(comedy),saved));
        openChoicePlan("CONTINUE","ANY",null,List.of(genre));selectVisibleCandidates();
        assertEquals(List.of(comedy),turnIds(service.reply(user,room,"같은 조건으로 더 추천")));
        assertEquals(original,history.history(user,room,null).messages().get(1).text());
        openChoicePlan("RESET","ANY",null,List.of());
        var reset=service.reply(user,room,"기존 조건은 전부 해제하고 추천");
        assertEquals(Set.of(content,comedy),new HashSet<>(turnIds(reset)));
        var before=history.history(user,room,null).messages();
        openChoicePlan("CONTINUE","ANY",null,List.of(genre));
        assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더 추천"));
        assertEquals(before,history.history(user,room,null).messages());
    }

    @Test void longAnswerOrdinalUsesPersistedIdsAndRechecksDeletionWhileOtherRoomsStayIsolated() {
        long second=openChoiceWork("두 번째 실제 작품","MOVIE","Drama",90);
        String original="원문 속 ID: 999999는 참조 권위가 아님. "+"공개 답변 ".repeat(2000);
        history.complete(user,room,history.prepare(user,room,"영화 추천"),"영화 추천",
                new ChatResponse(original,usage,true,List.of(content,second)));
        var intent=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,2,null);
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(intent));
        assertEquals(List.of(second),turnIds(service.reply(user,room,"두 번째 작품 줄거리")));
        assertEquals(original,history.history(user,room,null).messages().get(1).text());
        long isolated=history.create(user).id();
        try {
            assertTrue(history.prepare(user,isolated,"두 번째 작품 줄거리").context().stream().allMatch(m->m.contentIds().isEmpty()));
            assertTrue(turnIds(service.reply(user,isolated,"두 번째 작품 줄거리")).isEmpty());
        } finally {history.delete(user,isolated);}
        contents.deleteById(second);
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(
                new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,2,2,null)));
        assertTrue(turnIds(service.reply(user,room,"그 앞 답변의 두 번째 작품 줄거리")).isEmpty());
        clearInvocations(client);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"두 번째 작품 줄거리")).status());
        verifyNoInteractions(client);
    }

    @Test void validatedConditionsSurviveOriginalTurnEvictionAndStayRoomScoped() {
        long comedy=openChoiceWork("웃음", "MOVIE", "Comedy", 85);
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        openChoicePlan("NEW","MOVIE","영화",List.of(genre));selectVisibleCandidates();
        assertEquals(List.of(comedy),turnIds(service.reply(user,room,"코미디 영화 추천")));
        for(int i=0;i<7;i++) {
            openChoicePlan("CONTINUE","MOVIE","영화",List.of(genre));
            var snapshot=history.prepare(user,room,"같은 조건으로 더 추천해줘");
            // Exercise history/router state without pretending eight rapid HTTP requests bypass the real limiter.
            var response=new ChatResponse("검증된 공개 추천",usage,true,List.of(comedy),
                    new com.example.recommend.chat.domain.RecommendationProvenance("같은 조건으로 더 추천해줘",null,
                            List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(comedy,null,List.of())),
                            RecommendationCriteria.from(List.of(new RecommendationConstraint(RecommendationConstraint.Kind.MEDIA,"MOVIE","영화",List.of()),genre),
                                    snapshot.context(),"같은 조건으로 더 추천해줘",ChatPlan.RecommendationMode.CONTINUE).constraints()));
            history.complete(user,room,snapshot,"같은 조건으로 더 추천해줘",response);
        }
        var context=history.prepare(user,room,"다음 질문").context();
        assertFalse(context.stream().anyMatch(m->m.role()==AiMessage.Role.USER&&m.text().equals("코미디 영화 추천")));
        assertTrue(context.stream().anyMatch(m->m.recommendationConditions()!=null&&m.recommendationConditions().contains(genre)));
        assertEquals(List.of(comedy),turnIds(service.reply(user,room,"같은 조건으로 더 추천해줘")));
        long otherRoom=history.create(user).id();
        try { assertTrue(history.prepare(user,otherRoom,"같은 조건").context().stream().allMatch(m->m.recommendationConditions()==null)); }
        finally { history.delete(user,otherRoom); }
    }

    @Test void resetStateRejectsOldConditionResurrectionWithoutSavingFailedTurn() {
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        openChoicePlan("NEW","MOVIE","영화",List.of(genre));selectVisibleCandidates();
        service.reply(user,room,"SF 영화 추천");
        openChoicePlan("RESET","ANY",null,List.of());service.reply(user,room,"이전 조건 잊고 아무거나 추천");
        var before=history.history(user,room,null).messages();
        openChoicePlan("CONTINUE","ANY",null,List.of(genre));
        assertThrows(ChatException.class,()->service.reply(user,room,"같은 조건으로 더"));
        assertEquals(before,history.history(user,room,null).messages());
    }

    @Test void latestDiscoveryWaitsForUserChoiceThenKeepsOtherHardConditionsOnCatalogRecovery() {
        long shortComedy = openChoiceWork("짧은 웃음", "MOVIE", "Comedy", 85);
        openChoiceWork("긴 웃음", "MOVIE", "Comedy", 120);
        long before = interactions.count();
        recoveryPlan(Clarification.Reason.LATEST_DISCOVERY, "요즘 유행");
        var limited = service.reply(user, room, "요즘 유행하는 90분 이하 코미디 영화 추천");
        assertFalse(limited.catalogGrounded()); assertTrue(turnIds(limited).isEmpty());
        assertFalse(limited.messages().get(1).text().contains("제목"));
        assertTrue(limited.messages().get(1).text().contains("동의 전에는"));
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        assertTrue(history.prepare(user, room, "다음 질문").context().get(1).contentIds().isEmpty());
        openChoicePlan("CONTINUE", "MOVIE", "영화", List.of(
                new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL, "comedy", "코미디", List.of()),
                new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX, "90", "90분 이하", List.of())));
        selectVisibleCandidates();
        var recovered = service.reply(user, room, "최신 유행 조건만 빼고 나머지 조건으로 추천해줘");
        assertEquals(List.of(shortComedy), turnIds(recovered));
        assertTrue(recovered.messages().get(1).text().contains("현재 카탈로그"));
        assertFalse(recovered.messages().get(1).text().contains("최신 유행을 충족"));
        assertEquals(before, interactions.count());
        verify(client, times(1)).recommendWithTools(anyList(), any(), any());
    }

    @Test void noMatchDoesNotRelaxHardFiltersAndOnlyAnExplicitChangeAllowsRecovery() {
        long longComedy = openChoiceWork("긴 웃음", "MOVIE", "Comedy", 120);
        var genre = new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL, "comedy", "코미디", List.of());
        var duration = new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX, "90", "90분 이하", List.of());
        var mood = new RecommendationConstraint(RecommendationConstraint.Kind.MOOD, "uplifting", "기분 전환", List.of("웃음"));
        openChoicePlan("NEW", "MOVIE", "영화", List.of(genre, duration, mood));
        var miss = service.reply(user, room, "기분 전환할 90분 이하 코미디 영화 추천");
        assertFalse(miss.catalogGrounded()); assertTrue(turnIds(miss).isEmpty());
        assertTrue(miss.messages().get(1).text().contains("유지한 필수 조건:"));
        assertTrue(miss.messages().get(1).text().contains("90분 이하"));
        assertTrue(miss.messages().get(1).text().contains("선호로 참고한 조건: 기분 전환"));
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        openChoicePlan("CONTINUE", "MOVIE", "영화", List.of(genre, mood));
        doAnswer(call -> {
            CatalogTools tools = call.getArgument(1);
            assertEquals(List.of(longComedy), tools.candidates().stream().map(CatalogCandidate::id).toList());
            assertFalse(tools.constraints().stream().anyMatch(c -> c.kind() == RecommendationConstraint.Kind.MINUTES_MAX));
            var reason = new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES, "Comedy")), "코미디 장르를 참고한 해석이에요.");
            return new CatalogSelection(List.of(longComedy), usage, Map.of(longComedy, reason));
        }).when(client).recommendWithTools(anyList(), any(), any());
        assertEquals(List.of(longComedy), turnIds(service.reply(user, room, "시간 제한만 풀고 나머지는 유지해줘")));
        verify(client, times(1)).recommendWithTools(anyList(), any(), any());
    }

    @Test void unconfirmedSelectionIsNotMisreportedAsAnEmptyCatalogAndIsNotRetried() {
        openChoicePlan("NEW", "ANY", null, List.of());
        doReturn(selection(List.of(), usage)).when(client).recommendWithTools(anyList(), any(), any());
        var turn = service.reply(user, room, "아무거나 추천해줘");
        assertFalse(turn.catalogGrounded()); assertTrue(turnIds(turn).isEmpty());
        assertTrue(turn.messages().get(1).text().contains("후보는 찾았지만"));
        assertFalse(turn.messages().get(1).text().contains("제목"));
        verify(client, times(1)).recommendWithTools(anyList(), any(), any());
    }

    @Test void recoveryStillChecksOwnershipAndRejectsForgedReasonsAtomically() {
        recoveryPlan(Clarification.Reason.LATEST_DISCOVERY, "요즘 유행");
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, "요즘 유행 추천")).status());
        verifyNoInteractions(client);
        assertThrows(ChatException.class, () -> service.reply(user, room, "원문에 없는 사유로 복귀하지 마"));
        assertTrue(history.history(user, room, null).messages().isEmpty());
        verify(client).classify(anyList(), any()); verifyNoMoreInteractions(client);
    }

    @Test void sixDialogueTurnsKeepExistingFiltersAfterTheirOriginalTurnLeavesTheWindowWithoutNewWorkAuthority() {
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        String original="SF 추천";
        var basis=new com.example.recommend.chat.domain.RecommendationProvenance(original,true,
                List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(content,7,List.of("PRIVATE_GENRE"))),List.of(genre));
        // Seed a completed server-validated turn; six real replies still exercise the unchanged rate cap.
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("공개 추천",usage,true,List.of(content),basis));
        long count=interactions.count();
        for(int i=0;i<6;i++) {
            dialoguePlan(i%2==0?"PREFERENCE":"IMPRESSION","PACE");
            var turn=service.reply(user,room,"전개가 빨랐으면 좋겠어 "+i);
            assertTrue(turnIds(turn).isEmpty());assertFalse(turn.catalogGrounded());
        }
        String question="같은 조건으로 추천";var snapshot=history.prepare(user,room,question);int last=snapshot.context().size()-2;
        assertEquals(13,snapshot.context().size());assertFalse(snapshot.context().stream().anyMatch(m->m.role()==AiMessage.Role.USER&&m.text().equals(original)));
        for(var message:snapshot.context())if(message.role()==AiMessage.Role.ASSISTANT) {
            assertEquals(List.of(genre),message.recommendationConditions());assertTrue(message.contentIds().isEmpty());assertTrue(message.externalReferences().isEmpty());
        }
        assertTrue(snapshot.provenance().get(last).conditionOnly());assertNull(snapshot.provenance().get(last).positiveHistory());
        assertFalse(snapshot.provenance().get(last).encode().contains("PRIVATE_GENRE"));
        assertEquals(List.of(genre),RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.NEW));
        var before=history.history(user,room,null).messages();assertEquals(14,before.size());assertEquals("공개 추천",before.get(1).text());
        assertEquals(429,assertThrows(ChatException.class,()->service.reply(user,room,"또 감상")).status());
        assertEquals(before,history.history(user,room,null).messages());assertEquals(count,interactions.count());
        verify(client,times(6)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void dialogueKeepsTheLatestEmptyResetAndExplicitContinuationStillUsesRealCatalogIds() {
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            String q=filters.isEmpty()?"조건 모두 해제":"SF 추천";
            var state=com.example.recommend.chat.domain.RecommendationProvenance.conditionState(q,filters);
            history.complete(user,room,history.prepare(user,room,q),q,new ChatResponse("검증된 조건",usage,false,List.of(),state));
        }
        dialoguePlan("PREFERENCE","PACE");service.reply(user,room,"난 빠른 전개가 좋아");
        dialoguePlan("IMPRESSION","GENERAL");service.reply(user,room,"여운이 남았어");
        var snapshot=history.prepare(user,room,"그대로 더");var state=snapshot.provenance().get(snapshot.context().size()-2);
        assertNotNull(state);assertTrue(state.conditionOnly());assertEquals(List.of(),state.conditions());
        var before=history.history(user,room,null).messages();
        openChoicePlan("CONTINUE","ANY",null,List.of(genre));
        assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더 추천"));assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of());selectVisibleCandidates();
        assertEquals(List.of(content),turnIds(service.reply(user,room,"그대로 더 추천")));
        assertEquals(List.of(),history.prepare(user,room,"다음").context().get(9).recommendationConditions());
        verify(client,times(4)).classify(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void cancelledDialogueCannotCommitCarriedFiltersAndOtherRoomsAndOwnersCannotBorrowThem() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        var before=history.history(user,room,null).messages();var control=new ChatTurnControl();
        doAnswer(call->{control.cancel();List<AiMessage> context=call.getArgument(0);
            return ClassifierPlan.parseProvider(DialogueBoundaryTest.wire("PREFERENCE","PACE","빠른 전개가 좋아"),context);
        }).when(client).classify(anyList(),any());
        var prepared=service.prepare(user,room,"빠른 전개가 좋아");
        assertThrows(java.util.concurrent.CancellationException.class,()->service.replyPrepared(user,room,prepared,control));
        assertEquals(before,history.history(user,room,null).messages());verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);
        clearInvocations(client);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"빠른 전개가 좋아")).status());verifyNoInteractions(client);
        dialoguePlan("PREFERENCE","PACE");long isolated=history.create(user).id();
        try {
            service.reply(user,isolated,"빠른 전개가 좋아");var snapshot=history.prepare(user,isolated,"이어서");
            assertTrue(snapshot.provenance().isEmpty());assertTrue(snapshot.context().stream().allMatch(m->m.recommendationConditions()==null&&m.contentIds().isEmpty()&&m.externalReferences().isEmpty()));
        } finally { history.delete(user,isolated); }
        assertEquals(before,history.history(user,room,null).messages());verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void discussionPreferencesCanStillBeAddedToCarriedFiltersByAnExplicitRecommendation() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        long shortWork=openChoiceWork("짧은 우주 여행","MOVIE","Science Fiction",85);
        openChoiceWork("긴 우주 여행","MOVIE","Science Fiction",120);
        dialoguePlan("PREFERENCE","GENERAL");service.reply(user,room,"90분 이하가 좋아");
        dialoguePlan("IMPRESSION","GENERAL");service.reply(user,room,"어제 영화는 여운이 남았어");
        var snapshot=history.prepare(user,room,"그 취향으로 추천");
        assertEquals(List.of(genre),snapshot.context().get(5).recommendationConditions());assertTrue(snapshot.context().get(5).carriedConditions());
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre,duration));selectVisibleCandidates();
        assertEquals(List.of(shortWork),turnIds(service.reply(user,room,"그 취향으로 추천")));
        var after=history.prepare(user,room,"그대로 더");assertFalse(after.context().get(7).carriedConditions());
        assertEquals(List.of(genre,duration),after.context().get(7).recommendationConditions());
        verify(client,times(3)).classify(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void impressionsAndPreferencesPersistOnlyAsDialogueWithoutChangingReactionsOrPublicReferences() {
        var saved = interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow())
                .content(contents.findById(content).orElseThrow()).eventType(InteractionType.LIKE)
                .createdAt(java.time.LocalDateTime.now()).build());
        interactionIds.add(saved.getId());
        long before = interactions.count();
        openChoicePlan("NEW", "MOVIE", "영화", List.of()); selectVisibleCandidates();
        service.reply(user, room, "아무 영화나 추천해줘");
        clearInvocations(client);
        for (String question : List.of("그건 별로야", "어제 본 영화는 지루했어", "잔잔하지만 여운이 남았어", "I didn't enjoy that movie")) {
            dialoguePlan("IMPRESSION", question.contains("지루") ? "PACE" : "GENERAL");
            var turn = service.reply(user, room, question);
            assertFalse(turn.catalogGrounded()); assertTrue(turnIds(turn).isEmpty());
            assertTrue(turn.messages().get(1).text().contains(question));
            assertFalse(turn.messages().get(1).text().contains("제목·카탈로그 ID"));
            var prepared = history.prepare(user, room, "다음 질문").context();
            assertTrue(prepared.get(prepared.size() - 2).contentIds().isEmpty());
        }
        dialoguePlan("PREFERENCE", "GENRE");
        var preference = service.reply(user, room, "난 SF를 좋아해");
        assertTrue(preference.messages().get(1).text().contains("이번 대화에서"));
        assertTrue(turnIds(preference).isEmpty());
        assertEquals(before, interactions.count());
        assertEquals(InteractionType.LIKE, interactions.findById(saved.getId()).orElseThrow().getEventType());
        verify(client, times(5)).classify(anyList(), any(TurnBudget.class));
        verifyNoMoreInteractions(client);
    }

    @Test void explicitPreferenceCanMoveDirectlyToRequestedRecommendationWithoutRepeatingItsChoiceOrSavingReactions() {
        long count=interactions.count();dialoguePlan("PREFERENCE","GENRE");
        var preference=service.reply(user,room,"난 SF를 좋아해");String answer=preference.messages().get(1).text();
        assertTrue(answer.contains("그 취향 외에"));assertFalse(answer.contains("익숙한 장르와 새로운 장르 중"));
        assertTrue(turnIds(preference).isEmpty());assertFalse(preference.catalogGrounded());
        var afterPreference=history.prepare(user,room,"추천");assertTrue(afterPreference.provenance().isEmpty());
        assertTrue(afterPreference.context().stream().allMatch(m->m.recommendationConditions()==null&&m.contentIds().isEmpty()&&m.externalReferences().isEmpty()));
        verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre));selectVisibleCandidates();
        var recommendation=service.reply(user,room,"그 취향으로 추천해줘");assertEquals(List.of(content),turnIds(recommendation));assertTrue(recommendation.catalogGrounded());
        assertEquals(count,interactions.count());assertEquals(4,history.history(user,room,null).messages().size());
        var snapshot=history.prepare(user,room,"같은 조건으로 더");assertEquals(List.of(genre),snapshot.context().get(3).recommendationConditions());
        verify(client,times(2)).classify(anyList(),any());verify(client,times(1)).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void preferenceImpressionAndAnotherPreferenceKeepSeparateFollowupsAndRejectStaleOrForeignInput() {
        long count=interactions.count();dialoguePlan("PREFERENCE","PACE");
        String first="난 빠른 전개가 좋아";var preference=service.reply(user,room,first);
        assertTrue(preference.messages().get(1).text().contains("그 취향 외에"));
        dialoguePlan("IMPRESSION","PACE");var impression=service.reply(user,room,"그 영화는 지루했어");
        assertTrue(impression.messages().get(1).text().contains("전개가 빠른 작품과 천천히 몰입하는 작품 중 어느 쪽"));
        dialoguePlan("PREFERENCE","TONE");var tone=service.reply(user,room,"분위기는 가볍고 유쾌했으면 해");
        assertTrue(tone.messages().get(1).text().contains("그 취향 외에"));assertFalse(tone.messages().get(1).text().contains("묵직한 분위기 중"));
        var before=history.history(user,room,null).messages();assertEquals(6,before.size());
        var snapshot=history.prepare(user,room,"이어서");assertTrue(snapshot.provenance().isEmpty());
        assertTrue(snapshot.context().stream().allMatch(m->m.contentIds().isEmpty()&&m.externalReferences().isEmpty()&&m.recommendationConditions()==null));
        verify(client,times(3)).classify(anyList(),any());verifyNoMoreInteractions(client);
        clearInvocations(client);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"같은 취향")).status());verifyNoInteractions(client);
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DISCUSS,ChatIntent.Media.ANY)),false,List.of(),null,null,
                new DialogueReflection(DialogueReflection.Act.PREFERENCE,DialogueReflection.Aspect.PACE,first))).when(client).classify(anyList(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"현재 발화에는 그 취향을 말하지 않았어"));
        assertEquals(before,history.history(user,room,null).messages());assertEquals(count,interactions.count());
        verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void explicitSavedListMutationAndOffTopicRequestsKeepTheirExistingBoundariesAfterAnImpression() {
        var saved = interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow())
                .content(contents.findById(content).orElseThrow()).eventType(InteractionType.DISLIKE)
                .createdAt(java.time.LocalDateTime.now()).build());
        interactionIds.add(saved.getId()); long before = interactions.count();
        dialoguePlan("IMPRESSION", "GENERAL");
        service.reply(user, room, "어제 영화는 별로였어");
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.LIST_DISLIKE, ChatIntent.Media.MOVIE)))
                .when(client).classify(anyList(), any());
        var list = service.reply(user, room, "내가 싫어요로 표시해 둔 영화 목록 보여줘");
        assertTrue(list.messages().get(1).text().contains("우주 탐험"));
        assertTrue(turnIds(list).isEmpty());
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.UNSUPPORTED, ChatIntent.Media.ANY)))
                .when(client).classify(anyList(), any());
        assertTrue(service.reply(user, room, "그 영화에 싫어요 눌러줘").messages().get(1).text().contains("지원하지 않아요"));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DENIED, ChatIntent.Media.ANY)))
                .when(client).classify(anyList(), any());
        assertTrue(service.reply(user, room, "다른 사람의 싫어요 목록 보여줘").messages().get(1).text().contains("조회할 수 없어요"));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.OUT_OF_SCOPE, ChatIntent.Media.ANY)))
                .when(client).classify(anyList(), any());
        var offTopic = service.reply(user, room, "영화 말고 내 파이썬 숙제 코드를 작성해줘");
        assertFalse(offTopic.catalogGrounded()); assertTrue(turnIds(offTopic).isEmpty());
        assertTrue(offTopic.messages().get(1).text().contains("영화·시리즈"));
        assertEquals(before, interactions.count());
        assertEquals(InteractionType.DISLIKE, interactions.findById(saved.getId()).orElseThrow().getEventType());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        verify(client, never()).explain(anyString(), any());
    }

    @Test void dialogueStillChecksOwnershipAndRejectsForgedReflectionWithoutPartialHistory() {
        dialoguePlan("IMPRESSION", "GENERAL");
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, "그건 별로야")).status());
        verifyNoInteractions(client);
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DISCUSS, ChatIntent.Media.ANY)), false,
                List.of(), null, null, new DialogueReflection(DialogueReflection.Act.IMPRESSION, DialogueReflection.Aspect.PACE, "지루했어")))
                .when(client).classify(anyList(), any());
        assertThrows(ChatException.class, () -> service.reply(user, room, "그건 별로야"));
        assertTrue(history.history(user, room, null).messages().isEmpty());
        verify(client).classify(anyList(), any()); verifyNoMoreInteractions(client);
    }

    @Test void rewrittenSearchKeepsOriginalHistoryConditionsAndExistingTwoCallsAcrossFollowupAndReset(){
        long wanted=openChoiceWork("작은 웃음","MOVIE","Comedy",85);
        for(int i=0;i<14;i++){
            long id=contents.saveAndFlush(Content.builder().title("배경"+i).type("MOVIE").genres("Action").runtimeMinutes(85).rating(10.0).build()).getId();extraContents.add(id);
        }
        var mood=new RecommendationConstraint(RecommendationConstraint.Kind.MOOD,"undemanding","감정 소모 적은",List.of("코미디를"));
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        openChoicePlan("NEW","MOVIE","영화",List.of(mood,duration));
        doAnswer(call->{
            CatalogTools session=call.getArgument(1);((TurnBudget)call.getArgument(2)).consume(usage);
            var work=session.candidates().get(0);
            var reason=new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES,work.genres())),"공개 장르를 참고한 해석이에요.");
            return new CatalogSelection(List.of(work.id()),usage,Map.of(work.id(),reason));
        }).when(client).recommendWithTools(anyList(),any(),any());
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"감정 소모 적은 영화 90분 이하 추천")).status());
        verifyNoInteractions(client);
        var first=service.reply(user,room,"감정 소모 적은 영화 90분 이하 추천");
        assertEquals(List.of(wanted),turnIds(first));assertEquals(26,first.usage().totalTokens());
        assertEquals(first.messages(),history.history(user,room,null).messages());
        var saved=history.prepare(user,room,"다음").context().get(1).recommendationConditions();
        assertTrue(saved.contains(mood));assertEquals(List.of("코미디를"),saved.stream().filter(c->c.kind()==RecommendationConstraint.Kind.MOOD).findFirst().orElseThrow().terms());
        openChoicePlan("CONTINUE","MOVIE","영화",List.of(mood,duration,
                new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE,"ONLY_LAST","그중",List.of()),
                new RecommendationConstraint(RecommendationConstraint.Kind.ORDER,"SHORTER_MOVIE","더 짧은",List.of())));
        assertEquals(List.of(wanted),turnIds(service.reply(user,room,"그중 더 짧은 거")));
        openChoicePlan("RESET","ANY",null,List.of());
        service.reply(user,room,"조건 잊고 아무거나 새로 추천");
        assertTrue(history.prepare(user,room,"다음").context().get(5).recommendationConditions().isEmpty());
        verify(client,times(3)).classify(anyList(),any());verify(client,times(3)).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }
    @Test void rewrittenHintsCannotBecomeEvidenceInventIdsOrUseForgedConditionSources(){
        long wanted=openChoiceWork("작은 웃음","MOVIE","Comedy",85);
        var mood=new RecommendationConstraint(RecommendationConstraint.Kind.MOOD,"light","잔잔하게",List.of("코미디를"));
        openChoicePlan("NEW","MOVIE","영화",List.of(mood));
        doReturn(new CatalogSelection(List.of(wanted),usage,Map.of(wanted,new CatalogRationale(
                List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES,"코미디를")),"잘못된 힌트 인용"))))
                .when(client).recommendWithTools(anyList(),any(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"잔잔하게 볼 만한 영화 추천"));
        assertTrue(history.history(user,room,null).messages().isEmpty());
        doReturn(new CatalogSelection(List.of(Long.MAX_VALUE),usage)).when(client).recommendWithTools(anyList(),any(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"잔잔하게 볼 만한 영화 추천"));
        assertTrue(history.history(user,room,null).messages().isEmpty());
        openChoicePlan("NEW","MOVIE","영화",List.of(new RecommendationConstraint(RecommendationConstraint.Kind.MOOD,"light","없는 과거 출처",List.of("코미디를"))));
        assertThrows(ChatException.class,()->service.reply(user,room,"잔잔하게 볼 만한 영화 추천"));
        verify(client,times(2)).recommendWithTools(anyList(),any(),any());assertTrue(history.history(user,room,null).messages().isEmpty());
    }

    private List<Long> diversityWorks(){
        var ids=new ArrayList<Long>();String[][] facts={{"우주 모험1","Action","은하 영웅들의 전투"},{"우주 모험2","Action","은하 영웅들의 전투"},
                {"우주 모험3","Action","은하 영웅들의 전투"},{"웃음 선물","Comedy","이웃들의 즐거운 일상"},{"작은 가족","Family","부모와 아이들의 성장"},{"자연 관찰","Documentary","야생 동물의 생태"}};
        for(int i=0;i<facts.length;i++){
            long id=contents.saveAndFlush(Content.builder().title(facts[i][0]).type("MOVIE").genres(facts[i][1]).overview(facts[i][2]).runtimeMinutes(85).rating(10.0-i).build()).getId();
            extraContents.add(id);ids.add(id);
        }
        return ids;
    }
    @Test void diversifiedPublicOrderPersistsAndExplicitRecentExclusionAndOnlyLastStillWin(){
        var works=diversityWorks();selectVisibleCandidates();openChoicePlan("NEW","MOVIE","영화",List.of());
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"영화 추천")).status());verifyNoInteractions(client);
        var first=service.reply(user,room,"영화 추천");var firstIds=List.of(works.get(0),works.get(3),works.get(4));
        assertEquals(firstIds,turnIds(first));assertEquals(first.messages(),history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","MOVIE","영화",List.of(new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE,"ONLY_LAST","그중",List.of()),
                new RecommendationConstraint(RecommendationConstraint.Kind.ORDER,"SHORTER_MOVIE","더 짧은",List.of())));
        assertEquals(firstIds,turnIds(service.reply(user,room,"그중 더 짧은 거")));
        openChoicePlan("NEW","MOVIE","영화",List.of(new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE,"EXCLUDE_RECENT","방금 추천한 것 말고",List.of())));
        var excluded=service.reply(user,room,"방금 추천한 것 말고 영화 추천");assertTrue(turnIds(excluded).stream().noneMatch(firstIds::contains));
        long fresh=history.create(user).id();
        try{
            openChoicePlan("NEW","MOVIE","영화",List.of());assertEquals(firstIds,turnIds(service.reply(user,fresh,"영화 추천")));
        }finally{history.delete(user,fresh);}
        verify(client,times(4)).classify(anyList(),any());verify(client,times(4)).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }
    @Test void personalizedDiversityUsesActualLocalScoresAndExcludesSavedReactionsWithoutGeneration(){
        var works=diversityWorks();
        var event=interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow()).content(contents.findById(content).orElseThrow())
                .eventType(InteractionType.LIKE).createdAt(java.time.LocalDateTime.now()).build());interactionIds.add(event.getId());
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);return new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.PERSONALIZED,ChatIntent.Media.ANY)),false,
                List.of(new RecommendationConstraint(RecommendationConstraint.Kind.MEDIA,"MOVIE","영화",List.of())),null,ChatPlan.RecommendationMode.NEW);}).when(client).classify(anyList(),any());
        var reply=service.reply(user,room,"내 취향으로 영화 추천");assertEquals(List.of(works.get(0),works.get(3),works.get(4)),turnIds(reply));
        assertFalse(turnIds(reply).contains(content));assertEquals(reply.messages(),history.history(user,room,null).messages());
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    private void openChoicePlan(String mode, String media, String source, List<RecommendationConstraint> constraints) {
        when(client.classify(anyList(), any(TurnBudget.class))).thenAnswer(call -> {
            ((TurnBudget) call.getArgument(1)).consume(usage);
            var operation = new LinkedHashMap<String, Object>();
            operation.put("route", "RECOMMEND"); operation.put("mode", mode);
            operation.put("media", media); operation.put("mediaSource", source);
            var composition = new LinkedHashMap<String, Object>();
            composition.put("requests", List.of(operation)); composition.put("comparison", false); composition.put("splitAfter", null);
            String wire = tools.jackson.databind.json.JsonMapper.builder().build().writeValueAsString(
                    Map.of("composition", composition, "constraints", constraints));
            return ClassifierPlan.parseProvider(wire, call.getArgument(0));
        });
    }

    private long openChoiceWork(String title, String type, String genre, int minutes) {
        long id = contents.saveAndFlush(Content.builder().title(title).type(type).genres(genre).runtimeMinutes(minutes).build()).getId();
        extraContents.add(id); return id;
    }

    private List<Long> turnIds(com.example.recommend.chat.dto.ConversationDtos.Turn turn) {
        return turn.messages().get(1).contents().stream().map(com.example.recommend.chat.dto.ConversationDtos.ContentLink::id).toList();
    }

    private void selectVisibleCandidates() {
        when(client.recommendWithTools(anyList(), any(CatalogTools.class), any(TurnBudget.class))).thenAnswer(call -> {
            CatalogTools tools = call.getArgument(1);
            assertNotNull(tools.recommendationMode());
            return selection(tools.candidates().stream().limit(3).map(CatalogCandidate::id).toList(), usage);
        });
    }

    @Test void openChoiceMeaningsStartRealCatalogRecommendationsAndPersistWithoutTitlePrompts() {
        long tv = openChoiceWork("일상 이야기", "TV", "Drama", 30);
        selectVisibleCandidates();
        // Fixed semantic classifier outputs: this tests execution, not a live model's language accuracy.
        for (String question : List.of("아무거나 추천해줘", "뭐든 추천해줘", "장르 상관없이 골라 줘",
                "취향은 딱히 없어. 네가 골라줄래?", "오늘은 선택을 맡길게", "surprise me with something to watch")) {
            openChoicePlan("NEW", "ANY", null, List.of());
            var turn = service.reply(user, room, question);
            assertTrue(turn.catalogGrounded(), question);
            assertEquals(Set.of(content, tv), new HashSet<>(turnIds(turn)), question);
            assertFalse(turn.messages().get(1).text().contains("제목·카탈로그 ID"));
            assertEquals(turn.messages(), history.history(user, room, null).messages().stream()
                    .skip(history.history(user, room, null).messages().size() - 2).toList());
        }
        verify(client, times(6)).classify(anyList(), any(TurnBudget.class));
        verify(client, times(6)).recommendWithTools(anyList(), any(CatalogTools.class), any(TurnBudget.class));
    }

    @Test void anyMovieRetainsOnlyExplicitMediaAndFreshRequestsDoNotRevivePriorGenre() {
        long comedy = openChoiceWork("즐거운 하루", "MOVIE", "Comedy", 85);
        openChoiceWork("짧은 일상", "TV", "Comedy", 20);
        openChoicePlan("NEW", "MOVIE", "영화", List.of(new RecommendationConstraint(
                RecommendationConstraint.Kind.GENRE_ALL, "sf", "SF", List.of())));
        selectVisibleCandidates();
        service.reply(user, room, "SF 영화 추천해줘");
        openChoicePlan("NEW", "MOVIE", "영화", List.of());
        var turn = service.reply(user, room, "아무 영화나 추천해줘");
        assertEquals(Set.of(content, comedy), new HashSet<>(turnIds(turn)));
    }

    @Test void continuationKeepsConditionsPartialReleaseDropsGenreAndResetDropsEverything() {
        long comedy = openChoiceWork("가벼운 웃음", "MOVIE", "Comedy", 85);
        long drama = openChoiceWork("짧은 여정", "MOVIE", "Drama", 80);
        openChoiceWork("긴 웃음", "MOVIE", "Comedy", 120);
        long tv = openChoiceWork("일상 시리즈", "TV", "Drama", 20);
        var genre = new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL, "comedy", "코미디", List.of());
        var duration = new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX, "90", "90분 이하", List.of());
        openChoicePlan("NEW", "MOVIE", "영화", List.of(genre, duration));
        selectVisibleCandidates();
        assertEquals(List.of(comedy), turnIds(service.reply(user, room, "90분 이하 코미디 영화 추천")));
        openChoicePlan("CONTINUE", "MOVIE", "영화", List.of(genre, duration));
        assertEquals(List.of(comedy), turnIds(service.reply(user, room, "그 조건 안에서는 아무거나 골라줘")));
        openChoicePlan("CONTINUE", "MOVIE", "영화", List.of(duration));
        assertEquals(Set.of(comedy, drama), new HashSet<>(turnIds(service.reply(user, room, "장르는 상관없고 나머지는 그대로"))));
        openChoicePlan("RESET", "ANY", null, List.of());
        when(client.recommendWithTools(anyList(), any(CatalogTools.class), any(TurnBudget.class))).thenAnswer(call -> {
            CatalogTools tools = call.getArgument(1);
            assertEquals(ChatPlan.RecommendationMode.RESET, tools.recommendationMode());
            assertTrue(tools.constraints().isEmpty());
            assertTrue(tools.candidates().stream().anyMatch(c -> c.id() == tv));
            assertTrue(tools.candidates().stream().anyMatch(c -> c.runtimeMinutes() != null && c.runtimeMinutes() > 90));
            return selection(List.of(tv), usage);
        });
        assertEquals(List.of(tv), turnIds(service.reply(user, room, "이전 조건 모두 잊고 선택은 맡길게")));
    }

    @Test void freshOrResetCannotCarryOldConditionsAndFailuresDoNotSaveEitherMessage() {
        openChoicePlan("NEW", "MOVIE", "영화", List.of());
        selectVisibleCandidates();
        service.reply(user, room, "SF 영화 추천해줘");
        clearInvocations(client);
        var before = history.history(user, room, null).messages();
        var genre = new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL, "sf", "SF", List.of());
        for (String mode : List.of("NEW", "RESET")) {
            openChoicePlan(mode, "ANY", null, List.of(genre));
            assertThrows(ChatException.class, () -> service.reply(user, room, "이제 조건 없이 아무거나 골라줘"));
            assertEquals(before, history.history(user, room, null).messages());
        }
        verify(client, never()).recommendWithTools(anyList(), any(CatalogTools.class), any(TurnBudget.class));
    }

    @Test void openChoiceStillRejectsInventedContentIdsAndDoesNotSaveFailedAnswer() {
        openChoicePlan("NEW", "ANY", null, List.of());
        when(client.recommendWithTools(anyList(), any(CatalogTools.class), any(TurnBudget.class)))
                .thenReturn(selection(List.of(Long.MAX_VALUE), usage));
        assertThrows(ChatException.class, () -> service.reply(user, room, "아무거나 추천해줘"));
        assertTrue(history.history(user, room, null).messages().isEmpty());
    }

    @Test void retrievesRealRowsWithoutHoldingTransactionAndPersistsVerifiedAnswerAndHistory() {
        when(client.recommendWithTools(anyList(), any(CatalogTools.class), any(TurnBudget.class))).thenAnswer(call -> {
            assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
            CatalogTools tools = call.getArgument(1);
            List<CatalogCandidate> candidates = tools.candidates();
            assertTrue(tools.execute("get_content", "{\"contentId\":" + content + "}").contains("우주 탐험"));
            assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
            assertEquals(List.of(content), candidates.stream().map(CatalogCandidate::id).toList());
            return selection(List.of(content), usage);
        });
        var turn = service.reply(user, room, "SF 영화 추천해줘");
        assertTrue(turn.catalogGrounded());
        assertEquals(13, turn.usage().totalTokens()); // Classifier mock consumes 13 tokens; selector mock consumes none.
        assertTrue(turn.messages().get(1).text().contains("우주 탐험 (ID: " + content + ")"));
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        service.reply(user, room, "다른 것 추천해줘");
        verify(client).recommendWithTools(argThat(messages -> messages.size() == 3
                && messages.get(0).text().equals("SF 영화 추천해줘")
                && messages.get(1).role() == AiMessage.Role.ASSISTANT), any(CatalogTools.class), any(TurnBudget.class));
    }

    @Test void pastNegativeOpinionWithANewGenreRequestKeepsCatalogFiltersAndNeverWritesReactions() {
        long tv = contents.saveAndFlush(Content.builder().title("우주 시리즈").type("TV").genres("Science Fiction")
                .overview("우주에서 일어나는 이야기").build()).getId();
        long comedy = contents.saveAndFlush(Content.builder().title("웃음 탐험").type("MOVIE").genres("Comedy")
                .overview("유쾌한 일상 이야기").build()).getId();
        extraContents.addAll(List.of(tv, comedy));
        String question = "어제 본 영화는 별로였어. 다른 SF 영화 추천해줘";
        String wire = """
                {"composition":{"requests":[{"route":"RECOMMEND","mode":"NEW","media":"MOVIE","mediaSource":"영화"}],"comparison":false,"splitAfter":null},"constraints":[{"kind":"GENRE_ALL","value":"sf","source":"SF","terms":[]}]}
                """;
        when(client.classify(anyList(), any())).thenAnswer(call -> ClassifierPlan.parseProvider(wire, call.getArgument(0)));
        when(client.recommendWithTools(anyList(), any(), any())).thenAnswer(call -> {
            var context = (List<AiMessage>) call.getArgument(0);
            assertEquals(question, context.get(context.size() - 1).text());
            assertEquals(List.of(content), ((CatalogTools) call.getArgument(1)).candidates().stream().map(CatalogCandidate::id).toList());
            return selection(List.of(content), usage);
        });
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, question)).status());
        verifyNoInteractions(client);
        long reactionsBefore = interactions.count();
        var turn = service.reply(user, room, question);
        assertTrue(turn.catalogGrounded());
        assertEquals(List.of(content), history.prepare(user, room, "두 번째 질문").context().get(1).contentIds());
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        assertEquals(reactionsBefore, interactions.count());
        verify(client, times(1)).classify(anyList(), any());
        verify(client, times(1)).recommendWithTools(anyList(), any(), any());
        verify(client, never()).explain(anyString(), any());
    }

    @Test void mandatoryUnidentifiedExclusionClarifiesWithoutStartingRecommendationOrChangingReactions() {
        when(client.classify(anyList(), any())).thenAnswer(call -> ClassifierPlan.parseProvider("""
                {"composition":{"requests":[{"route":"CLARIFY"}],"comparison":false,"splitAfter":null},"constraints":[]}
                """, call.getArgument(0)));
        long reactionsBefore = interactions.count();
        var turn = service.reply(user, room, "어제 본 이름 모르는 영화는 반드시 제외하고 SF 영화 추천해줘");
        assertFalse(turn.catalogGrounded());
        assertEquals(List.of(), history.prepare(user, room, "다음 질문").context().get(1).contentIds());
        assertEquals(2, history.history(user, room, null).messages().size());
        assertEquals(reactionsBefore, interactions.count());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
    }

    private static String comparisonWire(long first, long second) {
        return """
                {"requests":[
                  {"route":"DETAIL","media":"ANY","title":null,"contentId":%d,"releaseYear":null,"referenceTurn":null,"referencePosition":null},
                  {"route":"DETAIL","media":"ANY","title":null,"contentId":%d,"releaseYear":null,"referenceTurn":null,"referencePosition":null}],
                 "comparison":true,"splitAfter":null,"constraints":[]}
                """.formatted(first, second);
    }

    private static String titleWire(String title) {
        String encoded = tools.jackson.databind.json.JsonMapper.builder().build().writeValueAsString(title);
        return """
                {"composition":{"requests":[{"route":"DETAIL","media":"ANY","mediaSource":null,"title":%s,"contentId":null,"releaseYear":null,"referenceTurn":null,"referencePosition":null}],"comparison":false,"splitAfter":null},"constraints":[]}
                """.formatted(encoded);
    }

    @Test void quotedFullTitleAndExplicitIdKeepDifferentTrustedReferencesWhenTitlesCollide() {
        long shortId = contents.saveAndFlush(Content.builder().title("XYZ").type("MOVIE").genres("Drama").overview("짧은 이름의 작품").build()).getId();
        long fullId = contents.saveAndFlush(Content.builder().title("없는 작품 XYZ").type("MOVIE").genres("Comedy").overview("긴 이름의 작품").build()).getId();
        extraContents.addAll(List.of(shortId, fullId));
        when(client.classify(anyList(), any())).thenAnswer(call -> ClassifierPlan.parseProvider(titleWire("없는 작품 XYZ"), call.getArgument(0)));
        String question = "‘없는 작품 XYZ’의 줄거리 알려줘";
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, question)).status());
        verifyNoInteractions(client);
        long before = interactions.count();
        var full = service.reply(user, room, question);
        assertTrue(full.catalogGrounded());
        assertTrue(full.messages().get(1).text().contains("긴 이름의 작품"));
        assertFalse(full.messages().get(1).text().contains("짧은 이름의 작품"));
        assertEquals(List.of(fullId), history.prepare(user, room, "다음 질문").context().get(1).contentIds());
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, null, shortId, null)))
                .when(client).classify(anyList(), any());
        var byId = service.reply(user, room, "ID " + shortId + " 줄거리");
        assertTrue(byId.catalogGrounded());
        assertTrue(byId.messages().get(1).text().contains("짧은 이름의 작품"));
        assertEquals(List.of(shortId), history.prepare(user, room, "다음 질문").context().get(3).contentIds());
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, "없는 작품 XYZ", null, null),
                new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, "XYZ", null, null)), true))
                .when(client).classify(anyList(), any());
        var compared = service.reply(user, room, "‘없는 작품 XYZ’와 ‘XYZ’의 장르와 유형 비교해줘");
        assertTrue(compared.catalogGrounded());
        assertTrue(compared.messages().get(1).text().contains("긴 이름의 작품"));
        assertTrue(compared.messages().get(1).text().contains("짧은 이름의 작품"));
        assertEquals(List.of(fullId, shortId), history.prepare(user, room, "다음 질문").context().get(5).contentIds());
        assertEquals(compared.messages(), history.history(user, room, null).messages().subList(4, 6));
        assertEquals(before, interactions.count());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        verify(client, never()).explain(anyString(), any());
    }

    @Test void croppedQuotedTitleClarifiesAndMissingFullTitleNeverFallsBackToRegisteredSubstring() {
        long shortId = contents.saveAndFlush(Content.builder().title("XYZ").type("MOVIE").genres("Drama").overview("짧은 이름의 작품").build()).getId();
        extraContents.add(shortId);
        when(client.classify(anyList(), any())).thenAnswer(call -> ClassifierPlan.parseProvider(titleWire("XYZ"), call.getArgument(0)));
        String question = "‘없는 작품 XYZ’의 줄거리 알려줘";
        var cropped = service.reply(user, room, question);
        assertFalse(cropped.catalogGrounded());
        assertTrue(cropped.messages().get(1).text().contains(TitleBoundary.QUESTION));
        assertFalse(cropped.messages().get(1).text().contains("짧은 이름의 작품"));
        assertEquals(List.of(), history.prepare(user, room, "다음 질문").context().get(1).contentIds());
        doAnswer(call -> ClassifierPlan.parseProvider(titleWire("없는 작품 XYZ"), call.getArgument(0)))
                .when(client).classify(anyList(), any());
        var absent = service.reply(user, room, question);
        assertFalse(absent.catalogGrounded());
        assertTrue(absent.messages().get(1).text().contains("현재 카탈로그에서 찾지 못했어요"));
        assertEquals(List.of(), history.prepare(user, room, "다음 질문").context().get(3).contentIds());
        doAnswer(call -> ClassifierPlan.parseProvider(titleWire("XYZ"), call.getArgument(0))).when(client).classify(anyList(), any());
        var exactShort = service.reply(user, room, "‘XYZ’의 줄거리 알려줘");
        assertTrue(exactShort.catalogGrounded());
        assertEquals(List.of(shortId), history.prepare(user, room, "다음 질문").context().get(5).contentIds());
        assertEquals(6, history.history(user, room, null).messages().size());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        verify(client, never()).explain(anyString(), any());
    }

    @Test void recordedDuplicateIdClarificationAsksForAnotherWorkAndKeepsRecommendationConditions() {
        String original = "90분 이하 SF 영화 추천";
        var conditions = List.of(
                new RecommendationConstraint(RecommendationConstraint.Kind.MEDIA, "MOVIE", "영화", List.of()),
                new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX, "90", "90분 이하", List.of()),
                new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL, "sf", "SF", List.of()));
        var state = com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original, conditions);
        history.complete(user, room, history.prepare(user, room, original), original,
                new ChatResponse("이전 추천 조건", usage, false, List.of(), state));

        // Recorded Luna wire and question, with the H2 fixture ID substituted for ID 1.
        String source = "카탈로그 ID " + content + "과 ID " + content + " 작품";
        String question = source + "을 비교해 줘.";
        String wire = """
                {"composition":{"requests":[{"route":"CLARIFY","reason":"TITLE_BOUNDARY","source":"%s"}],
                "comparison":false,"splitAfter":null},"constraints":[],"presentation":null}
                """.formatted(source);
        doAnswer(call -> ClassifierPlan.parseProvider(wire, call.getArgument(0)))
                .when(client).classify(anyList(), any());

        var turn = service.reply(user, room, question);

        assertEquals("같은 작품을 두 번 지정했어요. 비교할 서로 다른 두 작품의 제목이나 ID를 알려 주세요.",
                turn.messages().get(1).text());
        assertFalse(turn.catalogGrounded());
        assertTrue(turnIds(turn).isEmpty());
        assertEquals(turn.messages(), history.history(user, room, null).messages().subList(2, 4));
        String followup = "같은 조건으로 추천해 줘.";
        var next = history.prepare(user, room, followup);
        assertTrue(next.context().get(3).carriedConditions());
        assertEquals(conditions, next.context().get(3).recommendationConditions());
        assertEquals(conditions, RecommendationCriteria.from(conditions, next.context(), followup,
                ChatPlan.RecommendationMode.CONTINUE).constraints());
        verify(client).classify(anyList(), any());
        verifyNoMoreInteractions(client);
    }

    @Test void ambiguousUnquotedTitleUsesSpecificQuestionAndQuotedAnswerResolvesExactly() {
        long fullId = contents.saveAndFlush(Content.builder().title("없는 작품 XYZ").type("MOVIE").genres("Comedy").overview("긴 이름의 작품").build()).getId();
        extraContents.add(fullId);
        when(client.classify(anyList(), any())).thenAnswer(call -> ClassifierPlan.parseProvider("""
                {"composition":{"requests":[{"route":"CLARIFY","reason":"TITLE_BOUNDARY","source":"없는 작품 XYZ"}],"comparison":false,"splitAfter":null},"constraints":[]}
                """, call.getArgument(0)));
        var clarified = service.reply(user, room, "없는 작품 XYZ의 줄거리 알려줘");
        assertFalse(clarified.catalogGrounded());
        assertEquals(TitleBoundary.QUESTION, clarified.messages().get(1).text());
        assertEquals(List.of(), history.prepare(user, room, "다음 질문").context().get(1).contentIds());
        doAnswer(call -> ClassifierPlan.parseProvider(titleWire("없는 작품 XYZ"), call.getArgument(0)))
                .when(client).classify(anyList(), any());
        var resolved = service.reply(user, room, "정확한 제목은 ‘없는 작품 XYZ’야. 줄거리 알려줘");
        assertTrue(resolved.catalogGrounded());
        assertEquals(List.of(fullId), history.prepare(user, room, "다음 질문").context().get(3).contentIds());
        assertEquals(resolved.messages(), history.history(user, room, null).messages().subList(2, 4));
        verify(client, never()).recommendWithTools(anyList(), any(), any());
    }

    @Test void qualitativeGuidancePersistsWithoutReferencesAndExplicitFactualFollowupUsesOnlySavedRows() {
        long second = contents.saveAndFlush(Content.builder().title("숲의 기록").type("TV").genres("Documentary")
                .overview("숲의 생태를 기록한다").releaseDate(java.time.LocalDate.of(2020, 6, 7)).build()).getId();
        extraContents.add(second);
        when(client.classify(anyList(), any())).thenAnswer(call -> ClassifierPlan.parseProvider("""
                {"composition":{"requests":[{"route":"CLARIFY","reason":"QUALITATIVE_COMPARISON","source":"더 뛰어난 연출"}],"comparison":false,"splitAfter":null},"constraints":[]}
                """, call.getArgument(0)));
        String question = "우주 탐험과 숲의 기록 중 더 뛰어난 연출의 작품은 뭐야?";
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, question)).status());
        verifyNoInteractions(client);
        long reactionsBefore = interactions.count();
        var guidance = service.reply(user, room, question);
        assertFalse(guidance.catalogGrounded());
        assertTrue(guidance.messages().get(1).text().contains("검증된 평가 자료가 없어"));
        assertFalse(guidance.messages().get(1).text().contains("숲의 생태"));
        assertEquals(guidance.messages(), history.history(user, room, null).messages());
        assertEquals(List.of(), history.prepare(user, room, "다음 질문").context().get(1).contentIds());
        doAnswer(call -> ClassifierPlan.parse(comparisonWire(content, second), (List<AiMessage>) call.getArgument(0)))
                .when(client).classify(anyList(), any());
        var compared = service.reply(user, room, "ID " + content + "와 ID " + second + "의 장르와 줄거리를 비교해줘");
        assertTrue(compared.catalogGrounded());
        assertTrue(compared.messages().get(1).text().contains("우주를 탐험하는 이야기"));
        assertTrue(compared.messages().get(1).text().contains("숲의 생태를 기록한다"));
        assertTrue(compared.messages().get(1).text().contains("우열은 판단하지 않아요"));
        assertEquals(compared.messages(), history.history(user, room, null).messages().subList(2, 4));
        assertEquals(List.of(content, second), history.prepare(user, room, "다음 질문").context().get(3).contentIds());
        assertEquals(reactionsBefore, interactions.count());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        verify(client, never()).explain(anyString(), any());
    }

    @Test void forgedQualitativeEvidenceFailsAtomicallyInsteadOfSavingAGuideOrReferences() {
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.CLARIFY, ChatIntent.Media.ANY)), false, List.of(),
                new Clarification(Clarification.Reason.QUALITATIVE_COMPARISON, "이전 턴에만 있는 평가")))
                .when(client).classify(anyList(), any());
        assertEquals("AI_INVALID_RESPONSE", assertThrows(ChatException.class,
                () -> service.reply(user, room, "우주 탐험과 숲의 기록 중 더 뛰어난 연출은?")).code());
        assertTrue(history.history(user, room, null).messages().isEmpty());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        verify(client, never()).explain(anyString(), any());
    }

    @Test void durationClarificationPersistsWithoutReferencesAndEpisodeFollowupUsesKnownRuntimeOnly() {
        long shortTv = contents.saveAndFlush(Content.builder().title("짧은 회차").type("TV").genres("Drama")
                .overview("함께 보내는 일상").episodeRuntimeMinutes(10).build()).getId();
        long longTv = contents.saveAndFlush(Content.builder().title("긴 회차").type("TV").genres("Drama")
                .overview("함께 보내는 일상").episodeRuntimeMinutes(90).build()).getId();
        long unknownTv = contents.saveAndFlush(Content.builder().title("미등록 길이").type("TV").genres("Drama")
                .overview("함께 보내는 일상").build()).getId();
        extraContents.addAll(List.of(shortTv, longTv, unknownTv));
        when(client.classify(anyList(), any())).thenAnswer(call -> ClassifierPlan.parseProvider("""
                {"composition":{"requests":[{"route":"CLARIFY","reason":"TV_DURATION_UNIT","source":"짧게 볼 만한"}],"comparison":false,"splitAfter":null},"constraints":[]}
                """, call.getArgument(0)));
        String question = "짧게 볼 만한 시리즈 있을까?";
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, question)).status());
        verifyNoInteractions(client);
        long before = interactions.count();
        var clarified = service.reply(user, room, question);
        assertFalse(clarified.catalogGrounded());
        assertTrue(clarified.messages().get(1).text().contains("회당 길이가 짧은 시리즈"));
        assertFalse(clarified.messages().get(1).text().contains("제목·카탈로그 ID"));
        assertEquals(List.of(), history.prepare(user, room, "다음 질문").context().get(1).contentIds());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        doAnswer(call -> ClassifierPlan.parseProvider("""
                {"composition":{"requests":[{"route":"RECOMMEND","mode":"CONTINUE","media":"TV","mediaSource":"시리즈"}],"comparison":false,"splitAfter":null},"constraints":[{"kind":"ORDER","value":"SHORTER_EPISODE","source":"회당 길이가 짧은","terms":[]}]}
                """, call.getArgument(0))).when(client).classify(anyList(), any());
        when(client.recommendWithTools(anyList(), any(), any())).thenAnswer(call -> {
            assertEquals(List.of(shortTv), ((CatalogTools) call.getArgument(1)).candidates().stream().map(CatalogCandidate::id).toList());
            return selection(List.of(shortTv), usage);
        });
        var recommended = service.reply(user, room, "회당 길이가 짧은 걸로");
        assertTrue(recommended.catalogGrounded());
        assertTrue(recommended.messages().get(1).text().contains("회당 러닝타임(대표값): 10분"));
        assertEquals(recommended.messages(), history.history(user, room, null).messages().subList(2, 4));
        assertEquals(List.of(shortTv), history.prepare(user, room, "다음 질문").context().get(3).contentIds());
        assertEquals(before, interactions.count());
        verify(client, never()).explain(anyString(), any());
    }

    @Test void forgedDurationReasonFailsAtomicallyAndWholeSeriesTotalStillCannotBeVerified() {
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(
                List.of(new ChatIntent(ChatIntent.Route.CLARIFY, ChatIntent.Media.ANY)), false, List.of(),
                new Clarification(Clarification.Reason.TV_DURATION_UNIT, "이번 질문에 없는 근거")));
        assertEquals("AI_INVALID_RESPONSE", assertThrows(ChatException.class,
                () -> service.reply(user, room, "짧은 시리즈 추천해줘")).code());
        assertEquals(0, history.history(user, room, null).messages().size());
        when(client.classify(anyList(), any())).thenAnswer(call -> ClassifierPlan.parseProvider("""
                {"composition":{"requests":[{"route":"RECOMMEND","mode":"NEW","media":"TV","mediaSource":"시리즈"}],"comparison":false,"splitAfter":null},"constraints":[{"kind":"UNVERIFIABLE","value":"series total","source":"전체 시청 시간이 3시간 이하","terms":[]}]}
                """, call.getArgument(0)));
        var turn = service.reply(user, room, "전체 시청 시간이 3시간 이하인 시리즈 추천해줘");
        assertFalse(turn.catalogGrounded());
        assertTrue(turn.messages().get(1).text().contains("확인하거나 보장할 수 없는 조건"));
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        assertEquals(List.of(), history.prepare(user, room, "다음 질문").context().get(1).contentIds());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
    }

    @Test void politeComparisonUsesBothCatalogRowsAndPersistsOnlyTrustedReferencesAfterOwnershipCheck() {
        var movie = contents.findById(content).orElseThrow();
        movie.setReleaseDate(java.time.LocalDate.of(2015, 3, 4)); contents.saveAndFlush(movie);
        long series = contents.saveAndFlush(Content.builder().title("바다의 기록").type("TV").genres("Documentary")
                .releaseDate(java.time.LocalDate.of(2021, 8, 9)).overview("바다의 생태를 기록한다").build()).getId();
        extraContents.add(series);
        String question = "ID " + content + " 및 ID " + series + "의 공개일과 유형을 대조해 주시겠어요?";
        when(client.classify(anyList(), any())).thenAnswer(call -> ClassifierPlan.parse(
                comparisonWire(content, series), (List<AiMessage>) call.getArgument(0)));
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, question)).status());
        verifyNoInteractions(client);
        var turn = service.reply(user, room, question);
        String answer = turn.messages().get(1).text();
        assertTrue(turn.catalogGrounded());
        assertTrue(answer.contains("우주 탐험 (ID: " + content + ") · 영화 · 공개일: 2015-03-04"));
        assertTrue(answer.contains("바다의 기록 (ID: " + series + ") · 시리즈 · 공개일: 2021-08-09"));
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        assertEquals(List.of(content, series), history.prepare(user, room, "두 번째 작품 설명").context().get(1).contentIds());
        verify(client, times(1)).classify(anyList(), any());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        verify(client, never()).explain(anyString(), any());
    }

    @Test void malformedComparisonAndInventedLocatorSaveNoPartialTurn() {
        String question = "ID " + content + " 및 ID 9223372036854775807의 공개일과 유형을 대조해 주세요";
        String valid = comparisonWire(content, Long.MAX_VALUE);
        for (String invalid : List.of(valid.replace("\"splitAfter\":null", "\"splitAfter\":\"및\""),
                comparisonWire(content, Long.MAX_VALUE - 1))) {
            doAnswer(call -> ClassifierPlan.parse(invalid, (List<AiMessage>) call.getArgument(0)))
                    .when(client).classify(anyList(), any());
            assertEquals("AI_INVALID_RESPONSE", assertThrows(ChatException.class, () -> service.reply(user, room, question)).code());
            assertTrue(history.history(user, room, null).messages().isEmpty());
        }
        doAnswer(call -> ClassifierPlan.parse(valid, (List<AiMessage>) call.getArgument(0)))
                .when(client).classify(anyList(), any());
        var turn = service.reply(user, room, question);
        assertTrue(turn.messages().get(1).text().contains("작품을 먼저 확정"));
        assertFalse(turn.catalogGrounded());
        assertTrue(history.prepare(user, room, "그 작품 설명").context().get(1).contentIds().isEmpty());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
    }

    @Test void winterIntroductionPersistsItsReasonAndOnlySeasonallyGroundedReferences() {
        var winter = contents.saveAndFlush(Content.builder().title("하얀 마을").type("MOVIE").genres("Drama")
                .overview("겨울 마을에서 서로를 돕는 가족").rating(1.0).build()).getId();
        var cozy = contents.saveAndFlush(Content.builder().title("그림 수업").type("TV").genres("Family")
                .overview("편안한 목소리로 그림을 소개한다. 보면 마음이 편하다.").rating(10.0).build()).getId();
        extraContents.addAll(List.of(winter, cozy));
        when(client.classify(anyList(), any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.GREETING, ChatIntent.Media.ANY)));
        service.reply(user, room, "안녕");
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY)), false,
                List.of(new RecommendationConstraint(RecommendationConstraint.Kind.SETTING, "winter", "겨울", List.of("겨울", "크리스마스", "설경", "눈보라")))));
        when(client.recommendWithTools(anyList(), any(), any())).thenAnswer(call -> {
            CatalogTools tools = call.getArgument(1);
            assertEquals(List.of(winter), tools.candidates().stream().map(CatalogCandidate::id).toList());
            return new CatalogSelection(List.of(winter), usage, Map.of(winter, new CatalogRationale(List.of(
                    new CatalogRationale.Evidence(CatalogRationale.Field.OVERVIEW, "겨울 마을")), "겨울 배경을 담아 계절 분위기를 느끼며 볼 후보예요.")));
        });
        var turn = service.reply(user, room, "겨울에 보면 좋을 작품 소개 해줘");
        assertTrue(turn.messages().get(1).text().contains("추천 이유(모델의 해석): 겨울 배경"));
        assertEquals(4, history.history(user, room, null).messages().size());
        assertEquals(List.of(winter), history.prepare(user, room, "왜 골랐어?").context().get(3).contentIds());
        verify(client, times(1)).recommendWithTools(anyList(), any(), any());
        verify(client, never()).justify(anyString(), anyString(), any(), any());
        verify(client, never()).justifyMany(anyString(), anyString(), anyList(), any());
    }

    @Test void recommendationRationaleResolvesPersistedWorkAndFailureSavesNoPartialTurn() {
        when(client.recommendWithTools(anyList(), any(), any())).thenReturn(selection(List.of(content), usage));
        service.reply(user, room, "SF 영화 추천해줘");
        when(client.classify(anyList(), any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE,
                ChatIntent.Media.ANY, null, null, null, 1, 0, null)));
        when(client.justify(eq("SF 영화 추천해줘"), eq("이 영화를 추천한 이유는 뭐야?"), any(), any()))
                .thenAnswer(call -> {
                    assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
                    CatalogCandidate work = call.getArgument(2);
                    assertEquals(content, work.id());
                    return new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES, "Science Fiction")),
                            "요청한 SF 장르와 맞아요.");
                });
        var result = service.reply(user, room, "이 영화를 추천한 이유는 뭐야?");
        assertTrue(result.messages().get(1).text().contains("카탈로그에서 확인한 근거"));
        assertEquals(4, history.history(user, room, null).messages().size());
        assertEquals(List.of(content), history.prepare(user, room, "다시 설명해줘").context().get(3).contentIds());
        doThrow(ChatException.timeout()).when(client).justify(anyString(), anyString(), any(), any());
        assertEquals(504, assertThrows(ChatException.class, () -> service.reply(user, room, "왜 추천했어?")).status());
        assertEquals(4, history.history(user, room, null).messages().size());
        verify(client, never()).explain(anyString(), any());
    }

    @Test void flexibleConditionsPersistAndFollowupReplacesTheTimeLimitWithinTrustedWorks() {
        var first = contents.findById(content).orElseThrow();
        first.setGenres("comedy,drama"); first.setRuntimeMinutes(90); first.setReleaseDate(java.time.LocalDate.of(2015, 1, 1));
        first.setOverview("희망을 찾아가는 유쾌한 친구들"); contents.saveAndFlush(first);
        long second = contents.saveAndFlush(Content.builder().title("두 번째 희망").type("MOVIE").genres("comedy")
                .runtimeMinutes(110).releaseDate(java.time.LocalDate.of(2020, 1, 1)).overview("우정과 희망을 찾아가는 친구들").build()).getId();
        extraContents.add(second);
        var media = new RecommendationConstraint(RecommendationConstraint.Kind.MEDIA, "MOVIE", "영화", List.of());
        var duration = new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX, "120", "두 시간 이내", List.of());
        var exclusion = new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_EXCLUDE, "horror", "공포는 빼고", List.of());
        var mood = new RecommendationConstraint(RecommendationConstraint.Kind.MOOD, "uplifting", "기분 전환", List.of("희망", "유쾌"));
        var initial = List.of(media, duration, exclusion, mood);
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY)), false, initial));
        var reason = new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.OVERVIEW, "희망")), "희망을 찾는 이야기라 기분 전환을 원할 때 고려할 만해요.");
        when(client.recommendWithTools(anyList(), any(), any())).thenReturn(new CatalogSelection(List.of(content, second), usage, Map.of(content, reason, second, reason)));
        var result = service.reply(user, room, "기분 전환할 영화 추천. 두 시간 이내, 공포는 빼고");
        assertTrue(result.messages().get(1).text().contains("러닝타임: 90분"));
        assertTrue(result.messages().get(1).text().contains("모델의 해석"));
        var followup = List.of(media, exclusion, mood, new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX, "90", "90분 이하", List.of()),
                new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE, "ONLY_LAST", "그중", List.of()));
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY)), false, followup));
        when(client.recommendWithTools(anyList(), any(), any())).thenAnswer(call -> {
            assertEquals(List.of(content), ((CatalogTools) call.getArgument(1)).candidates().stream().map(CatalogCandidate::id).toList());
            return new CatalogSelection(List.of(content), usage, Map.of(content, reason));
        });
        service.reply(user, room, "그중 90분 이하로 골라줘");
        assertEquals(4, history.history(user, room, null).messages().size());
        assertEquals(List.of(content), history.prepare(user, room, "왜?").context().get(3).contentIds());
        // Duration changed during generation: reject before saving either message.
        doAnswer(call -> {
            var changed = contents.findById(content).orElseThrow(); changed.setRuntimeMinutes(130); contents.saveAndFlush(changed);
            return new CatalogSelection(List.of(content), usage, Map.of(content, reason));
        }).when(client).recommendWithTools(anyList(), any(), any());
        assertThrows(ChatException.class, () -> service.reply(user, room, "그중 90분 이하로 다시 골라줘"));
        assertEquals(4, history.history(user, room, null).messages().size());
    }

    @Test void shorterFollowupCarriesMoodAndHardConditionsAndChoosesOnlyTheShortestPriorPublicWork() {
        var first = contents.findById(content).orElseThrow();
        first.setGenres("comedy"); first.setRuntimeMinutes(90); first.setOverview("유쾌한 친구들이 희망을 찾는다"); contents.saveAndFlush(first);
        long shorter = contents.saveAndFlush(Content.builder().title("짧은 희망").type("MOVIE").genres("comedy")
                .runtimeMinutes(60).overview("유쾌한 이웃들이 서로 돕는다").build()).getId();
        long outside = contents.saveAndFlush(Content.builder().title("목록 밖의 짧은 희망").type("MOVIE").genres("comedy")
                .runtimeMinutes(30).overview("유쾌한 가족의 이야기").build()).getId();
        extraContents.addAll(List.of(shorter, outside));
        String initial = "우울해서 기분 전환할 영화 추천해줘. 한 시간 반 이하로, 공포는 빼고";
        String originalWire = """
                {"requests":[{"route":"RECOMMEND","mode":"NEW","media":"MOVIE","mediaSource":"영화"}],"comparison":false,"splitAfter":null,
                 "constraints":[{"kind":"MOOD","value":"uplifting","source":"기분 전환","terms":["유쾌"]},
                   {"kind":"MINUTES_MAX","value":"90","source":"한 시간 반 이하","terms":[]},
                   {"kind":"GENRE_EXCLUDE","value":"horror","source":"공포는 빼고","terms":[]}]}
                """;
        String followupWire = originalWire.replace("\"mode\":\"NEW\"", "\"mode\":\"CONTINUE\"").replace("\"constraints\":[", """
                "constraints":[{"kind":"REFERENCE","value":"ONLY_LAST","source":"그중","terms":[]},
                  {"kind":"ORDER","value":"SHORTER_MOVIE","source":"더 짧은","terms":[]},
                """);
        when(client.classify(anyList(), any())).thenAnswer(call -> {
            List<AiMessage> context = call.getArgument(0);
            return ClassifierPlan.parse(context.size() == 1 ? originalWire : followupWire, context);
        });
        var rounds = new java.util.concurrent.atomic.AtomicInteger();
        when(client.recommendWithTools(anyList(), any(), any())).thenAnswer(call -> {
            CatalogTools tools = call.getArgument(1);
            var ids = rounds.getAndIncrement() == 0 ? List.of(content, shorter) : List.of(shorter);
            if (ids.size() == 1) {
                assertEquals(List.of(shorter), tools.candidates().stream().map(CatalogCandidate::id).toList());
                assertTrue(tools.constraints().stream().anyMatch(c -> c.kind() == RecommendationConstraint.Kind.MOOD));
                assertTrue(tools.constraints().stream().anyMatch(c -> c.kind() == RecommendationConstraint.Kind.MINUTES_MAX && c.value().equals("90")));
                assertTrue(tools.constraints().stream().anyMatch(c -> c.kind() == RecommendationConstraint.Kind.GENRE_EXCLUDE && c.value().equals("horror")));
            }
            var reason = new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES, "comedy")), "코미디 장르를 담은 후보예요.");
            var reasons = new HashMap<Long, CatalogRationale>(); ids.forEach(id -> reasons.put(id, reason));
            return new CatalogSelection(ids, usage, reasons);
        });
        service.reply(user, room, initial);
        var turn = service.reply(user, room, "그중 더 짧은 걸로 골라줘");
        assertTrue(turn.catalogGrounded());
        assertTrue(turn.messages().get(1).text().contains("러닝타임: 60분"));
        assertEquals(4, history.history(user, room, null).messages().size());
        assertEquals(List.of(shorter), history.prepare(user, room, "왜 골랐어?").context().get(3).contentIds());
        verify(client, times(2)).recommendWithTools(anyList(), any(), any());
    }

    @Test void greetingThreeRecommendationsAndWhyPersistsOneCompleteGroupWithStableReferences() {
        var first = contents.findById(content).orElseThrow(); first.setGenres("Thriller"); contents.saveAndFlush(first);
        long second = contents.saveAndFlush(Content.builder().title("섬의 실종").type("MOVIE").genres("Thriller").overview("섬의 사건").build()).getId();
        long third = contents.saveAndFlush(Content.builder().title("형사 기록").type("MOVIE").genres("Thriller").overview("범인을 추적").build()).getId();
        extraContents.addAll(List.of(second, third));
        var ids = List.of(content, second, third);
        var reasonPlan = ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE, ChatIntent.Media.ANY, null, null, null, 1, 0, null));
        when(client.classify(anyList(), any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.GREETING, ChatIntent.Media.ANY)),
                ChatPlan.single(new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY)), reasonPlan);
        when(client.recommendWithTools(anyList(), any(), any())).thenReturn(selection(ids, usage));
        when(client.justifyMany(eq("스릴러 추천 해줘"), eq("이 영화를 추천한 이유는 뭐야?"), anyList(), any())).thenAnswer(call -> {
            assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
            List<CatalogCandidate> works = call.getArgument(2);
            assertEquals(ids, works.stream().map(CatalogCandidate::id).toList());
            var result = new HashMap<Long, CatalogRationale>();
            works.forEach(work -> result.put(work.id(), new CatalogRationale(List.of(
                    new CatalogRationale.Evidence(CatalogRationale.Field.GENRES, "Thriller")), "요청한 스릴러 장르에 해당해요.")));
            return result;
        });
        service.reply(user, room, "안녕?");
        service.reply(user, room, "스릴러 추천 해줘");
        var result = service.reply(user, room, "이 영화를 추천한 이유는 뭐야?");
        assertTrue(result.messages().get(1).text().contains("[3] 형사 기록"));
        assertEquals(6, history.history(user, room, null).messages().size());
        assertEquals(ids, history.prepare(user, room, "두 번째 줄거리").context().get(5).contentIds());
        doThrow(ChatException.timeout()).when(client).justifyMany(anyString(), anyString(), anyList(), any());
        assertThrows(ChatException.class, () -> service.reply(user, room, "다시 이유 알려줘"));
        assertEquals(6, history.history(user, room, null).messages().size());
    }

    @Test void hallucinatedOrDeletedIdsNeverSaveIncompleteTurns() {
        when(client.recommendWithTools(anyList(), any(CatalogTools.class), any(TurnBudget.class))).thenReturn(selection(List.of(Long.MAX_VALUE), usage));
        assertEquals(502, assertThrows(ChatException.class, () -> service.reply(user, room, "SF 영화 추천")).status());
        assertTrue(history.history(user, room, null).messages().isEmpty());
        when(client.recommendWithTools(anyList(), any(CatalogTools.class), any(TurnBudget.class))).thenAnswer(call -> {
            contents.deleteById(content);
            return selection(List.of(content), usage);
        });
        assertEquals(502, assertThrows(ChatException.class, () -> service.reply(user, room, "SF 영화 추천")).status());
        assertEquals(0, history.history(user, room, null).room().messageCount());
    }

    @Test void emptyRetrievalSavesAnHonestResponseWithOnlyClassification() {
        var turn = service.reply(user, room, "없는제목xyz 영화 추천");
        assertFalse(turn.catalogGrounded());
        assertEquals(13, turn.usage().totalTokens());
        assertEquals(2, history.history(user, room, null).messages().size());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
    }

    @Test void detailUsesCanonicalDatabaseFactsAndPersistsWithoutRecommendationOrPrivateReads() {
        when(client.classify(anyList(), any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,
                ChatIntent.Media.ANY, "우주 탐험", null, null)));
        var turn = service.reply(user, room, "우주 탐험 줄거리 알려줘");
        assertTrue(turn.catalogGrounded());
        assertTrue(turn.messages().get(1).text().contains("우주 탐험 (ID: " + content + ")"));
        assertTrue(turn.messages().get(1).text().contains("우주를 탐험하는 이야기"));
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        verify(client, never()).explain(anyString(), any());
    }

    @Test void detailAndIndependentRecommendationPersistTogetherWithCanonicalReferenceOrder() {
        String question = "우주 탐험 설명하고 SF 영화 추천해줘";
        var detail = new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, "우주 탐험", null, null,
                null, null, "우주 탐험 설명하고");
        var recommendation = new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY, null, null, null,
                null, null, "SF 영화 추천해줘");
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(detail, recommendation), false));
        when(client.recommendWithTools(anyList(), any(), any())).thenAnswer(call -> {
            List<AiMessage> sent = call.getArgument(0);
            assertEquals("SF 영화 추천해줘", sent.get(sent.size() - 1).text());
            return selection(List.of(content), usage);
        });
        var result = service.reply(user, room, question);
        String text = result.messages().get(1).text();
        assertTrue(text.contains("[1] 현재 카탈로그에 저장된 작품 정보"));
        assertTrue(text.contains("[2] 현재 카탈로그에서 찾은 추천 작품"));
        assertEquals(result.messages(), history.history(user, room, null).messages());
        assertEquals(List.of(content), history.prepare(user, room, "그 영화 설명").context().get(1).contentIds());
        doThrow(ChatException.timeout()).when(client).recommendWithTools(anyList(), any(), any());
        assertEquals(504, assertThrows(ChatException.class, () -> service.reply(user, room, question)).status());
        assertEquals(2, history.history(user, room, null).room().messageCount());
    }

    @Test void publicReferencesSurviveReloadAndDeletedWorksAreRecheckedForFollowups() {
        when(client.classify(anyList(), any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,
                ChatIntent.Media.ANY, "우주 탐험", null, null)));
        service.reply(user, room, "우주 탐험 줄거리");
        var context = history.prepare(user, room, "그 영화 다시 설명해줘").context();
        assertEquals(List.of(content), context.get(1).contentIds());
        when(client.classify(anyList(), any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,
                ChatIntent.Media.ANY, null, null, null, 1, 0, "그 영화 다시 설명해줘")));
        var second = service.reply(user, room, "그 영화 다시 설명해줘");
        assertTrue(second.messages().get(1).text().contains("우주를 탐험하는 이야기"));
        assertEquals(4, history.history(user, room, null).messages().size());
        contents.deleteById(content);
        var deleted = service.reply(user, room, "그 영화 다시 설명해줘");
        assertFalse(deleted.catalogGrounded());
        assertTrue(deleted.messages().get(1).text().contains("찾지 못했어요"));
        assertTrue(history.prepare(user, room, "설명").context().get(5).contentIds().isEmpty());
        // Restore only for the existing shared cleanup.
        content = contents.saveAndFlush(Content.builder().title("cleanup").type("MOVIE").build()).getId();
    }

    @Test void publicRecommendationCompoundResetSurvivesHistoryAndRejectsOlderFilterResurrection() {
        var genre=seedCompoundGenreState();String first="ID "+content+" 상세",second=" 조건 모두 풀고 추천해줘",question=first+second;
        publicRecommendationCompoundPlan(false,"RESET",List.of(),first,second);
        when(client.recommendWithTools(anyList(),any(),any())).thenReturn(selection(List.of(),usage));
        var turn=service.reply(user,room,question);assertEquals(List.of(content),turnIds(turn));
        String next="같은 조건으로 더";var snapshot=history.prepare(user,room,next);int last=snapshot.context().size()-2;
        assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());assertFalse(snapshot.context().get(last).carriedConditions());
        assertEquals(List.of(content),snapshot.context().get(last).contentIds());assertEquals(question,snapshot.provenance().get(last).request());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre));var before=history.history(user,room,null).messages();
        assertThrows(ChatException.class,()->service.reply(user,room,next));assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of());selectVisibleCandidates();assertEquals(List.of(content),turnIds(service.reply(user,room,next)));
    }

    @Test void publicPersonalizedCompoundKeepsVerifiedOrderButNotPrivateBasisOrOlderPreferenceSources() {
        String original="90분 이하 코미디 추천";var comedy=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("이전 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(comedy))));
        long fresh=openChoiceWork("새로운 SF 작품","MOVIE","Science Fiction",85);
        var marked=interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow())
                .content(contents.findById(content).orElseThrow()).eventType(InteractionType.LIKE).createdAt(java.time.LocalDateTime.now()).build());interactionIds.add(marked.getId());long count=interactions.count();
        var sf=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());String first="ID "+content+" 상세",second=" SF 취향으로 추천",question=first+second;
        publicRecommendationCompoundPlan(true,"NEW",List.of(sf),first,second);
        var turn=service.reply(user,room,question);assertEquals(List.of(content,fresh),turnIds(turn));assertTrue(turn.catalogGrounded());
        String next="같은 조건으로 더";var snapshot=history.prepare(user,room,next);int last=snapshot.context().size()-2;var state=snapshot.provenance().get(last);
        assertNotNull(state);assertTrue(state.publicConditionBoundary());assertFalse(state.carriedConditions());assertTrue(state.works().isEmpty());assertNull(state.positiveHistory());assertEquals(question,state.request());
        assertEquals(List.of(sf),state.conditions());assertEquals(List.of(content,fresh),snapshot.context().get(last).contentIds());
        assertFalse(state.encode().contains("score"));assertFalse(state.encode().contains("Science Fiction"));assertFalse(snapshot.context().get(last).text().contains("[취향"));
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(comedy),snapshot.context(),next,ChatPlan.RecommendationMode.CONTINUE));
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(sf,duration),snapshot.context(),next,ChatPlan.RecommendationMode.CONTINUE));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,2,null))).when(client).classify(anyList(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {service.reply(user,room,"두 번째 추천 이유는?");assertEquals(0,logs.summaries().get(0).retrievals());}
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,2,2,null))).when(client).classify(anyList(),any());
        assertEquals(List.of(fresh),turnIds(service.reply(user,room,"앞 복합 답변 두 번째 상세")));
        var only=new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE,"ONLY_LAST","그중",List.of());
        openChoicePlan("CONTINUE","ANY",null,List.of(sf,only));selectVisibleCandidates();assertEquals(List.of(fresh),turnIds(service.reply(user,room,"그중 같은 조건으로 추천")));
        assertEquals(count,interactions.count());assertEquals(4,history.history(user,room,null).messages().size()/2-1);
    }

    @Test void publicRecommendationCompoundFailureCancellationAndChangedDetailAreAtomicAndOwnerScoped() {
        seedCompoundGenreState();String first="ID "+content+" 상세",second=" SF 추천",question=first+second;
        var sf=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());publicRecommendationCompoundPlan(false,"NEW",List.of(sf),first,second);
        var before=history.history(user,room,null).messages();doThrow(ChatException.timeout()).when(client).recommendWithTools(anyList(),any(),any());
        assertEquals(504,assertThrows(ChatException.class,()->service.reply(user,room,question)).status());assertEquals(before,history.history(user,room,null).messages());
        doReturn(selection(List.of(content),usage)).when(client).recommendWithTools(anyList(),any(),any());
        var prepared=service.prepare(user,room,question);var control=new ChatTurnControl(()->{throw new java.util.concurrent.CancellationException();});
        assertThrows(java.util.concurrent.CancellationException.class,()->service.replyPrepared(user,room,prepared,control));assertEquals(before,history.history(user,room,null).messages());
        doAnswer(call->{var work=contents.findById(content).orElseThrow();work.setOverview("생성 도중 바뀐 상세");contents.saveAndFlush(work);return selection(List.of(content),usage);}).when(client).recommendWithTools(anyList(),any(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,question));assertEquals(before,history.history(user,room,null).messages());clearInvocations(client);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,question)).status());verifyNoInteractions(client);
        doReturn(selection(List.of(content),usage)).when(client).recommendWithTools(anyList(),any(),any());long isolated=history.create(user).id();try {
            assertEquals(List.of(content),turnIds(service.reply(user,isolated,question)));var snapshot=history.prepare(user,isolated,"이어서");
            assertEquals(List.of(sf),snapshot.context().get(1).recommendationConditions());assertTrue(snapshot.provenance().get(1).publicConditionBoundary());
        } finally {history.delete(user,isolated);}
        assertEquals(before,history.history(user,room,null).messages());
    }

    @Test void publicConditionBoundaryCannotLoadAgainstADifferentOwningUserQuestion() {
        String question="실제 저장된 질문";
        history.complete(user,room,history.prepare(user,room,question),question,new ChatResponse("검증용 잘못 묶인 상태",usage,true,List.of(content),
                com.example.recommend.chat.domain.RecommendationProvenance.publicConditionState("다른 질문",List.of())));
        assertThrows(ChatException.class,()->history.prepare(user,room,"다음 질문"));
        assertEquals(404,assertThrows(ChatException.class,()->history.prepare(Long.MAX_VALUE,room,"다음 질문")).status());verifyNoInteractions(client);
    }

    private void publicRecommendationCompoundPlan(boolean personalized,String mode,List<RecommendationConstraint> conditions,String first,String second) {
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);
            return new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,content,null,null,null,first),
                    new ChatIntent(personalized?ChatIntent.Route.PERSONALIZED:ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY,null,null,null,null,null,second)),
                    false,conditions,null,ChatPlan.RecommendationMode.valueOf(mode));
        }).when(client).classify(anyList(),any(TurnBudget.class));
    }

    private void privateCompoundPlan(ChatIntent.Route listRoute,boolean personalized,String mode,List<RecommendationConstraint> conditions,String first,String second) {
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);
            return new ChatPlan(List.of(new ChatIntent(listRoute,ChatIntent.Media.ANY,null,null,null,null,null,first),
                    new ChatIntent(personalized?ChatIntent.Route.PERSONALIZED:ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY,null,null,null,null,null,second)),
                    false,conditions,null,ChatPlan.RecommendationMode.valueOf(mode));
        }).when(client).classify(anyList(),any(TurnBudget.class));
    }
    private RecommendationConstraint seedCompoundGenreState() {
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());String question="코미디 추천";
        history.complete(user,room,history.prepare(user,room,question),question,new ChatResponse("이전 조건 상태",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(question,List.of(genre))));return genre;
    }

    @Test void revisedProviderWireCompletesBookmarkResetAndDoesNotRestoreTheOldGenreOnFollowup() {
        var oldGenre = seedCompoundGenreState();
        long saved = openChoiceWork("합성 비공개 찜", "MOVIE", "Comedy", 120);
        var bookmark = interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow())
                .content(contents.findById(saved).orElseThrow()).eventType(InteractionType.BOOKMARK)
                .createdAt(java.time.LocalDateTime.now()).build());
        interactionIds.add(bookmark.getId());
        String question = "내 찜 목록을 보여 줘. 그리고 이전 추천 조건을 모두 풀고 아무거나 추천해 주세요.";
        String recorded = """
                {"composition":{"requests":[{"route":"LIST_BOOKMARK","media":"ANY"},
                {"route":"RECOMMEND","mode":"RESET","media":"ANY","mediaSource":null}],"comparison":false,"splitAfter":"보여"},
                "constraints":[],"presentation":{"focus":"FULL","count":3,"source":"아무거나 추천해 주세요","spoilerFree":false,"brief":false}}
                """;
        String fixed = """
                {"composition":{"requests":[{"route":"LIST_BOOKMARK","media":"ANY"},
                {"route":"RECOMMEND","mode":"RESET","media":"ANY","mediaSource":null}],"comparison":false,"splitAfter":"보여",
                "presentation":null},"constraints":[]}
                """;
        var initial = history.prepare(user, room, question);
        assertThrows(ChatException.class, () -> ClassifierPlan.parseProvider(recorded, initial.context()));
        doAnswer(call -> {
            ((TurnBudget) call.getArgument(1)).consume(usage);
            return ClassifierPlan.parseProvider(fixed, call.getArgument(0));
        }).when(client).classify(anyList(), any(TurnBudget.class));
        doReturn(selection(List.of(content), usage)).when(client).recommendWithTools(anyList(), any(), any());

        var turn = service.reply(user, room, question);

        assertTrue(turnIds(turn).isEmpty());
        assertTrue(turn.messages().get(1).text().contains("합성 비공개 찜"));
        assertTrue(turn.messages().get(1).text().contains("우주 탐험"));
        String next = "그대로 한 편만 더 추천해 줘.";
        var snapshot = history.prepare(user, room, next);
        int last = snapshot.context().size() - 2;
        assertEquals(List.of(), snapshot.context().get(last).recommendationConditions());
        assertTrue(snapshot.provenance().get(last).conditionOnly());
        assertFalse(snapshot.provenance().get(last).carriedConditions());
        assertTrue(snapshot.context().get(last).contentIds().isEmpty());
        assertFalse(snapshot.context().get(last).text().contains("합성 비공개 찜"));
        openChoicePlan("CONTINUE", "ANY", null, List.of(oldGenre));
        var before = history.history(user, room, null).messages();
        assertThrows(ChatException.class, () -> service.reply(user, room, next));
        assertEquals(before, history.history(user, room, null).messages());
        openChoicePlan("CONTINUE", "ANY", null, List.of());
        assertEquals(List.of(content), turnIds(service.reply(user, room, next)));
        verify(client, times(2)).recommendWithTools(anyList(), any(), any());
    }

    @Test void privateCompoundResetWithNoSelectionKeepsEmptyStateAndRejectsOldGenreResurrection() {
        var genre=seedCompoundGenreState();var marked=interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow())
                .content(contents.findById(content).orElseThrow()).eventType(InteractionType.BOOKMARK).createdAt(java.time.LocalDateTime.now()).build());interactionIds.add(marked.getId());long count=interactions.count();
        String first="내 찜 목록 보여주고",second=" 조건 모두 풀고 추천해줘",question=first+second;
        privateCompoundPlan(ChatIntent.Route.LIST_BOOKMARK,false,"RESET",List.of(),first,second);when(client.recommendWithTools(anyList(),any(),any())).thenReturn(selection(List.of(),usage));
        var turn=service.reply(user,room,question);assertTrue(turnIds(turn).isEmpty());assertTrue(turn.messages().get(1).text().contains("우주 탐험"));
        var snapshot=history.prepare(user,room,"같은 조건으로 더");int last=snapshot.context().size()-2;var state=snapshot.provenance().get(last);
        assertNotNull(state);assertTrue(state.conditionOnly());assertEquals(question,state.request());assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());
        assertTrue(snapshot.context().get(last).contentIds().isEmpty());assertTrue(snapshot.context().get(last).externalReferences().isEmpty());assertFalse(snapshot.context().get(last).text().contains("우주 탐험"));
        openChoicePlan("CONTINUE","ANY",null,List.of(genre));var before=history.history(user,room,null).messages();assertThrows(ChatException.class,()->service.reply(user,room,"같은 조건으로 더"));
        assertEquals(before,history.history(user,room,null).messages());assertEquals(count,interactions.count());verify(client,times(1)).recommendWithTools(anyList(),any(),any());
    }
    @Test void privateCompoundCatalogMissKeepsNewFiltersForTheNextOrdinaryRecommendation() {
        var genre=seedCompoundGenreState();var year=new RecommendationConstraint(RecommendationConstraint.Kind.YEAR_MIN,"2200","2200년 이후",List.of());
        String first="내 찜 목록 보여주고",second=" 코미디 조건은 풀고 2200년 이후 작품 추천해줘";
        privateCompoundPlan(ChatIntent.Route.LIST_BOOKMARK,false,"CONTINUE",List.of(year),first,second);var turn=service.reply(user,room,first+second);assertTrue(turnIds(turn).isEmpty());
        var snapshot=history.prepare(user,room,"그대로 더");assertEquals(List.of(year),snapshot.context().get(snapshot.context().size()-2).recommendationConditions());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre,year));var before=history.history(user,room,null).messages();assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더"));assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of(year));assertTrue(turnIds(service.reply(user,room,"그대로 더" )).isEmpty());
        verify(client,never()).recommendWithTools(anyList(),any(),any());
    }
    @Test void privatePersonalizedCompoundStripsWorkScoresAndReactionBodyButPreservesUserConditions() {
        long fresh=openChoiceWork("새로운 SF 작품","MOVIE","Science Fiction",85);
        var marked=interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow())
                .content(contents.findById(content).orElseThrow()).eventType(InteractionType.LIKE).createdAt(java.time.LocalDateTime.now()).build());interactionIds.add(marked.getId());long count=interactions.count();
        var sf=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());String first="내 좋아요 목록 보여주고",second=" SF 취향으로 추천해줘";
        privateCompoundPlan(ChatIntent.Route.LIST_LIKE,true,"NEW",List.of(sf),first,second);var turn=service.reply(user,room,first+second);
        assertTrue(turnIds(turn).isEmpty());assertTrue(turn.messages().get(1).text().contains("새로운 SF 작품"));
        var snapshot=history.prepare(user,room,"같은 조건으로 더");var state=snapshot.provenance().get(1);assertNotNull(state);assertTrue(state.conditionOnly());assertNull(state.positiveHistory());assertTrue(state.works().isEmpty());assertEquals(List.of(sf),state.conditions());
        var model=snapshot.context().get(1);assertFalse(model.text().contains("우주 탐험"));assertFalse(model.text().contains("새로운 SF 작품"));assertTrue(model.contentIds().isEmpty());assertTrue(model.externalReferences().isEmpty());
        assertTrue(turn.messages().get(1).text().contains("(ID: "+fresh+")"));assertEquals(count,interactions.count());verify(client,never()).recommendWithTools(anyList(),any(),any());
    }
    @Test void cancelledPrivateCompoundCommitsNeitherNewConditionsNorMessagesAndStaysOwnerScoped() {
        var genre=seedCompoundGenreState();var before=history.history(user,room,null).messages();String first="내 찜 목록 보여주고",second=" 조건 모두 풀고 추천해줘";
        privateCompoundPlan(ChatIntent.Route.LIST_BOOKMARK,false,"RESET",List.of(),first,second);when(client.recommendWithTools(anyList(),any(),any())).thenThrow(new java.util.concurrent.CancellationException("synthetic"));
        assertThrows(java.util.concurrent.CancellationException.class,()->service.reply(user,room,first+second));assertEquals(before,history.history(user,room,null).messages());
        var snapshot=history.prepare(user,room,"그대로 더");assertEquals(List.of(genre),snapshot.context().get(snapshot.context().size()-2).recommendationConditions());
        clearInvocations(client);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,first+second)).status());verifyNoInteractions(client);
        long isolated=history.create(user).id();try{var empty=history.prepare(user,isolated,"그대로 더");assertEquals(1,empty.context().size());assertTrue(empty.provenance().isEmpty());}finally{history.delete(user,isolated);}
    }
    @Test void compoundListIsPrivateInFutureContextAndSecondFailureSavesNeitherAnswer() {
        var question = "내 찜 목록 보여주고 누아르 설명해줘";
        var list = new ChatIntent(ChatIntent.Route.LIST_BOOKMARK, ChatIntent.Media.ANY, null, null, null, null, null, "내 찜 목록 보여주고");
        var explanation = new ChatIntent(ChatIntent.Route.EXPLAIN, ChatIntent.Media.ANY, null, null, null, null, null, "누아르 설명해줘");
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(list, explanation), false));
        when(client.explain(eq("누아르 설명해줘"), any())).thenThrow(ChatException.timeout());
        assertEquals(504, assertThrows(ChatException.class, () -> service.reply(user, room, question)).status());
        assertEquals(0, history.history(user, room, null).room().messageCount());
        when(client.explain(eq("누아르 설명해줘"), any())).thenReturn(new ChatResponse("일반 설명 답변", usage, false));
        var result = service.reply(user, room, question);
        assertEquals(2, result.messages().size());
        assertTrue(result.messages().get(1).text().contains("일반 설명 답변"));
        var next = history.prepare(user, room, "안녕").context();
        assertFalse(next.get(1).text().contains("일반 설명 답변"));
        assertTrue(next.get(1).contentIds().isEmpty());
        clearInvocations(client);
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, question)).status());
        verifyNoInteractions(client);
    }

    @Test void auditCompoundFromCompactWirePlanPersistsAtomicallyAndRejectsAlteredBoundary() {
        String question = "내 찜 목록을 보여줘. 그리고 내 취향으로 새 영화 추천해줘";
        String wire = """
                {"requests":[{"route":"LIST_BOOKMARK","media":"ANY"},{"route":"PERSONALIZED","media":"MOVIE","mediaSource":"영화"}],
                 "comparison":false,"splitAfter":"보여줘.",
                 "constraints":[]}
                """;
        when(client.classify(anyList(), any())).thenAnswer(c -> ClassifierPlan.parse(wire.replace("보여줘.", "보여줘.."), question));
        assertEquals(502, assertThrows(ChatException.class, () -> service.reply(user, room, question)).status());
        assertEquals(0, history.history(user, room, null).room().messageCount());
        doAnswer(c -> ClassifierPlan.parse(wire, question)).when(client).classify(anyList(), any());
        var turn = service.reply(user, room, question);
        assertEquals(2, turn.messages().size());
        assertTrue(turn.messages().get(1).text().contains("[2]"));
        assertTrue(turn.messages().get(1).text().contains("우주 탐험"));
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        assertTrue(history.prepare(user, room, "안녕").context().get(1).contentIds().isEmpty());
        when(client.classify(anyList(), any())).thenAnswer(c -> ClassifierPlan.parse(wire.replace("보여줘.", "보여줘.."), question));
        assertEquals(502, assertThrows(ChatException.class, () -> service.reply(user, room, question)).status());
        assertEquals(2, history.history(user, room, null).room().messageCount());
    }

    @Test void movieListAndPersonalTvRecommendationKeepDifferentMediaFiltersThroughSqlAndStorage() {
        long tv = contents.saveAndFlush(Content.builder().title("별빛 시리즈").type("TV").genres("drama")
                .overview("별빛 아래 가족의 이야기").build()).getId();
        extraContents.add(tv);
        String question = "내 영화 찜 목록 보여주고 내 취향으로 시리즈 추천해줘";
        String wire = """
                {"requests":[{"route":"LIST_BOOKMARK","media":"MOVIE"},
                 {"route":"PERSONALIZED","media":"TV","mediaSource":"시리즈"}],
                 "comparison":false,"splitAfter":"보여주고","constraints":[]}
                """;
        when(client.classify(anyList(), any())).thenAnswer(c -> ClassifierPlan.parse(wire, question));
        var turn = service.reply(user, room, question);
        String recommendation = turn.messages().get(1).text().split("\\[2\\]", 2)[1];
        assertTrue(recommendation.contains("별빛 시리즈 (ID: " + tv + ")"));
        assertFalse(recommendation.contains("우주 탐험 (ID: " + content + ")"));
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        assertTrue(history.prepare(user, room, "다음 질문").context().get(1).contentIds().isEmpty());
    }

    private void comparisonPlan(long first,long second) {
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);List<AiMessage> context=call.getArgument(0);String q=context.get(context.size()-1).text();
            return new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,first,null,null,null,q),new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,second,null,null,null,q)),true);
        }).when(client).classify(anyList(),any(TurnBudget.class));
    }

    @Test void sixCompletedCatalogComparisonsKeepFiltersAndPublicOrderAfterTheOriginalTurnLeavesTheWindow() {
        long second=openChoiceWork("공개 비교","MOVIE","Science Fiction",85);String original="SF 추천";
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        var basis=new com.example.recommend.chat.domain.RecommendationProvenance(original,true,List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(content,7,List.of("PRIVATE_GENRE"))),List.of(genre));
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("기존 추천",usage,true,List.of(content),basis));
        long count=interactions.count();comparisonPlan(content,second);String question="ID "+content+"와 ID "+second+" 비교";
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            for(int i=0;i<6;i++) {
                var turn=service.reply(user,room,question);assertTrue(turn.catalogGrounded());assertEquals(List.of(content,second),turnIds(turn));assertEquals(13,turn.usage().totalTokens());assertEquals(2,logs.summaries().get(i).retrievals());
            }
        }
        String next="같은 조건으로 추천";var snapshot=history.prepare(user,room,next);int last=snapshot.context().size()-2;
        assertEquals(13,snapshot.context().size());assertFalse(snapshot.context().stream().filter(m->m.role()==AiMessage.Role.USER).anyMatch(m->m.text().contains("SF")));
        for(var message:snapshot.context())if(message.role()==AiMessage.Role.ASSISTANT) {
            assertEquals(List.of(genre),message.recommendationConditions());assertTrue(message.carriedConditions());assertEquals(List.of(content,second),message.contentIds());assertTrue(message.externalReferences().isEmpty());
        }
        assertTrue(snapshot.provenance().get(last).works().isEmpty());assertFalse(snapshot.provenance().get(last).encode().contains("PRIVATE_GENRE"));
        assertEquals(List.of(genre),RecommendationCriteria.from(List.of(genre),snapshot.context(),next,ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),snapshot.context(),next,ChatPlan.RecommendationMode.NEW));
        var before=history.history(user,room,null).messages();assertEquals(count,interactions.count());assertEquals(429,assertThrows(ChatException.class,()->service.reply(user,room,question)).status());assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(6)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void privateListAndExplanationCarryLatestResetWhileEntireAnswerAndReactionFactsStayOutOfProviderHistory() {
        var work=contents.findById(content).orElseThrow();work.setTitle("PRIVATE_BOOKMARK");contents.saveAndFlush(work);
        var saved=interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow()).content(work).eventType(InteractionType.BOOKMARK).createdAt(java.time.LocalDateTime.now()).build());interactionIds.add(saved.getId());long count=interactions.count();
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            String q=filters.isEmpty()?"조건 모두 해제":"SF 추천";history.complete(user,room,history.prepare(user,room,q),q,new ChatResponse("검증 조건",usage,false,List.of(),com.example.recommend.chat.domain.RecommendationProvenance.conditionState(q,filters)));
        }
        String first="내 찜 목록 보여줘.",second=" 누아르란?",question=first+second;
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);return new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.LIST_BOOKMARK,ChatIntent.Media.ANY,null,null,null,null,null,first),new ChatIntent(ChatIntent.Route.EXPLAIN,ChatIntent.Media.ANY,null,null,null,null,null,second)),false);}).when(client).classify(anyList(),any(TurnBudget.class));
        doAnswer(call->{assertFalse(TransactionSynchronizationManager.isActualTransactionActive());List<AiMessage> context=call.getArgument(0);assertFalse(context.stream().anyMatch(m->m.text().contains("PRIVATE_BOOKMARK")));((TurnBudget)call.getArgument(1)).consume(usage);return new ChatResponse("일반 설명 본문",usage,false);}).when(client).explainWithContext(anyList(),any(TurnBudget.class));
        var turn=service.reply(user,room,question);assertTrue(turn.messages().get(1).text().contains("PRIVATE_BOOKMARK"));assertTrue(turn.messages().get(1).text().contains("일반 설명 본문"));assertTrue(turnIds(turn).isEmpty());assertEquals(26,turn.usage().totalTokens());
        var snapshot=history.prepare(user,room,"그대로 더");int last=snapshot.context().size()-2;
        assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).carriedConditions());assertEquals(question,snapshot.provenance().get(last).request());
        assertFalse(snapshot.context().get(last).text().contains("PRIVATE_BOOKMARK"));assertFalse(snapshot.context().get(last).text().contains("일반 설명 본문"));assertTrue(snapshot.context().get(last).contentIds().isEmpty());assertTrue(snapshot.context().get(last).externalReferences().isEmpty());assertNull(snapshot.provenance().get(last).positiveHistory());
        assertEquals(turn.messages().get(1).text(),history.history(user,room,null).messages().get(5).text());
        var before=history.history(user,room,null).messages();openChoicePlan("CONTINUE","ANY",null,List.of(genre));assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더 추천"));assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of());selectVisibleCandidates();assertEquals(List.of(content),turnIds(service.reply(user,room,"그대로 더 추천")));
        assertEquals(count,interactions.count());assertEquals(InteractionType.BOOKMARK,interactions.findById(saved.getId()).orElseThrow().getEventType());
        verify(client,times(3)).classify(anyList(),any());verify(client).explainWithContext(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void comparisonCarryKeepsNewPreferenceSourcesForOnlyLastRecommendationWithinActualPublicIds() {
        long wanted=openChoiceWork("짧은 비교 작품","MOVIE","Science Fiction",85);String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        dialoguePlan("PREFERENCE","GENERAL");service.reply(user,room,"90분 이하가 좋아");comparisonPlan(content,wanted);
        assertEquals(List.of(content,wanted),turnIds(service.reply(user,room,"ID "+content+"와 ID "+wanted+" 비교")));
        var snapshot=history.prepare(user,room,"그중 추천");assertEquals(List.of(genre),snapshot.context().get(5).recommendationConditions());assertTrue(snapshot.context().get(5).carriedConditions());
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());var only=new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE,"ONLY_LAST","그중",List.of());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre,duration,only));selectVisibleCandidates();assertEquals(List.of(wanted),turnIds(service.reply(user,room,"그중 같은 취향으로 추천")));
        verify(client,times(3)).classify(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void readOnlyCompoundFailureCancellationAndChangedDetailNeverSavePartialStateOrBypassOwnerAndRoomIsolation() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        String first="ID "+content+" 상세",second=" 누아르란?",question=first+second;
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);return new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,content,null,null,null,first),new ChatIntent(ChatIntent.Route.EXPLAIN,ChatIntent.Media.ANY,null,null,null,null,null,second)),false);}).when(client).classify(anyList(),any(TurnBudget.class));
        var before=history.history(user,room,null).messages();doThrow(ChatException.timeout()).when(client).explainWithContext(anyList(),any());
        assertEquals(504,assertThrows(ChatException.class,()->service.reply(user,room,question)).status());assertEquals(before,history.history(user,room,null).messages());
        doReturn(new ChatResponse("일반 설명",usage,false)).when(client).explainWithContext(anyList(),any());
        var control=new ChatTurnControl(()->{throw new java.util.concurrent.CancellationException();});var prepared=service.prepare(user,room,question);
        try(var logs=new ChatDiagnosticsTest.Recording()) {assertThrows(java.util.concurrent.CancellationException.class,()->service.replyPrepared(user,room,prepared,control));assertEquals(2,logs.summaries().get(0).retrievals());}
        assertEquals(before,history.history(user,room,null).messages());
        doAnswer(call->{var work=contents.findById(content).orElseThrow();work.setOverview("생성 도중 변경된 줄거리");contents.saveAndFlush(work);return new ChatResponse("일반 설명",usage,false);}).when(client).explainWithContext(anyList(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,question));assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(3)).classify(anyList(),any());verify(client,times(3)).explainWithContext(anyList(),any());verifyNoMoreInteractions(client);clearInvocations(client);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,question)).status());verifyNoInteractions(client);
        doReturn(new ChatResponse("일반 설명",usage,false)).when(client).explainWithContext(anyList(),any());
        doReturn(new ChatResponse("일반 설명",usage,false)).when(client).explain(anyString(),any());long isolated=history.create(user).id();try {
            assertEquals(List.of(content),turnIds(service.reply(user,isolated,question)));var snapshot=history.prepare(user,isolated,"이어서");assertTrue(snapshot.provenance().isEmpty());assertNull(snapshot.context().get(1).recommendationConditions());
        } finally {history.delete(user,isolated);}
        assertEquals(before,history.history(user,room,null).messages());verify(client).classify(anyList(),any());verify(client).explain(anyString(),any());verifyNoMoreInteractions(client);
    }

    @Test void sixBlockedCompoundsKeepFiltersAndCandidateOrderAfterTheOriginalTurnLeavesTheWindow() {
        var ids = new ArrayList<Long>();
        for (int i = 0; i < 6; i++) ids.add(openChoiceWork("합성 동명", "MOVIE", "Science Fiction", 85 + i));
        var genre = new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL, "sf", "SF", List.of());
        String original = "SF 추천";
        history.complete(user, room, history.prepare(user, room, original), original, new ChatResponse("검증 조건", usage,
                false, List.of(), com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original, List.of(genre))));

        String first = "\"합성 동명\" 상세", second = " 조건 모두 풀고 추천", question = first + second;
        var detail = new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, "합성 동명", null, null, null, null, first);
        var recommend = new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY, null, null, null, null, null, second);
        doAnswer(call -> {
            ((TurnBudget) call.getArgument(1)).consume(usage);
            return new ChatPlan(List.of(detail, recommend), false, List.of(), null, ChatPlan.RecommendationMode.RESET);
        }).when(client).classify(anyList(), any(TurnBudget.class));
        try (var logs = new ChatDiagnosticsTest.Recording()) {
            for (int i = 0; i < 6; i++) {
                var turn = service.reply(user, room, question);
                assertTrue(turn.catalogGrounded());
                assertEquals(ids.subList(0, 5), turnIds(turn));
                assertTrue(turn.messages().get(1).text().contains("작품을 먼저 확정한 뒤"));
                assertEquals(13, turn.usage().totalTokens());
                assertEquals(1, logs.summaries().get(i).retrievals());
            }
        }

        String next = "같은 조건으로 추천";
        var snapshot = history.prepare(user, room, next);
        assertEquals(13, snapshot.context().size());
        assertFalse(snapshot.context().stream().anyMatch(message -> message.text().equals(original)));
        assertEquals(List.of(genre), RecommendationCriteria.from(List.of(genre), snapshot.context(), next,
                ChatPlan.RecommendationMode.CONTINUE).constraints());
        for (var entry : snapshot.provenance().entrySet()) {
            var carried = entry.getValue();
            assertTrue(carried.carriedConditions());
            assertTrue(carried.conditionOnly());
            assertEquals(question, carried.request());
            assertEquals(List.of(genre), carried.conditions());
            assertEquals(ids.subList(0, 5), snapshot.context().get(entry.getKey()).contentIds());
        }
        assertEquals(6, snapshot.provenance().size());
        verify(client, times(6)).classify(anyList(), any());
        verifyNoMoreInteractions(client);
    }

    @Test void blockedCompoundKeepsLatestResetAndDoesNotApplyThePendingNewFilter() {
        var oldGenre = seedCompoundGenreState();
        String reset = "조건 초기화";
        history.complete(user, room, history.prepare(user, room, reset), reset, new ChatResponse("조건을 초기화했어요", usage,
                false, List.of(), com.example.recommend.chat.domain.RecommendationProvenance.conditionState(reset, List.of())));
        String first = "ID " + Long.MAX_VALUE + " 상세", second = " SF 추천", question = first + second;
        var genre = new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL, "sf", "SF", List.of());
        var detail = new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, null, Long.MAX_VALUE, null, null, null, first);
        var recommend = new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY, null, null, null, null, null, second);
        doReturn(new ChatPlan(List.of(detail, recommend), false, List.of(genre), null, ChatPlan.RecommendationMode.NEW))
                .when(client).classify(anyList(), any());
        var initial = history.history(user, room, null).messages();
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, question)).status());
        verifyNoInteractions(client);
        var prepared = service.prepare(user, room, question);
        var cancel = new ChatTurnControl(() -> { throw new java.util.concurrent.CancellationException(); });
        assertThrows(java.util.concurrent.CancellationException.class, () -> service.replyPrepared(user, room, prepared, cancel));
        assertEquals(initial, history.history(user, room, null).messages());
        var blocked = service.reply(user, room, question);
        assertFalse(blocked.catalogGrounded());
        assertTrue(turnIds(blocked).isEmpty());
        assertTrue(blocked.messages().get(1).text().contains("작품을 먼저 확정한 뒤"));

        String next = "같은 조건으로 더";
        var snapshot = history.prepare(user, room, next);
        int last = snapshot.context().size() - 2;
        assertEquals(List.of(), snapshot.context().get(last).recommendationConditions());
        assertTrue(snapshot.provenance().get(last).carriedConditions());
        assertEquals(question, snapshot.provenance().get(last).request());
        verify(client, times(2)).classify(anyList(), any());
        verifyNoMoreInteractions(client);
        var before = history.history(user, room, null).messages();
        openChoicePlan("CONTINUE", "ANY", null, List.of(oldGenre));
        assertThrows(ChatException.class, () -> service.reply(user, room, next));
        assertEquals(before, history.history(user, room, null).messages());
        openChoicePlan("CONTINUE", "ANY", null, List.of());
        selectVisibleCandidates();
        assertEquals(List.of(content), turnIds(service.reply(user, room, next)));
    }

    @Test void sixAmbiguousCatalogLookupsKeepFiltersAndOnlyFiveOrderedSlotsAfterTheOriginalTurnLeavesTheWindow() {
        var ids=new ArrayList<Long>();for(int i=0;i<6;i++)ids.add(openChoiceWork("합성 동명","MOVIE","Science Fiction",85+i));
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        long count=interactions.count();doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);return ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"합성 동명",null,null));
        }).when(client).classify(anyList(),any(TurnBudget.class));
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            for(int i=0;i<6;i++) {
                var turn=service.reply(user,room,"\"합성 동명\" 상세");assertTrue(turn.catalogGrounded());assertEquals(ids.subList(0,5),turnIds(turn));
                assertTrue(turn.messages().get(1).text().contains("후보가 더 있어요"));assertEquals(13,turn.usage().totalTokens());assertEquals(1,logs.summaries().get(i).retrievals());
            }
        }
        String question="같은 조건으로 추천";var snapshot=history.prepare(user,room,question);int last=snapshot.context().size()-2;
        assertEquals(13,snapshot.context().size());assertFalse(snapshot.context().stream().filter(m->m.role()==AiMessage.Role.USER).anyMatch(m->m.text().contains("SF")));
        for(var message:snapshot.context())if(message.role()==AiMessage.Role.ASSISTANT) {
            assertEquals(List.of(genre),message.recommendationConditions());assertTrue(message.carriedConditions());assertEquals(ids.subList(0,5),message.contentIds());assertFalse(message.contentIds().contains(ids.get(5)));
        }
        assertTrue(snapshot.provenance().get(last).conditionOnly());assertEquals(List.of(genre),RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.NEW));
        var before=history.history(user,room,null).messages();assertEquals(count,interactions.count());assertEquals(429,assertThrows(ChatException.class,()->service.reply(user,room,"\"합성 동명\" 상세")).status());assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(6)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void ambiguousCatalogCandidatesKeepLatestResetAndFifthSelectionWithoutCreatingRecommendationEvidence() {
        var ids=new ArrayList<Long>();for(int i=0;i<6;i++)ids.add(openChoiceWork("합성 동명","MOVIE","Science Fiction",85+i));
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            String q=filters.isEmpty()?"조건 모두 해제":"SF 추천";history.complete(user,room,history.prepare(user,room,q),q,new ChatResponse("검증 조건",usage,false,List.of(),
                    com.example.recommend.chat.domain.RecommendationProvenance.conditionState(q,filters)));
        }
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"합성 동명",null,null))).when(client).classify(anyList(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            assertEquals(ids.subList(0,5),turnIds(service.reply(user,room,"\"합성 동명\" 상세")));
            var snapshot=history.prepare(user,room,"선택");assertEquals(List.of(),snapshot.context().get(5).recommendationConditions());assertTrue(snapshot.provenance().get(5).carriedConditions());assertTrue(snapshot.provenance().get(5).works().isEmpty());
            doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,0,null))).when(client).classify(anyList(),any());
            var blocked=service.reply(user,room,"이 후보들 추천 이유");assertTrue(blocked.messages().get(1).text().contains("추천 당시의 요청"));assertTrue(turnIds(blocked).isEmpty());assertEquals(0,logs.summaries().get(1).retrievals());
            verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);
            assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"다섯 번째 상세")).status());verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);
            assertThrows(ChatException.class,()->new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,2,13,null));
            doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,2,5,null))).when(client).classify(anyList(),any());
            assertEquals(List.of(ids.get(4)),turnIds(service.reply(user,room,"원래 후보 다섯 번째 상세")));assertEquals(1,logs.summaries().get(2).retrievals());
        }
        var after=history.prepare(user,room,"그대로 더");int last=after.context().size()-2;assertEquals(List.of(),after.context().get(last).recommendationConditions());assertEquals(List.of(ids.get(4)),after.context().get(last).contentIds());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),after.context(),"그대로 더",ChatPlan.RecommendationMode.CONTINUE));
        verify(client,times(3)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void ambiguousCatalogCarryPreservesNewPreferenceSourcesForOnlyLastRecommendationWithinItsActualIds() {
        long wanted=openChoiceWork("같은 우주","MOVIE","Science Fiction",85),longer=openChoiceWork("같은 우주","MOVIE","Science Fiction",120);
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        dialoguePlan("PREFERENCE","GENERAL");service.reply(user,room,"90분 이하가 좋아");
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"같은 우주",null,null))).when(client).classify(anyList(),any());
        assertEquals(List.of(wanted,longer),turnIds(service.reply(user,room,"\"같은 우주\" 상세")));
        var snapshot=history.prepare(user,room,"그중 추천");assertEquals(List.of(genre),snapshot.context().get(5).recommendationConditions());assertTrue(snapshot.context().get(5).carriedConditions());
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        var only=new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE,"ONLY_LAST","그중",List.of());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre,duration,only));selectVisibleCandidates();
        assertEquals(List.of(wanted),turnIds(service.reply(user,room,"그중 같은 취향으로 추천")));
        verify(client,times(3)).classify(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void cancelledAmbiguousCatalogCarryDoesNotSaveStateAndSelectionRechecksDeletionWithoutShiftingSlots() {
        long first=openChoiceWork("삭제 동명","MOVIE","Science Fiction",85),second=openChoiceWork("삭제 동명","MOVIE","Science Fiction",90);
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"삭제 동명",null,null))).when(client).classify(anyList(),any());
        var before=history.history(user,room,null).messages();var control=new ChatTurnControl(()->{throw new java.util.concurrent.CancellationException();});var prepared=service.prepare(user,room,"\"삭제 동명\" 상세");
        assertThrows(java.util.concurrent.CancellationException.class,()->service.replyPrepared(user,room,prepared,control));assertEquals(before,history.history(user,room,null).messages());
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);clearInvocations(client);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"\"삭제 동명\" 상세")).status());verifyNoInteractions(client);
        long isolated=history.create(user).id();try {
            assertEquals(List.of(first,second),turnIds(service.reply(user,isolated,"\"삭제 동명\" 상세")));
            var snapshot=history.prepare(user,isolated,"이어서");assertTrue(snapshot.provenance().isEmpty());assertNull(snapshot.context().get(1).recommendationConditions());
        } finally {history.delete(user,isolated);}
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);clearInvocations(client);
        assertEquals(List.of(first,second),turnIds(service.reply(user,room,"\"삭제 동명\" 상세")));verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);clearInvocations(client);
        contents.deleteById(first);contents.flush();doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null))).when(client).classify(anyList(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var missing=service.reply(user,room,"첫 번째 상세");assertTrue(turnIds(missing).isEmpty());assertFalse(missing.catalogGrounded());assertTrue(missing.messages().get(1).text().contains("새 추천을 받거나 다른 작품을 골라"));assertEquals(1,logs.summaries().get(0).retrievals());
        }
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void sixMissingDetailsPreserveFiltersAfterTheOriginalRecommendationLeavesTheWindowWithoutInventingReferences() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        var basis=new com.example.recommend.chat.domain.RecommendationProvenance(original,true,
                List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(content,7,List.of("PRIVATE_GENRE"))),List.of(genre));
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("기존 공개 추천",usage,true,List.of(content),basis));
        long count=interactions.count();doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);
            return ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,Long.MAX_VALUE,null));
        }).when(client).classify(anyList(),any(TurnBudget.class));
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            for(int i=0;i<6;i++) {
                var turn=service.reply(user,room,"ID "+Long.MAX_VALUE+" 상세 "+i);assertFalse(turn.catalogGrounded());assertTrue(turnIds(turn).isEmpty());
                assertEquals(13,turn.usage().totalTokens());assertEquals(1,logs.summaries().get(i).retrievals());
            }
        }
        String question="같은 조건으로 추천";var snapshot=history.prepare(user,room,question);int last=snapshot.context().size()-2;
        assertEquals(13,snapshot.context().size());assertFalse(snapshot.context().stream().anyMatch(m->m.role()==AiMessage.Role.USER&&m.text().equals(original)));
        for(var message:snapshot.context())if(message.role()==AiMessage.Role.ASSISTANT) {
            assertEquals(List.of(genre),message.recommendationConditions());assertTrue(message.carriedConditions());assertTrue(message.contentIds().isEmpty());assertTrue(message.externalReferences().isEmpty());
        }
        assertTrue(snapshot.provenance().get(last).conditionOnly());assertFalse(snapshot.provenance().get(last).encode().contains("PRIVATE_GENRE"));
        assertEquals(List.of(genre),RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.NEW));
        var before=history.history(user,room,null).messages();assertEquals(14,before.size());assertEquals(count,interactions.count());
        assertEquals(429,assertThrows(ChatException.class,()->service.reply(user,room,"ID "+Long.MAX_VALUE+" 상세 다시")).status());assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(6)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void missingDetailKeepsLatestEmptyResetWithoutRestoringAnOlderConditionBeforeExplicitRecommendation() {
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            String q=filters.isEmpty()?"조건 모두 해제":"SF 추천";
            history.complete(user,room,history.prepare(user,room,q),q,new ChatResponse("검증 조건",usage,false,List.of(),
                    com.example.recommend.chat.domain.RecommendationProvenance.conditionState(q,filters)));
        }
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,Long.MAX_VALUE,null))).when(client).classify(anyList(),any());
        assertTrue(turnIds(service.reply(user,room,"ID "+Long.MAX_VALUE+" 상세")).isEmpty());
        var snapshot=history.prepare(user,room,"그대로 더");assertEquals(List.of(),snapshot.context().get(5).recommendationConditions());assertTrue(snapshot.provenance().get(5).carriedConditions());
        var before=history.history(user,room,null).messages();openChoicePlan("CONTINUE","ANY",null,List.of(genre));
        assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더 추천"));assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of());selectVisibleCandidates();assertEquals(List.of(content),turnIds(service.reply(user,room,"그대로 더 추천")));
        verify(client,times(3)).classify(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void missingDetailPreservesNewPreferenceSourcesButCannotBecomeAnOnlyLastWorkReference() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        long wanted=openChoiceWork("짧은 별의 여정","MOVIE","Science Fiction",85);openChoiceWork("긴 별의 여정","MOVIE","Science Fiction",120);
        dialoguePlan("PREFERENCE","GENERAL");service.reply(user,room,"90분 이하가 좋아");
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,Long.MAX_VALUE,null))).when(client).classify(anyList(),any());
        service.reply(user,room,"ID "+Long.MAX_VALUE+" 상세");
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        var reference=new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE,"ONLY_LAST","그중",List.of());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre,duration,reference));
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var missing=service.reply(user,room,"그중 같은 조건으로 추천");assertTrue(turnIds(missing).isEmpty());assertEquals(0,logs.summaries().get(0).retrievals());
        }
        verify(client,never()).recommendWithTools(anyList(),any(),any());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre,duration));selectVisibleCandidates();assertEquals(List.of(wanted),turnIds(service.reply(user,room,"같은 취향으로 추천")));
        verify(client,times(4)).classify(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void cancelledMissingDetailDoesNotSaveRecoveryFiltersAndCannotBorrowOtherRoomsState() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,Long.MAX_VALUE,null))).when(client).classify(anyList(),any());
        var before=history.history(user,room,null).messages();var control=new ChatTurnControl(()->{throw new java.util.concurrent.CancellationException();});
        var prepared=service.prepare(user,room,"ID "+Long.MAX_VALUE+" 상세");
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            assertThrows(java.util.concurrent.CancellationException.class,()->service.replyPrepared(user,room,prepared,control));assertEquals(1,logs.summaries().get(0).retrievals());
        }
        assertEquals(before,history.history(user,room,null).messages());verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);clearInvocations(client);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"ID "+Long.MAX_VALUE+" 상세")).status());verifyNoInteractions(client);
        long isolated=history.create(user).id();try {
            service.reply(user,isolated,"ID "+Long.MAX_VALUE+" 상세");var snapshot=history.prepare(user,isolated,"이어서");assertTrue(snapshot.provenance().isEmpty());
            assertTrue(snapshot.context().stream().allMatch(m->m.recommendationConditions()==null&&m.contentIds().isEmpty()&&m.externalReferences().isEmpty()));
        } finally {history.delete(user,isolated);}
        assertEquals(before,history.history(user,room,null).messages());verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void sixCatalogDetailsKeepFiltersAndRealPublicIdsAfterTheOriginalRecommendationLeavesTheWindow() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        var basis=new com.example.recommend.chat.domain.RecommendationProvenance(original,true,
                List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(content,7,List.of("PRIVATE_GENRE"))),List.of(genre));
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("기존 공개 추천",usage,true,List.of(content),basis));
        long count=interactions.count();doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);
            return ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null));
        }).when(client).classify(anyList(),any(TurnBudget.class));
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            for(int i=0;i<6;i++) {
                var turn=service.reply(user,room,"첫 번째 상세 "+i);assertTrue(turn.catalogGrounded());assertEquals(List.of(content),turnIds(turn));
                assertEquals(13,turn.usage().totalTokens());assertEquals(1,logs.summaries().get(i).retrievals());
            }
        }
        String question="같은 조건으로 추천";var snapshot=history.prepare(user,room,question);int last=snapshot.context().size()-2;
        assertEquals(13,snapshot.context().size());assertFalse(snapshot.context().stream().anyMatch(m->m.role()==AiMessage.Role.USER&&m.text().equals(original)));
        for(var message:snapshot.context())if(message.role()==AiMessage.Role.ASSISTANT) {
            assertEquals(List.of(genre),message.recommendationConditions());assertTrue(message.carriedConditions());assertEquals(List.of(content),message.contentIds());assertTrue(message.externalReferences().isEmpty());
        }
        var state=snapshot.provenance().get(last);assertTrue(state.conditionOnly());assertTrue(state.ids().isEmpty());assertFalse(state.encode().contains("PRIVATE_GENRE"));
        assertEquals(List.of(genre),RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.NEW));
        var before=history.history(user,room,null).messages();assertEquals(14,before.size());assertEquals("기존 공개 추천",before.get(1).text());assertEquals(count,interactions.count());
        assertEquals(429,assertThrows(ChatException.class,()->service.reply(user,room,"첫 번째 상세 다시")).status());assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(6)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void catalogDetailKeepsLatestResetButCannotGrantRecommendationRationaleFromCarriedFilters() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        var basis=new com.example.recommend.chat.domain.RecommendationProvenance(original,null,
                List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(content,null,List.of())),List.of(genre));
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("원 추천",usage,true,List.of(content),basis));
        String reset="조건 모두 해제";history.complete(user,room,history.prepare(user,room,reset),reset,new ChatResponse("빈 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(reset,List.of())));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,2,1,null))).when(client).classify(anyList(),any());
        var detail=service.reply(user,room,"원래 작품 상세");assertEquals(List.of(content),turnIds(detail));
        var snapshot=history.prepare(user,room,"그대로 더");int last=snapshot.context().size()-2;
        assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).carriedConditions());
        assertTrue(snapshot.provenance().get(last).ids().isEmpty());assertEquals("원래 작품 상세",snapshot.provenance().get(last).request());
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,1,null))).when(client).classify(anyList(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var blocked=service.reply(user,room,"이 작품 추천 이유");assertTrue(blocked.messages().get(1).text().contains("추천 당시의 요청"));assertTrue(turnIds(blocked).isEmpty());assertEquals(0,logs.summaries().get(0).retrievals());
        }
        verify(client,never()).justify(anyString(),anyString(),any(),any());
        var before=history.history(user,room,null).messages();openChoicePlan("CONTINUE","ANY",null,List.of(genre));
        assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더 추천"));assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of());selectVisibleCandidates();assertEquals(List.of(content),turnIds(service.reply(user,room,"그대로 더 추천")));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,5,1,null))).when(client).classify(anyList(),any());
        doReturn(new CatalogRationale(List.of(),"근거가 부족해요.")).when(client).justify(eq(original),eq("원래 추천 이유"),any(),any());
        assertEquals(List.of(content),turnIds(service.reply(user,room,"원래 추천 이유")));
        verify(client,times(5)).classify(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verify(client).justify(eq(original),eq("원래 추천 이유"),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void catalogDetailKeepsNewPreferenceSourcesAndItsOwnPublicSlotForOnlyLastContinuation() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        long wanted=openChoiceWork("짧은 별빛","MOVIE","Science Fiction",85);openChoiceWork("또 다른 별빛","MOVIE","Science Fiction",85);
        dialoguePlan("PREFERENCE","GENERAL");service.reply(user,room,"90분 이하가 좋아");
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,wanted,null))).when(client).classify(anyList(),any());
        assertEquals(List.of(wanted),turnIds(service.reply(user,room,"ID "+wanted+" 상세")));
        var snapshot=history.prepare(user,room,"그중 추천");int last=snapshot.context().size()-2;
        assertEquals(List.of(wanted),snapshot.context().get(last).contentIds());assertEquals(List.of(genre),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).carriedConditions());
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        var reference=new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE,"ONLY_LAST","그중",List.of());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre,duration,reference));selectVisibleCandidates();
        assertEquals(List.of(wanted),turnIds(service.reply(user,room,"그중 같은 취향으로 추천")));
        verify(client,times(3)).classify(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void cancelledCatalogDetailDoesNotSaveStateAndOwnedReferencesStillRecheckDeletionAndRoomIsolation() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,content,null))).when(client).classify(anyList(),any());
        var before=history.history(user,room,null).messages();var control=new ChatTurnControl(()->{throw new java.util.concurrent.CancellationException();});
        var prepared=service.prepare(user,room,"ID "+content+" 상세");
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            assertThrows(java.util.concurrent.CancellationException.class,()->service.replyPrepared(user,room,prepared,control));assertEquals(1,logs.summaries().get(0).retrievals());
        }
        assertEquals(before,history.history(user,room,null).messages());verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);clearInvocations(client);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"ID "+content+" 상세")).status());verifyNoInteractions(client);
        long isolated=history.create(user).id();try {
            assertEquals(List.of(content),turnIds(service.reply(user,isolated,"ID "+content+" 상세")));
            var snapshot=history.prepare(user,isolated,"이어서");assertTrue(snapshot.provenance().isEmpty());assertNull(snapshot.context().get(1).recommendationConditions());
        } finally {history.delete(user,isolated);}
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);clearInvocations(client);
        assertEquals(List.of(content),turnIds(service.reply(user,room,"ID "+content+" 상세")));verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);clearInvocations(client);
        contents.deleteById(content);contents.flush();
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null))).when(client).classify(anyList(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            var missing=service.reply(user,room,"첫 번째 상세");assertTrue(turnIds(missing).isEmpty());assertFalse(missing.catalogGrounded());
            assertTrue(missing.messages().get(1).text().contains("새 추천을 받거나 다른 작품을 골라"));assertEquals(1,logs.summaries().get(0).retrievals());
        }
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void singleDetailsAndCompletedReadOnlyCompoundsCarryExistingFilters() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        long first=openChoiceWork("합성 동명","MOVIE","Drama",85),second=openChoiceWork("합성 동명","MOVIE","Drama",90);
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"합성 동명",null,null))).when(client).classify(anyList(),any());
        assertEquals(List.of(first,second),turnIds(service.reply(user,room,"\"합성 동명\" 상세")));
        var ambiguous=history.prepare(user,room,"이어서");assertEquals(List.of(genre),ambiguous.context().get(3).recommendationConditions());assertTrue(ambiguous.provenance().get(3).carriedConditions());
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,Long.MAX_VALUE,null))).when(client).classify(anyList(),any());
        assertTrue(turnIds(service.reply(user,room,"ID "+Long.MAX_VALUE+" 상세")).isEmpty());
        var missing=history.prepare(user,room,"이어서");assertEquals(List.of(genre),missing.context().get(5).recommendationConditions());assertTrue(missing.provenance().get(5).carriedConditions());
        String one="ID "+content+" 상세",two=" 누아르 설명";
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,content,null,null,null,one),
                new ChatIntent(ChatIntent.Route.EXPLAIN,ChatIntent.Media.ANY,null,null,null,null,null,two)),false)).when(client).classify(anyList(),any());
        doReturn(new ChatResponse("일반 설명",usage,false)).when(client).explainWithContext(anyList(),any());
        assertEquals(List.of(content),turnIds(service.reply(user,room,one+two)));
        var compound=history.prepare(user,room,"이어서");assertEquals(List.of(genre),compound.context().get(7).recommendationConditions());assertTrue(compound.provenance().get(7).carriedConditions());
        verify(client,times(3)).classify(anyList(),any());verify(client).explainWithContext(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void sixWorkTargetClarificationsKeepExistingFiltersAfterTheirOriginalTurnLeavesTheWindow() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        var basis=new com.example.recommend.chat.domain.RecommendationProvenance(original,true,
                List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(content,7,List.of("PRIVATE_GENRE"))),List.of(genre));
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("기존 공개 추천",usage,true,List.of(content),basis));
        long count=interactions.count();recoveryPlan(Clarification.Reason.WORK_TARGET,"그 작품");
        for(int i=0;i<6;i++) {
            var turn=service.reply(user,room,"그 작품 상세 "+i);assertFalse(turn.catalogGrounded());assertTrue(turnIds(turn).isEmpty());
            assertTrue(turn.messages().get(1).text().contains("어떤 작품"));assertEquals(13,turn.usage().totalTokens());
        }
        String question="같은 조건으로 추천";var snapshot=history.prepare(user,room,question);int last=snapshot.context().size()-2;
        assertEquals(13,snapshot.context().size());assertFalse(snapshot.context().stream().anyMatch(m->m.role()==AiMessage.Role.USER&&m.text().equals(original)));
        for(var message:snapshot.context())if(message.role()==AiMessage.Role.ASSISTANT) {
            assertEquals(List.of(genre),message.recommendationConditions());assertTrue(message.carriedConditions());assertTrue(message.contentIds().isEmpty());assertTrue(message.externalReferences().isEmpty());
        }
        assertTrue(snapshot.provenance().get(last).conditionOnly());assertFalse(snapshot.provenance().get(last).encode().contains("PRIVATE_GENRE"));
        assertEquals(List.of(genre),RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.NEW));
        var before=history.history(user,room,null).messages();assertEquals(14,before.size());assertEquals("기존 공개 추천",before.get(1).text());assertEquals(count,interactions.count());
        assertEquals(429,assertThrows(ChatException.class,()->service.reply(user,room,"그 작품 다시")).status());assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(6)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void workTargetClarificationPreservesTheLatestEmptyResetBeforeExplicitCatalogContinuation() {
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            String q=filters.isEmpty()?"조건 모두 해제":"SF 추천";
            history.complete(user,room,history.prepare(user,room,q),q,new ChatResponse("검증 조건",usage,false,List.of(),
                    com.example.recommend.chat.domain.RecommendationProvenance.conditionState(q,filters)));
        }
        recoveryPlan(Clarification.Reason.WORK_TARGET,"그 작품");service.reply(user,room,"그 작품 상세");
        var snapshot=history.prepare(user,room,"그대로 더");int last=snapshot.context().size()-2;
        assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).carriedConditions());
        assertTrue(snapshot.context().get(last).contentIds().isEmpty());assertTrue(snapshot.context().get(last).externalReferences().isEmpty());
        var before=history.history(user,room,null).messages();openChoicePlan("CONTINUE","ANY",null,List.of(genre));
        assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더 추천"));assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of());selectVisibleCandidates();assertEquals(List.of(content),turnIds(service.reply(user,room,"그대로 더 추천")));
        verify(client,times(3)).classify(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void workTargetCarryDoesNotHideANewPreferenceBeforeAnExplicitRecommendation() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        long shortWork=openChoiceWork("짧은 별길","MOVIE","Science Fiction",85);openChoiceWork("긴 별길","MOVIE","Science Fiction",120);
        dialoguePlan("PREFERENCE","GENERAL");service.reply(user,room,"90분 이하가 좋아");
        recoveryPlan(Clarification.Reason.WORK_TARGET,"그 작품");service.reply(user,room,"그 작품 상세");
        var snapshot=history.prepare(user,room,"그 취향으로 추천");int last=snapshot.context().size()-2;
        assertEquals(List.of(genre),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).carriedConditions());
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre,duration));selectVisibleCandidates();assertEquals(List.of(shortWork),turnIds(service.reply(user,room,"그 취향으로 추천")));
        verify(client,times(3)).classify(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void ordinalRecoveryKeepsFiltersButCorrectedSelectionStillMustReferenceTheOriginalPublicAnswer() {
        long second=openChoiceWork("두 번째 우주","MOVIE","Science Fiction",85);
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        var basis=new com.example.recommend.chat.domain.RecommendationProvenance(original,null,
                List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(content,null,List.of()),
                        new com.example.recommend.chat.domain.RecommendationProvenance.Basis(second,null,List.of())),List.of(genre));
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("공개 작품 두 편",usage,true,List.of(content,second),basis));
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,3,null))).when(client).classify(anyList(),any());
            var outOfRange=service.reply(user,room,"세 번째 상세");assertTrue(outOfRange.messages().get(1).text().contains("1~2번째"));assertTrue(turnIds(outOfRange).isEmpty());
            var snapshot=history.prepare(user,room,"선택");assertEquals(List.of(genre),snapshot.context().get(3).recommendationConditions());assertTrue(snapshot.provenance().get(3).carriedConditions());
            doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null))).when(client).classify(anyList(),any());
            assertTrue(turnIds(service.reply(user,room,"바로 앞 첫 번째 상세")).isEmpty());
            assertEquals(0,logs.summaries().get(0).retrievals());assertEquals(0,logs.summaries().get(1).retrievals());
            verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);
            clearInvocations(client);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"두 번째 상세")).status());verifyNoInteractions(client);
            doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,3,2,null))).when(client).classify(anyList(),any());
            assertEquals(List.of(second),turnIds(service.reply(user,room,"원래 답변의 두 번째 상세")));assertEquals(3,logs.summaries().size());assertEquals(1,logs.summaries().get(2).retrievals());
        }
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void forgedOrCancelledWorkTargetClarificationCannotCommitFiltersOrBorrowOtherRoomsState() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        var before=history.history(user,room,null).messages();
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.CLARIFY,ChatIntent.Media.ANY)),false,List.of(),new Clarification(Clarification.Reason.WORK_TARGET,"SF")))
                .when(client).classify(anyList(),any());
        assertThrows(ChatException.class,()->service.reply(user,room,"그 작품 상세"));assertEquals(before,history.history(user,room,null).messages());
        var control=new ChatTurnControl();doAnswer(call->{control.cancel();return ClassifierPlan.parseProvider(RecoveryBoundaryTest.wire("WORK_TARGET","그 작품"),call.getArgument(0));}).when(client).classify(anyList(),any(TurnBudget.class));
        var prepared=service.prepare(user,room,"그 작품 상세");assertThrows(java.util.concurrent.CancellationException.class,()->service.replyPrepared(user,room,prepared,control));
        assertEquals(before,history.history(user,room,null).messages());verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);
        clearInvocations(client);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"그 작품 상세")).status());verifyNoInteractions(client);
        recoveryPlan(Clarification.Reason.WORK_TARGET,"그 작품");long isolated=history.create(user).id();
        try {
            service.reply(user,isolated,"그 작품 상세");var snapshot=history.prepare(user,isolated,"이어서");assertTrue(snapshot.provenance().isEmpty());
            assertTrue(snapshot.context().stream().allMatch(m->m.recommendationConditions()==null&&m.contentIds().isEmpty()&&m.externalReferences().isEmpty()));
        } finally { history.delete(user,isolated); }
        assertEquals(before,history.history(user,room,null).messages());verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void sixExplanationsPreserveExistingFiltersAfterTheOriginalTurnLeavesTheWindowWithoutNewReferences() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        var basis=new com.example.recommend.chat.domain.RecommendationProvenance(original,true,
                List.of(new com.example.recommend.chat.domain.RecommendationProvenance.Basis(content,7,List.of("PRIVATE_GENRE"))),List.of(genre));
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("기존 추천",usage,true,List.of(content),basis));
        long count=interactions.count();
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);return ChatPlan.single(new ChatIntent(ChatIntent.Route.EXPLAIN,ChatIntent.Media.ANY));}).when(client).classify(anyList(),any());
        doAnswer(call->{assertFalse(TransactionSynchronizationManager.isActualTransactionActive());((TurnBudget)call.getArgument(1)).consume(usage);
            return new ChatResponse("일반 형식 설명",usage,false);}).when(client).explainWithContext(anyList(),any());
        for(int i=0;i<6;i++) {
            var turn=service.reply(user,room,"몽타주 기법 설명 "+i);assertFalse(turn.catalogGrounded());assertTrue(turnIds(turn).isEmpty());
            assertTrue(turn.messages().get(1).text().contains("카탈로그 정보나 최신 사실"));assertEquals(26,turn.usage().totalTokens());
        }
        String question="같은 조건으로 추천";var snapshot=history.prepare(user,room,question);int last=snapshot.context().size()-2;
        assertEquals(13,snapshot.context().size());assertFalse(snapshot.context().stream().anyMatch(m->m.role()==AiMessage.Role.USER&&m.text().equals(original)));
        for(var message:snapshot.context())if(message.role()==AiMessage.Role.ASSISTANT) {
            assertEquals(List.of(genre),message.recommendationConditions());assertTrue(message.carriedConditions());assertTrue(message.contentIds().isEmpty());assertTrue(message.externalReferences().isEmpty());
        }
        var state=snapshot.provenance().get(last);assertTrue(state.conditionOnly());assertNull(state.positiveHistory());assertFalse(state.encode().contains("PRIVATE_GENRE"));
        assertEquals(List.of(genre),RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre),snapshot.context(),question,ChatPlan.RecommendationMode.NEW));
        var before=history.history(user,room,null).messages();assertEquals(14,before.size());assertEquals("기존 추천",before.get(1).text());assertEquals(count,interactions.count());
        assertEquals(429,assertThrows(ChatException.class,()->service.reply(user,room,"한 번 더 설명")).status());assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(6)).classify(anyList(),any());verify(client,times(6)).explainWithContext(anyList(),any());verifyNoMoreInteractions(client);
    }

    @Test void explanationKeepsTheLatestEmptyResetAndDoesNotRestoreConditionsFromGeneratedProse() {
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of())) {
            String q=filters.isEmpty()?"조건 모두 해제":"SF 추천";
            history.complete(user,room,history.prepare(user,room,q),q,new ChatResponse("검증 조건",usage,false,List.of(),
                    com.example.recommend.chat.domain.RecommendationProvenance.conditionState(q,filters)));
        }
        explanationPlan();doReturn(new ChatResponse("설명 본문의 SF와 ID 99는 검증 조건이나 작품 참조가 아님",usage,false)).when(client).explainWithContext(anyList(),any());
        var turn=service.reply(user,room,"몽타주란?");assertFalse(turn.catalogGrounded());assertTrue(turnIds(turn).isEmpty());
        var snapshot=history.prepare(user,room,"그대로 더");int last=snapshot.context().size()-2;
        assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).carriedConditions());
        assertTrue(snapshot.provenance().get(last).conditionOnly());assertEquals("몽타주란?",snapshot.provenance().get(last).request());
        var before=history.history(user,room,null).messages();openChoicePlan("CONTINUE","ANY",null,List.of(genre));
        assertThrows(ChatException.class,()->service.reply(user,room,"그대로 더 추천"));assertEquals(before,history.history(user,room,null).messages());
        openChoicePlan("CONTINUE","ANY",null,List.of());selectVisibleCandidates();
        assertEquals(List.of(content),turnIds(service.reply(user,room,"그대로 더 추천")));
        verify(client,times(3)).classify(anyList(),any());verify(client).explainWithContext(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void explanationDoesNotHideANewPreferenceBeforeExplicitContinuationAddsItToExistingFilters() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        long shortWork=openChoiceWork("짧은 별 여행","MOVIE","Science Fiction",85);openChoiceWork("긴 별 여행","MOVIE","Science Fiction",120);
        dialoguePlan("PREFERENCE","GENERAL");service.reply(user,room,"90분 이하가 좋아");
        explanationPlan();service.reply(user,room,"영화 편집이란?");
        var snapshot=history.prepare(user,room,"그 취향으로 추천");int last=snapshot.context().size()-2;
        assertEquals(List.of(genre),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).carriedConditions());
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        openChoicePlan("CONTINUE","ANY",null,List.of(genre,duration));selectVisibleCandidates();
        assertEquals(List.of(shortWork),turnIds(service.reply(user,room,"그 취향으로 추천")));
        var after=history.prepare(user,room,"그대로 더");int selected=after.context().size()-2;
        assertFalse(after.context().get(selected).carriedConditions());assertEquals(List.of(genre,duration),after.context().get(selected).recommendationConditions());
        verify(client,times(3)).classify(anyList(),any());verify(client).explainWithContext(anyList(),any());verify(client).recommendWithTools(anyList(),any(),any());verifyNoMoreInteractions(client);
    }

    @Test void explanationFailureAndCancellationCannotCommitCarriedFiltersOrBorrowOtherRoomsState() {
        String original="SF 추천";var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"sf","SF",List.of());
        history.complete(user,room,history.prepare(user,room,original),original,new ChatResponse("검증 조건",usage,false,List.of(),
                com.example.recommend.chat.domain.RecommendationProvenance.conditionState(original,List.of(genre))));
        var before=history.history(user,room,null).messages();explanationPlan();
        doThrow(ChatException.timeout()).when(client).explainWithContext(anyList(),any());
        assertEquals(504,assertThrows(ChatException.class,()->service.reply(user,room,"몽타주란?")).status());assertEquals(before,history.history(user,room,null).messages());
        var control=new ChatTurnControl();doAnswer(call->{control.cancel();return new ChatResponse("저장되면 안 되는 설명",usage,false);}).when(client).explainWithContext(anyList(),any());
        var prepared=service.prepare(user,room,"영화 편집이란?");
        assertThrows(java.util.concurrent.CancellationException.class,()->service.replyPrepared(user,room,prepared,control));assertEquals(before,history.history(user,room,null).messages());
        verify(client,times(2)).classify(anyList(),any());verify(client,times(2)).explainWithContext(anyList(),any());verifyNoMoreInteractions(client);
        clearInvocations(client);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"몽타주란?")).status());verifyNoInteractions(client);
        explanationPlan();long isolated=history.create(user).id();
        try {
            service.reply(user,isolated,"몽타주란?");var snapshot=history.prepare(user,isolated,"이어서");assertTrue(snapshot.provenance().isEmpty());
            assertTrue(snapshot.context().stream().allMatch(m->m.recommendationConditions()==null&&m.contentIds().isEmpty()&&m.externalReferences().isEmpty()));
        } finally { history.delete(user,isolated); }
        assertEquals(before,history.history(user,room,null).messages());verify(client).classify(anyList(),any());verify(client).explain(anyString(),any());verifyNoMoreInteractions(client);
    }

    @Test void explanationPersistsUnverifiedLabelAndFailureLeavesNoPartialTurn() {
        when(client.classify(anyList(), any())).thenAnswer(call -> ClassifierPlan.parseProvider("""
                {"composition":{"requests":[{"route":"EXPLAIN"}],"comparison":false,"splitAfter":null},"constraints":[]}
                """, call.getArgument(0)));
        when(client.explain(eq("영화와 시리즈는 어떤 차이가 있어?"), any())).thenAnswer(call -> {
            assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
            return new ChatResponse("영화와 시리즈의 일반적인 형식 차이 설명이에요.", usage, false);
        });
        var turn = service.reply(user, room, "영화와 시리즈는 어떤 차이가 있어?");
        assertFalse(turn.catalogGrounded());
        assertTrue(turn.messages().get(1).text().contains("카탈로그 정보나 최신 사실"));
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        assertTrue(history.prepare(user, room, "다음 질문").context().get(1).contentIds().isEmpty());
        when(client.explain(anyString(), any())).thenThrow(ChatException.timeout());
        when(client.explainWithContext(anyList(), any())).thenThrow(ChatException.timeout());
        assertEquals(504, assertThrows(ChatException.class, () -> service.reply(user, room, "몽타주가 뭐야?")).status());
        assertEquals(2, history.history(user, room, null).messages().size());
        clearInvocations(client);
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, "누아르가 뭐야?")).status());
        verifyNoInteractions(client);
    }

    @Test void listPersistsReloadsAndEntirePrivateAnswerIsAbsentFromFutureModelContext() {
        var owner = users.findById(user).orElseThrow();
        var work = contents.findById(content).orElseThrow();
        var event = interactions.saveAndFlush(UserContentInteraction.builder().user(owner).content(work)
                .eventType(InteractionType.DISLIKE).createdAt(java.time.LocalDateTime.now()).build());
        interactionIds.add(event.getId());
        when(client.classify(anyList(), any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.LIST_DISLIKE, ChatIntent.Media.ANY)));
        String question = "내가 별로라고 표시한 작품 보여줘";
        var turn = service.reply(user, room, question);
        assertTrue(turn.messages().get(1).text().contains("우주 탐험"));
        assertTrue(turn.messages().get(1).text().contains("싫어요"));
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        var next = history.prepare(user, room, "스릴러 추천").context();
        assertEquals(question, next.get(0).text());
        assertFalse(next.get(1).text().contains("우주 탐험"));
        assertFalse(next.get(1).text().contains("ID:"));
        verify(client, never()).recommendWithTools(anyList(), any(), any());
        clearInvocations(client);
        when(client.classify(anyList(), any())).thenAnswer(call -> {
            List<AiMessage> sent = call.getArgument(0);
            assertEquals(next, sent);
            assertFalse(sent.toString().contains("우주 탐험"));
            return ChatPlan.single(new ChatIntent(ChatIntent.Route.CLARIFY, ChatIntent.Media.ANY));
        });
        service.reply(user, room, "스릴러 추천");
        verify(client).classify(eq(next), any());
    }

    @Test void classificationFailureStoresNeitherMessageAndForeignRoomNeverClassifies() {
        when(client.classify(anyList(), any())).thenThrow(ChatException.invalidResponse());
        assertEquals(502, assertThrows(ChatException.class, () -> service.reply(user, room, "목록 보여줘")).status());
        assertEquals(0, history.history(user, room, null).room().messageCount());
        clearInvocations(client);
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, "목록 보여줘")).status());
        verifyNoInteractions(client);
    }

    @Test void toolFailuresSaveNoTurnAndForeignRoomsNeverStartTheToolLoop() {
        when(client.recommendWithTools(anyList(), any(CatalogTools.class), any(TurnBudget.class))).thenAnswer(call -> {
            CatalogTools tools = call.getArgument(1);
            tools.execute("get_content", "{\"contentId\":" + content + "}");
            throw ChatException.busy();
        });
        assertEquals(429, assertThrows(ChatException.class, () -> service.reply(user, room, "SF 영화 추천")).status());
        assertTrue(history.history(user, room, null).messages().isEmpty());
        clearInvocations(client);
        assertEquals(404, assertThrows(ChatException.class, () -> service.reply(Long.MAX_VALUE, room, "SF 영화 추천")).status());
        verifyNoInteractions(client);
    }

    @Test void approvedReactionToolUsesTheRoomOwnerAndPersistsVerifiedStatusButDoesNotReplayIt() {
        var owner = users.findById(user).orElseThrow();
        String key = UUID.randomUUID().toString();
        var other = users.saveAndFlush(User.builder().email(key + "@example.com").nickname(key).password("hash").build());
        otherUser = other.getId();
        var work = contents.findById(content).orElseThrow();
        var events = interactions.saveAllAndFlush(List.of(
                UserContentInteraction.builder().user(owner).content(work).eventType(InteractionType.BOOKMARK)
                        .createdAt(java.time.LocalDateTime.now()).build(),
                UserContentInteraction.builder().user(owner).content(work).eventType(InteractionType.VIEW)
                        .createdAt(java.time.LocalDateTime.now()).build(),
                UserContentInteraction.builder().user(other).content(work).eventType(InteractionType.DISLIKE)
                        .createdAt(java.time.LocalDateTime.now()).build()));
        events.forEach(e -> interactionIds.add(e.getId()));
        when(client.recommendWithTools(anyList(), any(CatalogTools.class), any(TurnBudget.class))).thenAnswer(call -> {
            assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
            CatalogTools tools = call.getArgument(1);
            assertEquals("{\"" + content + "\":[\"BOOKMARK\"]}",
                    tools.execute("get_my_interactions", "{\"contentIds\":[" + content + "]}"));
            assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
            return selection(List.of(content), usage);
        });
        var turn = service.reply(user, room, "SF 영화 중 내가 찜한 작품 추천");
        assertTrue(turn.catalogGrounded());
        assertEquals(2, turn.messages().size());
        assertTrue(turn.messages().get(1).text().contains("우주 탐험"));
        assertTrue(turn.messages().get(1).text().contains("내 반응(답변 시점): 좋아요 미설정 · 찜 설정 · 싫어요 미설정"));
        assertFalse(turn.messages().get(1).text().contains("BOOKMARK"));
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        var nextContext = history.prepare(user, room, "SF 영화 추천").context();
        assertTrue(nextContext.get(1).text().contains("우주 탐험"));
        assertFalse(nextContext.get(1).text().contains("내 반응(답변 시점)"));
        assertEquals(3, interactions.findAllById(interactionIds).size());
    }

    @Test void personalRequestPersistsLocalReasonsAfterClassificationAndRecomputesAfterReactionRemoval() {
        when(client.classify(anyList(), any(TurnBudget.class))).thenAnswer(call -> {
            ((TurnBudget) call.getArgument(1)).consume(new ChatResponse.Usage(10, 3, 13));
            return ChatPlan.single(new ChatIntent(ChatIntent.Route.PERSONALIZED, ChatIntent.Media.ANY));
        });
        var owner = users.findById(user).orElseThrow();
        var work = contents.findById(content).orElseThrow();
        var anchor = contents.saveAndFlush(Content.builder().title("좋아요 원작").type("MOVIE").genres("SF").build());
        extraContents.add(anchor.getId());
        var event = interactions.saveAndFlush(UserContentInteraction.builder().user(owner).content(anchor)
                .eventType(InteractionType.LIKE).createdAt(java.time.LocalDateTime.now()).build());
        interactionIds.add(event.getId());
        String question = "내가 좋아요를 누른 장르 기반 작품 추천해줘";
        var turn = service.reply(user, room, question);
        assertTrue(turn.catalogGrounded());
        assertEquals(13, turn.usage().totalTokens());
        String text = turn.messages().get(1).text();
        assertTrue(text.contains(work.getTitle()));
        assertTrue(text.contains("장르 점수 3"));
        assertFalse(text.contains(anchor.getTitle()));
        assertEquals(turn.messages(), history.history(user, room, null).messages());
        var context = history.prepare(user, room, "SF 영화 추천").context();
        assertEquals(question, context.get(0).text());
        assertFalse(context.get(1).text().contains("추천 이유(답변 시점)"));
        assertFalse(context.get(1).text().contains("개인화 기준(답변 시점)"));
        assertFalse(context.get(1).text().contains("내 반응(답변 시점)"));
        assertEquals(404, assertThrows(ChatException.class,
                () -> service.reply(Long.MAX_VALUE, room, question)).status());
        interactions.deleteById(event.getId());
        var next = service.reply(user, room, "내 취향에 맞는 영화 추천");
        assertTrue(next.messages().get(1).text().contains("기록이 부족"));
        assertEquals(0, interactions.count());
        verify(client, never()).recommendWithTools(anyList(), any(), any());
    }
}
