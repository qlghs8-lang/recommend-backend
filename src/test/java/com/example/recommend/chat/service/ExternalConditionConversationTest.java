package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.domain.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.tmdb.*;
import com.example.recommend.domain.User;
import com.example.recommend.repository.UserRepository;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.*;
import org.springframework.transaction.annotation.*;
import java.time.Duration;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

@DataJpaTest(showSql=false,properties={"spring.jpa.hibernate.ddl-auto=create-drop","spring.jpa.database-platform=org.hibernate.dialect.H2Dialect","app.ai.enabled=true"})
@Import({ChatHistoryStore.class,ConversationService.class,ChatRouter.class,CatalogDetails.class,CatalogRecommendations.class,
        CatalogRetriever.class,CatalogToolService.class,ChatInteractionReader.class,ChatRequestLimiter.class,ExternalDiscoveryEnrichment.class,ExternalConditionConversationTest.Dependencies.class})
@Transactional(propagation=Propagation.NOT_SUPPORTED)
class ExternalConditionConversationTest {
    @TestConfiguration static class Dependencies {
        @Bean AiClient client(){return mock(AiClient.class);}
        @Bean TmdbCatalogTool tmdb(){return mock(TmdbCatalogTool.class);}
        @Bean AiProperties properties(){var p=new AiProperties();p.setEnabled(true);return p;}
    }
    @Autowired ConversationService service;@Autowired ChatHistoryStore history;@Autowired UserRepository users;
    @Autowired AiClient client;@Autowired TmdbCatalogTool tool;
    long owner,room;
    final ChatResponse.Usage usage=new ChatResponse.Usage(10,3,13);
    RecommendationConstraint genre(){return new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());}
    TmdbMetadata data(){return TrendingDiscoveryTest.data(101,85);}
    ExternalWorkReference ref(){return ExternalWorkReference.from(data());}
    void reference(int turn){reference(turn,1);}
    void reference(int turn,int position){doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);
        return ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,turn,position,null));
    }).when(client).classify(anyList(),any(TurnBudget.class));}
    @BeforeEach void start(){
        reset(client,tool);owner=users.saveAndFlush(User.builder().email(UUID.randomUUID()+"@example.invalid").nickname("합성").password("synthetic-only").build()).getId();room=history.create(owner).id();
        reference(1);when(tool.getExternal(eq(ref()),any(),eq(Duration.ofSeconds(5)))).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,data(),true));
    }
    @AfterEach void stop(){history.delete(owner,room);users.deleteById(owner);}
    void seed(){
        // Seed an already validated completed turn, so six DETAIL requests exercise the unchanged six/minute cap.
        String question="코미디 인기 추천";var state=RecommendationProvenance.conditionState(question,List.of(genre()));
        history.complete(owner,room,history.prepare(owner,room,question),question,new ChatResponse("검증된 외부 후보",usage,false,List.of(),state,List.of(ref())));
    }
    void missingTitlePlan(){doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);
        return ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"합성 누락 작품",null,null));
    }).when(client).classify(anyList(),any(TurnBudget.class));}
    void matchingTitlePlan(){doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);
        return ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,data().title(),null,null));
    }).when(client).classify(anyList(),any(TurnBudget.class));}
    TmdbMetadata alternative(){return new TmdbMetadata(TmdbMetadata.Media.MOVIE,102,data().title(),"","합성 줄거리",false,
        java.time.LocalDate.of(2021,1,1),List.of("Comedy"),85,List.of(),null,List.of(),List.of(),List.of(),false,"FEATURE",
        "https://www.themoviedb.org/movie/102","ko-KR",java.time.Instant.EPOCH);}

    @Test void ambiguousExternalTitleKeepsLatestResetAndCheckedSelectionWithoutCatalogOrRationaleCapabilities() {
        seed();String reset="조건 모두 해제";history.complete(owner,room,history.prepare(owner,room,reset),reset,new ChatResponse("빈 조건",usage,false,List.of(),RecommendationProvenance.conditionState(reset,List.of())));
        matchingTitlePlan();var alternative=alternative();var second=ExternalWorkReference.from(alternative);
        doReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data(),alternative))).when(tool).findTitle(eq(data().title()),any(),any());
        String question="\""+data().title()+"\" 상세";var choice=service.reply(owner,room,question);assertFalse(choice.catalogGrounded());
        var snapshot=history.prepare(owner,room,"두 번째 상세");int last=snapshot.context().size()-2;
        assertEquals(List.of(ref(),second),snapshot.context().get(last).externalReferences());assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).carriedConditions());assertEquals(question,snapshot.provenance().get(last).request());
        reference(1,2);doReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,alternative,true)).when(tool).getExternal(eq(second),any(),any());
        service.reply(owner,room,"두 번째 상세");var selected=history.prepare(owner,room,"그중 추천");last=selected.context().size()-2;
        assertEquals(List.of(second),selected.context().get(last).externalReferences());assertEquals(List.of(),selected.context().get(last).recommendationConditions());assertTrue(selected.context().get(last).carriedConditions());
        var only=new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE,"ONLY_LAST","그중",List.of());
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY)),false,List.of(only),null,ChatPlan.RecommendationMode.CONTINUE)).when(client).classify(anyList(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {var noCatalog=service.reply(owner,room,"그중 추천");assertTrue(noCatalog.messages().get(1).contents().isEmpty());assertEquals(0,logs.summaries().get(0).retrievals());}
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,2,1,null))).when(client).classify(anyList(),any());
        var noRationale=service.reply(owner,room,"외부 작품 추천 이유");assertTrue(noRationale.messages().get(1).text().contains("카탈로그 추천 이유·개인 반응은 조회하지 않아요"));
        verify(client,times(4)).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool).findTitle(eq(data().title()),any(),eq(Duration.ofSeconds(5)));verify(tool).getExternal(eq(second),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }

    @Test void titleCandidateAndExternalDetailCarryDoesNotHideNewPreferenceSourcesFromExplicitContinuation() {
        seed();String preference="90분 이하가 좋아";
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);return ClassifierPlan.parseProvider(DialogueBoundaryTest.wire("PREFERENCE","GENERAL",preference),call.getArgument(0));}).when(client).classify(anyList(),any(TurnBudget.class));
        service.reply(owner,room,preference);matchingTitlePlan();
        doReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data()))).when(tool).findTitle(eq(data().title()),any(),any());
        service.reply(owner,room,"\""+data().title()+"\" 상세");reference(1);service.reply(owner,room,"첫 번째 상세");
        String question="그 취향으로 추천";var snapshot=history.prepare(owner,room,question);int last=snapshot.context().size()-2;
        assertTrue(snapshot.context().get(last).carriedConditions());assertEquals(List.of(genre()),snapshot.context().get(last).recommendationConditions());assertEquals(List.of(ref()),snapshot.context().get(last).externalReferences());
        var duration=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        assertEquals(List.of(genre(),duration),RecommendationCriteria.from(List.of(genre(),duration),snapshot.context(),question,ChatPlan.RecommendationMode.CONTINUE).constraints());
        for(var mode:List.of(ChatPlan.RecommendationMode.NEW,ChatPlan.RecommendationMode.RESET))assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre(),duration),snapshot.context(),question,mode));
        verify(client,times(3)).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool).findTitle(eq(data().title()),any(),eq(Duration.ofSeconds(5)));verify(tool).getExternal(eq(ref()),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }

    @Test void checkedTitleCandidateCannotCommitCarriedStateAfterCancellationOrBorrowAnotherRoomsFilters() {
        seed();matchingTitlePlan();doReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data()))).when(tool).findTitle(eq(data().title()),any(),any());
        String question="\""+data().title()+"\" 상세";var before=history.history(owner,room,null).messages();
        var control=new ChatTurnControl(()->{throw new java.util.concurrent.CancellationException();});var prepared=service.prepare(owner,room,question);
        assertThrows(java.util.concurrent.CancellationException.class,()->service.replyPrepared(owner,room,prepared,control));assertEquals(before,history.history(owner,room,null).messages());
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool).findTitle(eq(data().title()),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);clearInvocations(client,tool);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,question)).status());verifyNoInteractions(client,tool);
        long isolated=history.create(owner).id();try {
            service.reply(owner,isolated,question);var snapshot=history.prepare(owner,isolated,"이어서");int last=snapshot.context().size()-2;
            assertTrue(snapshot.provenance().isEmpty());assertNull(snapshot.context().get(last).recommendationConditions());assertEquals(List.of(ref()),snapshot.context().get(last).externalReferences());
        } finally {history.delete(owner,isolated);}
        assertEquals(before,history.history(owner,room,null).messages());verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool).findTitle(eq(data().title()),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }
    @Test void sixConfirmedTitleLookupsKeepFiltersAfterTheOriginalTurnLeavesTheWindowAndStillHitTheRateCap() {
        seed();var data=data();String question="\""+data.title()+"\" 상세";
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(usage);return ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,data.title(),null,null));
        }).when(client).classify(anyList(),any(TurnBudget.class));
        doReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data))).when(tool).findTitle(eq(data.title()),any(),any());
        try(var logs=new ChatDiagnosticsTest.Recording()) {
            for(int i=0;i<6;i++) {
                var turn=service.reply(owner,room,question);assertFalse(turn.catalogGrounded());assertTrue(turn.messages().get(1).contents().isEmpty());assertEquals(13,turn.usage().totalTokens());
                assertEquals(1,logs.summaries().get(i).retrievals());
            }
        }
        String next="같은 조건으로 추천";var snapshot=history.prepare(owner,room,next);int last=snapshot.context().size()-2;
        assertEquals(13,snapshot.context().size());assertFalse(snapshot.context().stream().filter(m->m.role()==AiMessage.Role.USER).anyMatch(m->m.text().contains("코미디")));
        for(var message:snapshot.context())if(message.role()==AiMessage.Role.ASSISTANT) {
            assertEquals(List.of(genre()),message.recommendationConditions());assertTrue(message.carriedConditions());assertEquals(List.of(ref()),message.externalReferences());assertTrue(message.contentIds().isEmpty());
        }
        assertTrue(snapshot.provenance().get(last).conditionOnly());assertEquals(List.of(genre()),RecommendationCriteria.from(List.of(genre()),snapshot.context(),next,ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre()),snapshot.context(),next,ChatPlan.RecommendationMode.NEW));
        var before=history.history(owner,room,null).messages();assertEquals(429,assertThrows(ChatException.class,()->service.reply(owner,room,question)).status());assertEquals(before,history.history(owner,room,null).messages());
        verify(client,times(6)).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool,times(6)).findTitle(eq(data.title()),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }

    @Test void titleSearchRecoveryCarriesExistingFiltersForDisabledNotFoundAndReportedTimeoutWithoutRetries() {
        seed();missingTitlePlan();
        for(var status:List.of(TmdbHttpClient.Status.DISABLED,TmdbHttpClient.Status.NOT_FOUND,TmdbHttpClient.Status.TIMEOUT)) {
            doReturn(new TmdbCatalogTool.TitleSearch(status,List.of())).when(tool).findTitle(anyString(),any(),any());
            var turn=service.reply(owner,room,"\"합성 누락 작품\" 상세");assertFalse(turn.catalogGrounded());assertTrue(turn.messages().get(1).contents().isEmpty());
            var snapshot=history.prepare(owner,room,"같은 조건으로 더");int last=snapshot.context().size()-2;
            assertEquals(List.of(genre()),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).carriedConditions());
            assertTrue(snapshot.context().get(last).contentIds().isEmpty());assertTrue(snapshot.context().get(last).externalReferences().isEmpty());
            assertEquals("\"합성 누락 작품\" 상세",snapshot.provenance().get(last).request());assertTrue(snapshot.provenance().get(last).conditionOnly());
        }
        verify(client,times(3)).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool,times(3)).findTitle(eq("합성 누락 작품"),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }

    @Test void titleSearchRecoveryAndConfirmedCandidateBothKeepTheLatestReset() {
        seed();String reset="조건 모두 해제";history.complete(owner,room,history.prepare(owner,room,reset),reset,new ChatResponse("빈 조건",usage,false,List.of(),RecommendationProvenance.conditionState(reset,List.of())));
        missingTitlePlan();doReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.NOT_FOUND,List.of())).when(tool).findTitle(anyString(),any(),any());
        service.reply(owner,room,"\"합성 누락 작품\" 상세");var snapshot=history.prepare(owner,room,"이어서");int last=snapshot.context().size()-2;
        assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.provenance().get(last).carriedConditions());
        var data=data();String question="\""+data.title()+"\" 상세";
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,data.title(),null,null))).when(client).classify(anyList(),any());
        doReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data))).when(tool).findTitle(eq(data.title()),any(),any());
        var candidate=service.reply(owner,room,question);assertFalse(candidate.catalogGrounded());var after=history.prepare(owner,room,"이어서");int selected=after.context().size()-2;
        assertEquals(List.of(ExternalWorkReference.from(data)),after.context().get(selected).externalReferences());assertEquals(List.of(),after.context().get(selected).recommendationConditions());assertTrue(after.provenance().get(selected).carriedConditions());
        verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool).findTitle(eq("합성 누락 작품"),any(),eq(Duration.ofSeconds(5)));verify(tool).findTitle(eq(data.title()),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }

    @Test void cancelledTitleFallbackDoesNotCommitCarriedFiltersAndForeignOrEmptyRoomsCannotBorrowThem() {
        seed();missingTitlePlan();var before=history.history(owner,room,null).messages();
        doThrow(new java.util.concurrent.CancellationException("synthetic")).when(tool).findTitle(anyString(),any(),any());
        assertThrows(java.util.concurrent.CancellationException.class,()->service.reply(owner,room,"\"합성 누락 작품\" 상세"));assertEquals(before,history.history(owner,room,null).messages());
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool).findTitle(eq("합성 누락 작품"),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);clearInvocations(client,tool);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"\"합성 누락 작품\" 상세")).status());verifyNoInteractions(client,tool);
        doReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.NOT_FOUND,List.of())).when(tool).findTitle(anyString(),any(),any());
        long isolated=history.create(owner).id();try {
            service.reply(owner,isolated,"\"합성 누락 작품\" 상세");var snapshot=history.prepare(owner,isolated,"이어서");assertTrue(snapshot.provenance().isEmpty());
            assertTrue(snapshot.context().stream().allMatch(m->m.recommendationConditions()==null&&m.contentIds().isEmpty()&&m.externalReferences().isEmpty()));
        } finally {history.delete(owner,isolated);}
        assertEquals(before,history.history(owner,room,null).messages());verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool).findTitle(eq("합성 누락 작품"),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }

    @Test void externalTitleFailuresPersistDistinctRecoveryWithoutRetriesOrInventedReferencesOrConditions(){
        missingTitlePlan();var cases=Map.of(TmdbHttpClient.Status.NOT_FOUND,"정확한 원제나 공개 연도",TmdbHttpClient.Status.TIMEOUT,"시간이 초과",TmdbHttpClient.Status.INVALID_RESPONSE,"형식이나 식별");
        for(var entry:cases.entrySet()){
            doReturn(new TmdbCatalogTool.TitleSearch(entry.getKey(),List.of())).when(tool).findTitle(anyString(),any(),any());
            var turn=service.reply(owner,room,"\"합성 누락 작품\" 상세");assertTrue(turn.messages().get(1).text().contains(entry.getValue()));
            assertFalse(turn.catalogGrounded());assertTrue(turn.messages().get(1).contents().isEmpty());
            var snapshot=history.prepare(owner,room,"다음 질문");assertTrue(snapshot.provenance().isEmpty());
            assertTrue(snapshot.context().stream().allMatch(m->m.contentIds().isEmpty()&&m.externalReferences().isEmpty()&&m.recommendationConditions()==null));
        }
        assertEquals(6,history.history(owner,room,null).messages().size());
        verify(client,times(3)).classify(anyList(),any());verifyNoMoreInteractions(client);
        verify(tool,times(3)).findTitle(eq("합성 누락 작품"),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }
    @Test void cancelledTitleSearchStillCommitsNoRecoveryAndForeignAccessCannotStartAnotherLookup(){
        missingTitlePlan();var before=history.history(owner,room,null).messages();
        doThrow(new java.util.concurrent.CancellationException("synthetic")).when(tool).findTitle(anyString(),any(),any());
        assertThrows(java.util.concurrent.CancellationException.class,()->service.reply(owner,room,"\"합성 누락 작품\" 상세"));
        assertEquals(before,history.history(owner,room,null).messages());
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool).findTitle(eq("합성 누락 작품"),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
        clearInvocations(client,tool);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"\"합성 누락 작품\" 상세")).status());
        assertEquals(before,history.history(owner,room,null).messages());verifyNoInteractions(client,tool);
    }

    @Test void sixDetailFollowupsKeepConditionsAfterTheOriginalTurnLeavesTheWindowAndStillHitTheRateCap(){
        seed();
        for(int i=1;i<=6;i++){
            var turn=service.reply(owner,room,"첫 번째 작품 상세 "+i);assertFalse(turn.catalogGrounded());assertTrue(turn.messages().get(1).contents().isEmpty());
        }
        String question="같은 조건으로 추천";var snapshot=history.prepare(owner,room,question);int last=snapshot.context().size()-2;
        assertEquals(13,snapshot.context().size());assertFalse(snapshot.context().stream().filter(m->m.role()==AiMessage.Role.USER).anyMatch(m->m.text().contains("코미디")));
        assertEquals(List.of(genre()),snapshot.context().get(last).recommendationConditions());assertEquals(List.of(ref()),snapshot.context().get(last).externalReferences());
        assertTrue(snapshot.provenance().get(last).conditionOnly());assertEquals(List.of(genre()),RecommendationCriteria.from(List.of(genre()),snapshot.context(),question,ChatPlan.RecommendationMode.CONTINUE).constraints());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre()),snapshot.context(),question,ChatPlan.RecommendationMode.NEW));
        var before=history.history(owner,room,null).messages();assertEquals(429,assertThrows(ChatException.class,()->service.reply(owner,room,"첫 번째 작품 상세 다시")).status());assertEquals(before,history.history(owner,room,null).messages());
        verify(client,times(6)).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool,times(6)).getExternal(eq(ref()),any(),any());verifyNoMoreInteractions(tool);
    }
    @Test void inspectingAnOlderExternalWorkKeepsTheNewerExplicitResetInsteadOfRevivingItsGenre(){
        seed();String reset="이전 조건 전부 해제";
        history.complete(owner,room,history.prepare(owner,room,reset),reset,new ChatResponse("새 빈 조건",usage,false,List.of(),RecommendationProvenance.conditionState(reset,List.of())));
        reference(2);String question="아까 외부 작품 상세";service.reply(owner,room,question);
        var snapshot=history.prepare(owner,room,"그대로 더 추천");int last=snapshot.context().size()-2;
        assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());assertEquals(List.of(ref()),snapshot.context().get(last).externalReferences());assertEquals(question,snapshot.provenance().get(last).request());
        assertThrows(ChatException.class,()->RecommendationCriteria.from(List.of(genre()),snapshot.context(),"그대로 더 추천",ChatPlan.RecommendationMode.CONTINUE));
        verify(tool,times(1)).getExternal(eq(ref()),any(),any());verifyNoMoreInteractions(tool);verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }
    @Test void unavailableDetailRetainsActiveFiltersWithoutClaimingNewWorkFactsOrRetrying(){
        seed();when(tool.getExternal(eq(ref()),any(),any())).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.UNAVAILABLE,null,false));
        var turn=service.reply(owner,room,"첫 번째 작품 상세");assertTrue(turn.messages().get(1).text().contains("지금 함께 확인하지 못했어요"));assertFalse(turn.catalogGrounded());assertTrue(turn.messages().get(1).contents().isEmpty());
        var snapshot=history.prepare(owner,room,"그대로 더");int last=snapshot.context().size()-2;assertEquals(List.of(genre()),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.provenance().get(last).conditionOnly());
        verify(tool,times(1)).getExternal(eq(ref()),any(),any());verifyNoMoreInteractions(tool);
    }
    @Test void cancelledDetailCommitsNoNewStateAndForeignOrEmptyRoomsCannotBorrowFilters(){
        seed();var before=history.history(owner,room,null).messages();doThrow(new java.util.concurrent.CancellationException("synthetic")).when(tool).getExternal(eq(ref()),any(),any());
        assertThrows(java.util.concurrent.CancellationException.class,()->service.reply(owner,room,"첫 번째 작품 상세"));assertEquals(before,history.history(owner,room,null).messages());
        clearInvocations(client,tool);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"첫 번째 작품 상세")).status());verifyNoInteractions(client,tool);
        long isolated=history.create(owner).id();try{
            var turn=service.reply(owner,isolated,"첫 번째 작품 상세");assertTrue(turn.messages().get(1).contents().isEmpty());
            assertTrue(history.prepare(owner,isolated,"그대로").context().stream().allMatch(m->m.recommendationConditions()==null&&m.externalReferences().isEmpty()));verifyNoInteractions(tool);
        }finally{history.delete(owner,isolated);}
    }
}
