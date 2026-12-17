package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.tmdb.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.domain.FranchiseContext;
import com.example.recommend.chat.domain.RecommendationDisplay;
import com.example.recommend.domain.User;
import com.example.recommend.repository.UserRepository;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.*;
import org.springframework.transaction.annotation.*;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

@DataJpaTest(showSql=false,properties={"spring.jpa.hibernate.ddl-auto=create-drop","spring.jpa.database-platform=org.hibernate.dialect.H2Dialect","app.ai.enabled=true"})
@Import({ChatHistoryStore.class,ConversationService.class,ChatRouter.class,CatalogDetails.class,CatalogRecommendations.class,
    CatalogRetriever.class,CatalogToolService.class,ChatInteractionReader.class,ChatRequestLimiter.class,ExternalDiscoveryEnrichment.class,TrendingConversationTest.Dependencies.class})
@Transactional(propagation=Propagation.NOT_SUPPORTED)
class TrendingConversationTest {
    @TestConfiguration static class Dependencies{
        @Bean AiClient client(){return mock(AiClient.class);}
        @Bean TmdbCatalogTool tmdb(){return mock(TmdbCatalogTool.class);}
        @Bean AiProperties properties(){var p=new AiProperties();p.setEnabled(true);return p;}
    }
    @Autowired ConversationService service;@Autowired ChatHistoryStore history;@Autowired UserRepository users;
    @Autowired AiClient client;@Autowired TmdbCatalogTool tool;
    long owner,room;
    @BeforeEach void start(){
        reset(client,tool);owner=users.saveAndFlush(User.builder().email(UUID.randomUUID()+"@example.invalid").nickname("합성").password("synthetic-only").build()).getId();room=history.create(owner).id();
        when(client.classify(anyList(),any())).thenAnswer(call->{
            ((TurnBudget)call.getArgument(1)).consume(new ChatResponse.Usage(10,3,13));List<AiMessage> messages=call.getArgument(0);String question=messages.get(messages.size()-1).text();
            if(question.equals("첫 번째 줄거리"))return ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null));
            return ClassifierPlan.parseProvider(TrendingDiscoveryTest.wire(question.equals("위조")?"없는 출처":"인기","ANY",null,"NEW","WEEK",null,List.of(),null),messages);
        });
        when(tool.trending(any(),any(),any(),any())).thenReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.FOUND,List.of(TrendingDiscoveryTest.data(101,85)),Instant.EPOCH,false));
        when(tool.registered(any(),any())).thenReturn(Optional.empty());
    }
    @AfterEach void stop(){history.delete(owner,room);users.deleteById(owner);}
    @Test void collectionChoiceAndSecondMoviePlotResolveThroughOwnedHistory() {
        String wire = """
                {"composition":{"requests":[{"route":"COLLECTION","title":"스파이더맨"}],"comparison":false,
                "splitAfter":null,"presentation":null},"constraints":[]}
                """;
        doAnswer(call -> ClassifierPlan.parseProvider(wire, call.getArgument(0))).when(client).classify(anyList(), any());
        var raimi = new FranchiseContext.Choice(556, "Spider-Man Collection");
        var amazing = new FranchiseContext.Choice(125574, "The Amazing Spider-Man Collection");
        when(tool.searchCollections(eq("Spider-Man"), any(), any())).thenReturn(
                new TmdbHttpClient.SearchResults<>(TmdbHttpClient.Status.FOUND, List.of(amazing, raimi)));
        var question = service.reply(owner, room, "스파이더맨 시리즈 개봉순으로 보여줘");
        var choices = question.messages().get(1);
        assertNull(choices.recommendation());
        assertTrue(choices.text().contains("1. 스파이더맨 · 토비 맥과이어"));
        assertTrue(choices.text().contains("2. 어메이징 스파이더맨 · 앤드류 가필드"));
        verify(tool, never()).collectionParts(any(), any(), any());
        assertTrue(service.reply(owner, room, "9번").messages().get(1).text().contains("그 번호의 시리즈는 없어요"));

        var first = new ExternalWorkReference(TmdbMetadata.Media.MOVIE, 17, "첫 개봉", LocalDate.of(2012, 7, 1));
        var second = new ExternalWorkReference(TmdbMetadata.Media.MOVIE, 12, "두 번째 개봉", LocalDate.of(2014, 4, 1));
        var today = LocalDate.now(ZoneId.of("Asia/Seoul"));
        var releasedToday = new ExternalWorkReference(TmdbMetadata.Media.MOVIE, 19, "오늘 개봉", today);
        var tomorrow = new ExternalWorkReference(TmdbMetadata.Media.MOVIE, 20, "가까운 예정작", today.plusDays(1));
        var future = new ExternalWorkReference(TmdbMetadata.Media.MOVIE, 18, "나중 예정작", today.plusDays(10));
        when(tool.collectionParts(eq(amazing), any(), any())).thenReturn(new TmdbHttpClient.SearchResults<>(
                TmdbHttpClient.Status.FOUND, List.of(new TmdbHttpClient.CollectionPart(second, "두 번째 요약", ""),
                        new TmdbHttpClient.CollectionPart(future, "", ""), new TmdbHttpClient.CollectionPart(first, "첫 요약", "/first.jpg"),
                        new TmdbHttpClient.CollectionPart(tomorrow, "", ""), new TmdbHttpClient.CollectionPart(releasedToday, "", ""))));
        var list = service.reply(owner, room, "2번").messages().get(1);
        assertTrue(list.recommendation().releaseOrdered());
        assertEquals(List.of("첫 개봉", "두 번째 개봉", "오늘 개봉"),
                list.recommendation().works().stream().map(RecommendationDisplay.Work::title).toList());
        assertEquals(List.of(RecommendationDisplay.UpcomingWork.from(tomorrow), RecommendationDisplay.UpcomingWork.from(future)),
                list.recommendation().upcoming());
        assertTrue(list.text().contains("개봉 예정\n• " + tomorrow.title()));
        assertTrue(list.recommendation().note().contains("예정 날짜는 변경될 수 있어요"));
        assertEquals(list, history.history(owner, room, null).messages().get(5));
        assertEquals(List.of(first, second, releasedToday),
                history.prepare(owner, room, "두 번째 작품 줄거리").context().get(5).workReferences());
        assertThrows(ChatException.class, () -> history.prepare(owner + 1000, room, "두 번째 작품 줄거리"));

        var plot = new TmdbMetadata(TmdbMetadata.Media.MOVIE, second.tmdbId(), second.title(), "Part Two",
                "상세에서 확인한 두 번째 줄거리", false, second.releaseDate(), List.of(), null, List.of(), null,
                List.of(), List.of(), List.of(), false, "FEATURE", second.sourceUrl(), "ko-KR", Instant.EPOCH);
        when(tool.getExternal(eq(second), any(), any())).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND, plot, false));
        var followup = service.reply(owner, room, "두 번째 작품 줄거리 알려줘").messages().get(1);
        assertTrue(followup.text().contains("상세에서 확인한 두 번째 줄거리"));
        assertTrue(followup.text().contains(second.sourceUrl()));
        verify(tool).searchCollections(eq("Spider-Man"), any(), any());
        verify(tool).collectionParts(eq(amazing), any(), any());
        verify(tool).getExternal(eq(second), any(), any());
        verifyNoMoreInteractions(tool);
        verify(client, times(1)).classify(anyList(), any());
    }

    @Test void futureOnlyCollectionPersistsCardsWithoutCreatingAnyWorkSlots() {
        collectionPlan();
        var choice = new FranchiseContext.Choice(55, "별빛 Collection");
        var future = new ExternalWorkReference(TmdbMetadata.Media.MOVIE, 21, "별빛 새 편", LocalDate.of(2199, 1, 1));
        when(tool.searchCollections(eq("별빛"), any(), any())).thenReturn(
                new TmdbHttpClient.SearchResults<>(TmdbHttpClient.Status.FOUND, List.of(choice)));
        when(tool.collectionParts(eq(choice), any(), any())).thenReturn(new TmdbHttpClient.SearchResults<>(
                TmdbHttpClient.Status.FOUND, List.of(new TmdbHttpClient.CollectionPart(future, "", ""))));
        var answer = service.reply(owner, room, "별빛 시리즈 개봉순").messages().get(1);
        assertTrue(answer.recommendation().works().isEmpty());
        assertEquals(List.of(RecommendationDisplay.UpcomingWork.from(future)), answer.recommendation().upcoming());
        assertEquals(answer, history.history(owner, room, null).messages().get(1));
        assertTrue(history.prepare(owner, room, "첫 번째 작품 줄거리").context().get(1).workReferences().isEmpty());
        assertNull(service.reply(owner, room, "첫 번째 작품 줄거리 알려줘").messages().get(1).recommendation());
        verify(client, times(1)).classify(anyList(), any());
        verify(tool).searchCollections(eq("별빛"), any(), any());
        verify(tool).collectionParts(eq(choice), any(), any());
        verifyNoMoreInteractions(tool);
    }

    @Test void releasedCollectionLimitIsIndependentOfUpcomingCards() {
        collectionPlan();
        var choice = new FranchiseContext.Choice(55, "별빛 Collection");
        var parts = new ArrayList<TmdbHttpClient.CollectionPart>();
        for (int id = 14; id >= 1; id--) {
            var work = new ExternalWorkReference(TmdbMetadata.Media.MOVIE, id, "별빛 " + id, LocalDate.of(2000, 1, 1));
            parts.add(new TmdbHttpClient.CollectionPart(work, "", ""));
        }
        var future = new ExternalWorkReference(TmdbMetadata.Media.MOVIE, 21, "별빛 새 편", LocalDate.of(2199, 1, 1));
        parts.add(new TmdbHttpClient.CollectionPart(future, "", ""));
        when(tool.searchCollections(eq("별빛"), any(), any())).thenReturn(
                new TmdbHttpClient.SearchResults<>(TmdbHttpClient.Status.FOUND, List.of(choice)));
        when(tool.collectionParts(eq(choice), any(), any())).thenReturn(new TmdbHttpClient.SearchResults<>(
                TmdbHttpClient.Status.FOUND, parts));
        var display = service.reply(owner, room, "별빛 시리즈 개봉순").messages().get(1).recommendation();
        assertEquals(java.util.stream.IntStream.rangeClosed(1, 12).mapToObj(id -> "별빛 " + id).toList(),
                display.works().stream().map(RecommendationDisplay.Work::title).toList());
        assertEquals(List.of(RecommendationDisplay.UpcomingWork.from(future)), display.upcoming());
    }

    @Test void legacyVersionOneCardsAndFranchiseContextRestoreWithoutUpcomingField() {
        var display = RecommendationDisplay.decode("""
                {"version":1,"display":{"summary":"기존 카드","works":[{"title":"별빛","year":2000,
                "sourceUrl":"https://www.themoviedb.org/movie/21"}],"releaseOrdered":true}}
                """);
        var context = FranchiseContext.decode("""
                {"version":1,"context":{"choices":[],"works":[{"media":"MOVIE","tmdbId":21,
                "title":"별빛","releaseDate":"2000-01-01"}]}}
                """);
        assertTrue(display.matches(List.of(), List.of(), context));
        assertTrue(display.upcoming().isEmpty());
        assertTrue(context.upcoming().isEmpty());
    }

    private void collectionPlan() {
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.COLLECTION, ChatIntent.Media.ANY, "별빛", null, null)))
                .when(client).classify(anyList(), any());
    }

    @Test void externalTrendSlotsAndRenderedAnswerPersistAndSupportOwnerOnlyDetailFollowup(){
        var first=service.reply(owner,room,"요즘 인기 작품 추천");assertFalse(first.catalogGrounded());assertTrue(first.messages().get(1).contents().isEmpty());
        assertEquals(first.messages(),history.history(owner,room,null).messages());
        var snapshot=history.prepare(owner,room,"첫 번째 줄거리");var references=snapshot.context().get(1).externalReferences();assertEquals(1,references.size());assertEquals(101,references.get(0).tmdbId());
        when(tool.getExternal(eq(references.get(0)),any(),eq(Duration.ofSeconds(5)))).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,TrendingDiscoveryTest.data(101,85),true));
        var detail=service.reply(owner,room,"첫 번째 줄거리");assertTrue(detail.messages().get(1).text().contains("TMDB 외부 작품 상세"));
        assertTrue(detail.messages().get(1).contents().isEmpty());assertEquals(4,history.history(owner,room,null).messages().size());
        verify(tool).getExternal(eq(ExternalWorkReference.from(TrendingDiscoveryTest.data(101,85))),any(),any());
    }
    private void presentedDetailPlan(String source){
        doAnswer(call->{
            ((TurnBudget)call.getArgument(1)).consume(new ChatResponse.Usage(10,3,13));
            return new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null)),
                    false,List.of(),null,null,null,new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,true,source));
        }).when(client).classify(anyList(),any());
    }
    private TmdbMetadata plotData(){
        var old=TrendingDiscoveryTest.data(101,85);
        return new TmdbMetadata(old.media(),old.tmdbId(),old.title(),old.originalTitle(),"ENDING_SECRET "+"긴 원문이다. ".repeat(70),false,
                old.releaseDate(),old.genres(),old.runtimeMinutes(),old.episodeRuntimeMinutes(),old.posterPath(),old.cast(),old.directors(),old.creators(),
                old.creditsAvailable(),old.directorScope(),old.sourceUrl(),old.requestedLanguage(),old.fetchedAt());
    }
    @Test void ownedExternalDetailHonorsExplicitPresentationInBothReplyAndPersistedHistory(){
        service.reply(owner,room,"인기 작품 추천");var ref=ExternalWorkReference.from(plotData());
        String question="첫 번째 작품 줄거리만 짧게 스포일러 없이";presentedDetailPlan("줄거리만 짧게 스포일러 없이");
        when(tool.getExternal(eq(ref),any(),eq(Duration.ofSeconds(5)))).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,plotData(),true));
        var turn=service.reply(owner,room,question);String text=turn.messages().get(1).text();
        assertTrue(text.contains("원문 줄거리는 생략"));assertFalse(text.contains("ENDING_SECRET"));assertFalse(text.contains("TMDB 장르:"));
        assertTrue(text.contains(ref.sourceUrl()));assertFalse(turn.catalogGrounded());assertTrue(turn.messages().get(1).contents().isEmpty());
        assertEquals(turn.messages(),history.history(owner,room,null).messages().subList(2,4));
        var next=history.prepare(owner,room,"더 설명해줘").context();assertEquals(List.of(ref),next.get(next.size()-2).externalReferences());assertTrue(next.get(next.size()-2).contentIds().isEmpty());
        verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);
        verify(tool,times(1)).getExternal(eq(ref),any(),any());verify(tool,never()).discover(any(),any(),any());verify(tool,never()).findTitle(any(),any(),any());
    }
    @Test void presentedExternalDetailStillRejectsForgedSourceWrongOwnerAndCrossRoomSlots(){
        service.reply(owner,room,"인기 작품 추천");var before=history.history(owner,room,null).messages();clearInvocations(client,tool);
        String question="첫 번째 작품 줄거리만 짧게 스포일러 없이";presentedDetailPlan("이전 턴의 없는 출처");
        assertThrows(ChatException.class,()->service.reply(owner,room,question));assertEquals(before,history.history(owner,room,null).messages());verifyNoInteractions(tool);
        presentedDetailPlan("줄거리만 짧게 스포일러 없이");clearInvocations(client);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,question)).status());verifyNoInteractions(client,tool);
        long isolated=history.create(owner).id();
        try{var turn=service.reply(owner,isolated,question);assertTrue(turn.messages().get(1).contents().isEmpty());assertFalse(turn.messages().get(1).text().contains("TMDB 외부 작품 상세"));
            assertTrue(history.prepare(owner,isolated,"다시").context().stream().allMatch(m->m.externalReferences().isEmpty()));verifyNoInteractions(tool);
        }finally{history.delete(owner,isolated);}
    }
    @Test void presentedExternalDetailCancellationIsAtomicAndChangedIdentityCannotLeakPlot(){
        service.reply(owner,room,"인기 작품 추천");var before=history.history(owner,room,null).messages();var ref=ExternalWorkReference.from(plotData());
        String question="첫 번째 작품 줄거리만 짧게 스포일러 없이";presentedDetailPlan("줄거리만 짧게 스포일러 없이");
        doThrow(new java.util.concurrent.CancellationException("synthetic")).when(tool).getExternal(eq(ref),any(),any());
        assertThrows(java.util.concurrent.CancellationException.class,()->service.reply(owner,room,question));assertEquals(before,history.history(owner,room,null).messages());
        var mismatched=TrendingDiscoveryTest.data(102,85);
        doReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,mismatched,true)).when(tool).getExternal(eq(ref),any(),any());
        var denied=service.reply(owner,room,question);assertTrue(denied.messages().get(1).text().contains("지금 함께 확인하지 못했어요"));assertFalse(denied.messages().get(1).text().contains("ENDING_SECRET"));
        assertTrue(denied.messages().get(1).contents().isEmpty());assertFalse(denied.catalogGrounded());verify(tool,times(2)).getExternal(eq(ref),any(),any());
        verify(client,times(3)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }
    private void presentedTitlePlan(String source){
        doAnswer(call->{
            ((TurnBudget)call.getArgument(1)).consume(new ChatResponse.Usage(10,3,13));
            return new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,plotData().title(),null,null)),
                    false,List.of(),null,null,null,new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,true,source));
        }).when(client).classify(anyList(),any());
    }
    @Test void explicitTitlePresentationFlowsThroughCatalogMissToExternalHistoryAndOwnedFollowup(){
        var data=plotData();var ref=ExternalWorkReference.from(data);String source="줄거리만 짧게 스포일러 없이";
        presentedTitlePlan(source);when(tool.findTitle(eq(data.title()),any(),eq(Duration.ofSeconds(5))))
                .thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data)));
        var first=service.reply(owner,room,"「"+data.title()+"」 "+source);String text=first.messages().get(1).text();
        assertTrue(text.contains("TMDB 외부 작품 상세"));assertTrue(text.contains("원문 줄거리는 생략"));assertFalse(text.contains("ENDING_SECRET"));assertTrue(text.contains(ref.sourceUrl()));
        assertFalse(first.catalogGrounded());assertTrue(first.messages().get(1).contents().isEmpty());assertEquals(first.messages(),history.history(owner,room,null).messages());
        var snapshot=history.prepare(owner,room,"첫 번째 "+source);assertEquals(List.of(ref),snapshot.context().get(1).externalReferences());assertTrue(snapshot.context().get(1).contentIds().isEmpty());
        presentedDetailPlan(source);when(tool.getExternal(eq(ref),any(),eq(Duration.ofSeconds(5)))).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,data,true));
        var second=service.reply(owner,room,"첫 번째 "+source);assertFalse(second.messages().get(1).text().contains("ENDING_SECRET"));assertTrue(second.messages().get(1).text().contains("원문 줄거리는 생략"));
        assertEquals(4,history.history(owner,room,null).messages().size());verify(tool,times(1)).findTitle(eq(data.title()),any(),any());verify(tool,times(1)).getExternal(eq(ref),any(),any());verifyNoMoreInteractions(tool);
        verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }
    @Test void presentedCountOneKeepsBothAmbiguousTitleSlotsWithoutPlotOrCatalogCards(){
        String source="줄거리만 짧게 스포일러 없이";presentedTitlePlan(source);var data=plotData();
        var other=new TmdbMetadata(data.media(),102,data.title(),data.originalTitle(),"ENDING_SECRET_OTHER",false,
                java.time.LocalDate.of(2021,1,1),data.genres(),data.runtimeMinutes(),data.episodeRuntimeMinutes(),data.posterPath(),data.cast(),data.directors(),data.creators(),
                data.creditsAvailable(),data.directorScope(),"https://www.themoviedb.org/movie/102",data.requestedLanguage(),data.fetchedAt());
        when(tool.findTitle(eq(data.title()),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data,other)));
        var turn=service.reply(owner,room,data.title()+" "+source);String text=turn.messages().get(1).text();
        assertTrue(text.contains("여러 개"));assertTrue(text.contains("1. "));assertTrue(text.contains("2. "));assertFalse(text.contains("ENDING_SECRET"));assertFalse(turn.catalogGrounded());assertTrue(turn.messages().get(1).contents().isEmpty());
        var saved=history.prepare(owner,room,"두 번째 상세").context().get(1);assertEquals(List.of(ExternalWorkReference.from(data),ExternalWorkReference.from(other)),saved.externalReferences());assertTrue(saved.contentIds().isEmpty());
        verify(tool,times(1)).findTitle(eq(data.title()),any(),any());verifyNoMoreInteractions(tool);verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }
    @Test void presentedTitleStillChecksOwnerCurrentSourceAndWholeQuotedTitleBeforeSearching(){
        String source="줄거리만 짧게 스포일러 없이";String question=plotData().title()+" "+source;presentedTitlePlan(source);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,question)).status());verifyNoInteractions(client,tool);
        presentedTitlePlan("없는 출처");assertThrows(ChatException.class,()->service.reply(owner,room,question));assertTrue(history.history(owner,room,null).messages().isEmpty());verifyNoInteractions(tool);
        presentedTitlePlan(source);var denied=service.reply(owner,room,"「"+plotData().title()+" 속편」 "+source);
        assertTrue(denied.messages().get(1).text().contains("제목의 범위"));assertTrue(denied.messages().get(1).contents().isEmpty());
        assertTrue(history.prepare(owner,room,"다시").context().stream().allMatch(m->m.externalReferences().isEmpty()));verifyNoInteractions(tool);
    }
    @Test void presentedTitleCancellationCommitsNothingAndUnavailableLookupDoesNotRetry(){
        String source="줄거리만 짧게 스포일러 없이";String question=plotData().title()+" "+source;presentedTitlePlan(source);
        doThrow(new java.util.concurrent.CancellationException("synthetic")).when(tool).findTitle(eq(plotData().title()),any(),any());
        assertThrows(java.util.concurrent.CancellationException.class,()->service.reply(owner,room,question));assertTrue(history.history(owner,room,null).messages().isEmpty());
        doReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.UNAVAILABLE,List.of())).when(tool).findTitle(eq(plotData().title()),any(),any());
        var turn=service.reply(owner,room,question);assertTrue(turn.messages().get(1).text().contains("지금 완료하지 못했어요"));assertFalse(turn.catalogGrounded());assertTrue(turn.messages().get(1).contents().isEmpty());
        assertTrue(history.prepare(owner,room,"다시").context().stream().allMatch(m->m.externalReferences().isEmpty()));
        verify(tool,times(2)).findTitle(eq(plotData().title()),any(),any());verifyNoMoreInteractions(tool);verify(client,times(2)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }
    private void presentedDiscoveryPlan(String mode,int count,String source,List<RecommendationConstraint> constraints){
        doAnswer(call->{
            ((TurnBudget)call.getArgument(1)).consume(new ChatResponse.Usage(10,3,13));
            return new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY)),false,constraints,null,
                    ChatPlan.RecommendationMode.valueOf(mode),null,new ResponsePresentation(count,ResponsePresentation.Focus.PLOT,true,true,source));
        }).when(client).classify(anyList(),any());
    }
    private TmdbMetadata discoveryWork(long id,int minutes){
        return new TmdbMetadata(TmdbMetadata.Media.MOVIE,id,"요리 작품"+id,"Cooking","요리 ENDING_SECRET 내용을 다룬다.",false,
                java.time.LocalDate.of(2020,1,1),List.of("Drama"),minutes,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN",
                "https://www.themoviedb.org/movie/"+id,"ko-KR",Instant.EPOCH);
    }
    @Test void presentedDiscoveryStoresOnlyTheShownSlotAndKeepsTheCurrentReleasedConditionState(){
        seedOldGenre();String source="한 편만 줄거리만 짧게 스포일러 없이";
        presentedDiscoveryPlan("RESET",1,source,List.of(cooking()));var first=discoveryWork(77,90);var hidden=discoveryWork(78,85);
        when(tool.discover(eq("요리"),any(),eq(Duration.ofSeconds(5)))).thenReturn(List.of(first,hidden));
        var turn=service.reply(owner,room,"장르 제한은 풀고 요리 "+source);String text=turn.messages().get(1).text();
        assertTrue(text.contains(first.title()));assertFalse(text.contains(hidden.title()));assertFalse(text.contains("ENDING_SECRET"));assertTrue(text.contains("원문 줄거리는 생략"));
        assertTrue(turn.messages().get(1).contents().isEmpty());assertFalse(turn.catalogGrounded());assertEquals(turn.messages(),history.history(owner,room,null).messages().subList(2,4));
        var snapshot=history.prepare(owner,room,"그대로 더 추천");int last=snapshot.context().size()-2;
        assertEquals(List.of(ExternalWorkReference.from(first)),snapshot.context().get(last).externalReferences());assertTrue(snapshot.context().get(last).contentIds().isEmpty());
        assertEquals(List.of(cooking()),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.provenance().get(last).conditionOnly());
        catalogPlan("CONTINUE",List.of(new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of())));
        var before=history.history(owner,room,null).messages();assertThrows(ChatException.class,()->service.reply(owner,room,"그대로 더 추천"));assertEquals(before,history.history(owner,room,null).messages());
        verify(tool,times(1)).discover(eq("요리"),any(),any());verifyNoMoreInteractions(tool);verify(client,never()).recommendWithTools(anyList(),any(),any());
    }
    @Test void undisplayedDiscoveryCandidateCannotBeReferencedAndOwnersAndRoomsRemainIsolated(){
        String source="한 편만 줄거리만 짧게 스포일러 없이";presentedDiscoveryPlan("NEW",1,source,List.of(cooking()));
        when(tool.discover(eq("요리"),any(),any())).thenReturn(List.of(discoveryWork(77,90),discoveryWork(78,85)));
        service.reply(owner,room,"요리 "+source);clearInvocations(client,tool);
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,2,null))).when(client).classify(anyList(),any());
        var denied=service.reply(owner,room,"두 번째 상세");assertTrue(denied.messages().get(1).text().contains("외부 작품이 1개"));assertTrue(denied.messages().get(1).text().contains("2번째 작품은 없어요"));assertTrue(denied.messages().get(1).contents().isEmpty());verifyNoInteractions(tool);
        clearInvocations(client);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"첫 번째 상세")).status());verifyNoInteractions(client,tool);
        long isolated=history.create(owner).id();try{
            var turn=service.reply(owner,isolated,"첫 번째 상세");assertTrue(turn.messages().get(1).contents().isEmpty());
            assertTrue(history.prepare(owner,isolated,"다시").context().stream().allMatch(m->m.externalReferences().isEmpty()));verifyNoInteractions(tool);
        }finally{history.delete(owner,isolated);}
    }
    @Test void presentedDiscoveryFiltersRuntimeBeforeCountAndReportsTheUnfilledRequestWithoutRelaxingIt(){
        String source="세 편만 짧게 스포일러 없이";var minutes=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        presentedDiscoveryPlan("NEW",3,source,List.of(cooking(),minutes));var valid=discoveryWork(78,85);
        when(tool.discover(eq("요리"),any(),any())).thenReturn(List.of(discoveryWork(77,150),valid));
        var turn=service.reply(owner,room,"요리 90분 이하 "+source);String text=turn.messages().get(1).text();
        assertTrue(text.contains(valid.title()));assertFalse(text.contains("요리 작품77"));assertTrue(text.contains("조건 일치 후보는 1편"));assertTrue(text.contains("조건을 완화하지 않았어요"));assertFalse(text.contains("ENDING_SECRET"));
        var next=history.prepare(owner,room,"그대로").context();assertEquals(List.of(ExternalWorkReference.from(valid)),next.get(1).externalReferences());assertEquals(List.of(cooking(),minutes),next.get(1).recommendationConditions());
        assertTrue(turn.messages().get(1).contents().isEmpty());assertFalse(turn.catalogGrounded());verify(tool,times(1)).discover(eq("요리"),any(),any());verifyNoMoreInteractions(tool);
        verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }
    @Test void presentedDiscoveryRejectsForgedSourceAndCancellationDoesNotCommitANewCheckpoint(){
        seedOldGenre();var before=history.history(owner,room,null).messages();String source="한 편만 짧게 스포일러 없이";
        presentedDiscoveryPlan("RESET",1,"없는 출처",List.of(cooking()));assertThrows(ChatException.class,()->service.reply(owner,room,"요리 "+source));verifyNoInteractions(tool);assertEquals(before,history.history(owner,room,null).messages());
        presentedDiscoveryPlan("RESET",1,source,List.of(cooking()));when(tool.discover(eq("요리"),any(),any())).thenThrow(new java.util.concurrent.CancellationException("synthetic"));
        assertThrows(java.util.concurrent.CancellationException.class,()->service.reply(owner,room,"요리 "+source));assertEquals(before,history.history(owner,room,null).messages());
        verify(tool,times(1)).discover(eq("요리"),any(),any());verifyNoMoreInteractions(tool);verify(client,never()).recommendWithTools(anyList(),any(),any());
    }
    @Test void ordinalRecoveryPersistsNoSlotsAndCorrectedRequestRechecksTheOriginalExternalWork(){
        var first=TrendingDiscoveryTest.data(101,85);var second=TrendingDiscoveryTest.data(102,90);
        when(tool.trending(any(),any(),any(),any())).thenReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.FOUND,List.of(first,second),Instant.EPOCH,false));
        service.reply(owner,room,"인기 작품 추천");
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,3,null))).when(client).classify(anyList(),any());
        var recovery=service.reply(owner,room,"세 번째 상세");String text=recovery.messages().get(1).text();assertTrue(text.contains("외부 작품이 2개"));assertTrue(text.contains("1~2번째"));assertFalse(text.contains("ID"));
        assertFalse(recovery.catalogGrounded());assertTrue(recovery.messages().get(1).contents().isEmpty());assertEquals(recovery.messages(),history.history(owner,room,null).messages().subList(2,4));
        var before=history.prepare(owner,room,"그 답변의 두 번째 상세").context();assertEquals(2,before.get(1).externalReferences().size());assertTrue(before.get(3).externalReferences().isEmpty());assertTrue(before.get(3).contentIds().isEmpty());
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,2,2,null))).when(client).classify(anyList(),any());
        var ref=ExternalWorkReference.from(second);when(tool.getExternal(eq(ref),any(),eq(Duration.ofSeconds(5)))).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,second,true));
        var detail=service.reply(owner,room,"그 답변의 두 번째 상세");assertTrue(detail.messages().get(1).text().contains(second.sourceUrl()));assertTrue(detail.messages().get(1).contents().isEmpty());assertFalse(detail.catalogGrounded());
        assertEquals(6,history.history(owner,room,null).messages().size());verify(tool,times(1)).getExternal(eq(ref),any(),any());verify(tool,never()).findTitle(any(),any(),any());verify(tool,never()).discover(any(),any(),any());
        verify(client,times(3)).classify(anyList(),any());verifyNoMoreInteractions(client);
    }
    @Test void ordinalRecoveryCannotRevealAnotherRoomsCountAndCancellationSavesNothing(){
        service.reply(owner,room,"인기 작품 추천");var before=history.history(owner,room,null).messages();clearInvocations(client,tool);
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"세 번째 상세")).status());verifyNoInteractions(client,tool);
        doThrow(new java.util.concurrent.CancellationException("synthetic")).when(client).classify(anyList(),any());
        assertThrows(java.util.concurrent.CancellationException.class,()->service.reply(owner,room,"세 번째 상세"));assertEquals(before,history.history(owner,room,null).messages());verifyNoInteractions(tool);
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,3,null))).when(client).classify(anyList(),any());
        long isolated=history.create(owner).id();try{
            var result=service.reply(owner,isolated,"세 번째 상세");assertTrue(result.messages().get(1).text().contains("어떤 작품"));assertFalse(result.messages().get(1).text().contains("1번째"));
            assertTrue(history.prepare(owner,isolated,"다시").context().stream().allMatch(m->m.externalReferences().isEmpty()&&m.contentIds().isEmpty()));verifyNoInteractions(tool);
        }finally{history.delete(owner,isolated);}
    }
    @Test void wrongOwnerAndForgedPlanCannotReachTrendToolOrAppendMessages(){
        assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"요즘 인기 작품")).status());verifyNoInteractions(client,tool);
        assertThrows(ChatException.class,()->service.reply(owner,room,"위조"));verifyNoInteractions(tool);assertTrue(history.history(owner,room,null).messages().isEmpty());
    }
    @Test void unavailableTrendPersistsOnlyExplicitFailureWithoutCatalogCardsOrExternalSlots(){
        when(tool.trending(any(),any(),any(),any())).thenReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.UNAVAILABLE,List.of(),null,false));
        var turn=service.reply(owner,room,"인기 작품 추천");assertTrue(turn.messages().get(1).text().contains("동의 전"));
        assertEquals(turn.messages(),history.history(owner,room,null).messages());assertTrue(history.prepare(owner,room,"다시").context().get(1).externalReferences().isEmpty());
        verify(client).classify(anyList(),any());verifyNoMoreInteractions(client);verify(tool,never()).findTitle(any(),any(),any());
    }

    private RecommendationConstraint cooking(){return new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC,"요리","요리",List.of("요리"));}
    private TmdbMetadata cookingData(){return new TmdbMetadata(TmdbMetadata.Media.MOVIE,77,"요리 이야기","Cooking","요리사가 요리하는 이야기",false,
            java.time.LocalDate.of(2020,1,1),List.of("Drama"),90,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN",
            "https://www.themoviedb.org/movie/77","ko-KR",Instant.EPOCH);}
    private void catalogPlan(String mode,List<RecommendationConstraint> constraints){
        doReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY)),
                false,constraints,null,ChatPlan.RecommendationMode.valueOf(mode))).when(client).classify(anyList(),any());
    }
    private void seedOldGenre(){
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        var state=com.example.recommend.chat.domain.RecommendationProvenance.conditionState("코미디 추천",List.of(genre));
        history.complete(owner,room,history.prepare(owner,room,"코미디 추천"),"코미디 추천",new ChatResponse("카탈로그 후보 없음",null,false,List.of(),state));
    }
    private com.example.recommend.chat.dto.ConversationDtos.Turn externalCooking(){
        catalogPlan("RESET",List.of(cooking()));doReturn(List.of(cookingData())).when(tool).discover(eq("요리"),any(),any());
        return service.reply(owner,room,"장르 제한은 풀고 요리 관련 추천");
    }
    @Test void externalFallbackRetainsReleasedConditionsAndRejectsResurrectionAtomically(){
        seedOldGenre();var reply=externalCooking();assertFalse(reply.catalogGrounded());assertTrue(reply.messages().get(1).contents().isEmpty());
        var snapshot=history.prepare(owner,room,"그대로 더 추천");int last=snapshot.context().size()-2;var message=snapshot.context().get(last);
        assertEquals(List.of(cooking()),message.recommendationConditions());assertEquals(List.of(ExternalWorkReference.from(cookingData())),message.externalReferences());
        assertTrue(message.contentIds().isEmpty());assertTrue(snapshot.provenance().get(last).conditionOnly());
        var before=history.history(owner,room,null).messages();
        catalogPlan("CONTINUE",List.of(new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of())));
        assertThrows(ChatException.class,()->service.reply(owner,room,"그대로 더 추천"));assertEquals(before,history.history(owner,room,null).messages());
        verify(tool,times(1)).discover(eq("요리"),any(),any());verify(client,never()).recommendWithTools(anyList(),any(),any());
    }
    @Test void externalCheckpointSupportsOwnedDetailWithoutInventingCatalogCards(){
        externalCooking();var ref=ExternalWorkReference.from(cookingData());
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null)));
        when(tool.getExternal(eq(ref),any(),any())).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,cookingData(),true));
        var detail=service.reply(owner,room,"첫 번째 줄거리");assertFalse(detail.catalogGrounded());assertTrue(detail.messages().get(1).contents().isEmpty());
        assertTrue(detail.messages().get(1).text().contains("요리사가 요리하는 이야기"));
        assertEquals(detail.messages(),history.history(owner,room,null).messages().subList(2,4));
        verify(tool,times(1)).discover(eq("요리"),any(),any());verify(tool,times(1)).getExternal(eq(ref),any(),any());
    }
    @Test void cancelledDiscoveryDoesNotCommitTheNewStateAndRoomsRemainIsolated(){
        seedOldGenre();var before=history.history(owner,room,null).messages();catalogPlan("RESET",List.of(cooking()));
        when(tool.discover(eq("요리"),any(),any())).thenThrow(new java.util.concurrent.CancellationException("synthetic"));
        assertThrows(java.util.concurrent.CancellationException.class,()->service.reply(owner,room,"장르 제한은 풀고 요리 관련 추천"));
        assertEquals(before,history.history(owner,room,null).messages());
        var context=history.prepare(owner,room,"그대로").context();assertEquals("comedy",context.get(context.size()-2).recommendationConditions().get(0).value());
        externalCooking();long isolated=history.create(owner).id();
        try{assertEquals(1,history.prepare(owner,isolated,"그대로").context().size());}finally{history.delete(owner,isolated);}
        clearInvocations(client,tool);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"그대로")).status());
        verifyNoInteractions(client,tool);
    }
    @Test void retainedExternalStateDoesNotAuthorizePrivateRationaleHistoryOnlySearchOrCatalogIds(){
        externalCooking();when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,0,null)));
        var denied=service.reply(owner,room,"그걸 추천한 이유");assertTrue(denied.messages().get(1).contents().isEmpty());assertTrue(denied.messages().get(1).text().contains("외부"));
        catalogPlan("CONTINUE",List.of(cooking()));var noSearch=service.reply(owner,room,"같은 조건으로 더 추천");
        assertTrue(noSearch.messages().get(1).contents().isEmpty());var snapshot=history.prepare(owner,room,"그중에서 골라줘");int last=snapshot.context().size()-2;
        assertEquals(List.of(cooking()),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).externalReferences().isEmpty());
        catalogPlan("CONTINUE",List.of(new RecommendationConstraint(RecommendationConstraint.Kind.REFERENCE,"ONLY_LAST","그중",List.of())));
        var missing=service.reply(owner,room,"그중에서 골라줘");assertTrue(missing.messages().get(1).contents().isEmpty());
        verify(tool,times(1)).discover(eq("요리"),any(),any());verify(tool,never()).getExternal(any(),any(),any());
        verify(client,never()).recommendWithTools(anyList(),any(),any());verify(client,never()).justify(anyString(),anyString(),any(),any());
    }

    private void trendPlan(String mode,List<RecommendationConstraint> constraints){
        doAnswer(call->{
            ((TurnBudget)call.getArgument(1)).consume(new ChatResponse.Usage(10,3,13));
            return ClassifierPlan.parseProvider(TrendingDiscoveryTest.wire("인기","ANY",null,mode,"WEEK",null,constraints,null),call.getArgument(0));
        }).when(client).classify(anyList(),any());
    }
    @Test void newTrendWithNoEligibleCandidateReplacesOldFilterState(){
        seedOldGenre();var drama=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"drama","드라마",List.of());
        trendPlan("NEW",List.of(drama));var result=service.reply(owner,room,"드라마 인기 추천");
        assertFalse(result.catalogGrounded());assertTrue(result.messages().get(1).contents().isEmpty());
        var snapshot=history.prepare(owner,room,"같은 조건으로 더");int last=snapshot.context().size()-2;
        assertEquals(List.of(drama),snapshot.context().get(last).recommendationConditions());assertTrue(snapshot.context().get(last).externalReferences().isEmpty());
        assertTrue(snapshot.provenance().get(last).conditionOnly());var before=history.history(owner,room,null).messages();
        catalogPlan("CONTINUE",List.of(new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of())));
        assertThrows(ChatException.class,()->service.reply(owner,room,"같은 조건으로 더"));assertEquals(before,history.history(owner,room,null).messages());
        verify(tool,times(1)).trending(any(),any(),any(),any());verify(client,never()).recommendWithTools(anyList(),any(),any());
    }
    @Test void trendResetKeepsEmptyFiltersWithExternalDetailsAndPreventsOlderGenreRevival(){
        seedOldGenre();trendPlan("RESET",List.of());var result=service.reply(owner,room,"조건 전부 풀고 인기 작품 추천");
        assertTrue(result.messages().get(1).contents().isEmpty());var snapshot=history.prepare(owner,room,"첫 번째 줄거리");int last=snapshot.context().size()-2;
        assertEquals(List.of(),snapshot.context().get(last).recommendationConditions());assertEquals(1,snapshot.context().get(last).externalReferences().size());
        var reference=snapshot.context().get(last).externalReferences().get(0);
        doReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null))).when(client).classify(anyList(),any());
        doReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,TrendingDiscoveryTest.data(101,85),true)).when(tool).getExternal(eq(reference),any(),any());
        var detail=service.reply(owner,room,"첫 번째 줄거리");assertTrue(detail.messages().get(1).contents().isEmpty());assertTrue(detail.messages().get(1).text().contains("TMDB 외부 작품 상세"));
        catalogPlan("CONTINUE",List.of(new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of())));
        var before=history.history(owner,room,null).messages();assertThrows(ChatException.class,()->service.reply(owner,room,"같은 조건으로 더"));
        assertEquals(before,history.history(owner,room,null).messages());verify(tool,times(1)).trending(any(),any(),any(),any());verify(tool,times(1)).getExternal(eq(reference),any(),any());
    }
    @Test void reportedUnavailableTrendKeepsNewFiltersButCancellationCommitsNothing(){
        seedOldGenre();trendPlan("RESET",List.of());var before=history.history(owner,room,null).messages();
        doThrow(new java.util.concurrent.CancellationException("synthetic")).when(tool).trending(any(),any(),any(),any());
        assertThrows(java.util.concurrent.CancellationException.class,()->service.reply(owner,room,"조건 전부 풀고 인기 작품"));
        assertEquals(before,history.history(owner,room,null).messages());
        var drama=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"drama","드라마",List.of());trendPlan("NEW",List.of(drama));
        doReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.UNAVAILABLE,List.of(),null,false)).when(tool).trending(any(),any(),any(),any());
        var reply=service.reply(owner,room,"드라마 인기 작품");assertTrue(reply.messages().get(1).text().contains("동의 전"));
        var context=history.prepare(owner,room,"그대로 더").context();assertEquals(List.of(drama),context.get(context.size()-2).recommendationConditions());
        catalogPlan("CONTINUE",List.of(new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of())));
        var saved=history.history(owner,room,null).messages();assertThrows(ChatException.class,()->service.reply(owner,room,"그대로 더"));assertEquals(saved,history.history(owner,room,null).messages());
        verify(tool,times(2)).trending(any(),any(),any(),any());verify(tool,never()).discover(any(),any(),any());verify(client,never()).recommendWithTools(anyList(),any(),any());
    }
    @Test void unsupportedTrendDoesNotOverwriteEffectiveFiltersAndRoomsRemainIsolated(){
        seedOldGenre();trendPlan("NEW",List.of(cooking()));var reply=service.reply(owner,room,"요리 인기 추천");
        assertTrue(reply.messages().get(1).contents().isEmpty());var snapshot=history.prepare(owner,room,"그대로");int last=snapshot.context().size()-2;
        assertNull(snapshot.context().get(last).recommendationConditions());
        assertEquals("comedy",snapshot.context().stream().filter(m->m.recommendationConditions()!=null).reduce((a,b)->b).orElseThrow().recommendationConditions().get(0).value());
        verifyNoInteractions(tool);long isolated=history.create(owner).id();
        try{assertEquals(1,history.prepare(owner,isolated,"그대로").context().size());}finally{history.delete(owner,isolated);}
        clearInvocations(client,tool);assertEquals(404,assertThrows(ChatException.class,()->service.reply(Long.MAX_VALUE,room,"인기 추천")).status());verifyNoInteractions(client,tool);
    }
}
