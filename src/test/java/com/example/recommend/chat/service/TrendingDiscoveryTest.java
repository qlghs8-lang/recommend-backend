package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.tmdb.*;
import com.example.recommend.chat.domain.ExternalWorkReference;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.ObjectProvider;
import tools.jackson.databind.json.JsonMapper;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

/** Fixed semantic plans through the real parser/router/renderer; no claim of live model understanding. */
class TrendingDiscoveryTest {
    static final JsonMapper JSON=JsonMapper.builder().build();
    AiClient client=mock(AiClient.class);CatalogRecommendations rec=mock(CatalogRecommendations.class);
    CatalogDetails details=mock(CatalogDetails.class);ChatInteractionReader lists=mock(ChatInteractionReader.class);
    TmdbCatalogTool tool=mock(TmdbCatalogTool.class);ExternalDiscoveryEnrichment discovery=new ExternalDiscoveryEnrichment(tool);
    ChatRouter router;
    @BeforeEach void start(){
        @SuppressWarnings("unchecked") ObjectProvider<ExternalDiscoveryEnrichment> provider=mock(ObjectProvider.class);
        when(provider.getIfAvailable()).thenReturn(discovery);router=new ChatRouter(client,rec,lists,details,new AiProperties(),null,null,null,provider);
        when(tool.registered(any(),any())).thenReturn(Optional.empty());
    }
    static String wire(String source,String media,String mediaSource,String mode,String window,String windowSource,List<RecommendationConstraint> constraints,ResponsePresentation presentation){
        var op=new LinkedHashMap<String,Object>();op.put("route","TRENDING");op.put("mode",mode);op.put("media",media);op.put("mediaSource",mediaSource);
        op.put("window",window);op.put("windowSource",windowSource);op.put("source",source);
        var composition=new LinkedHashMap<String,Object>();composition.put("requests",List.of(op));composition.put("comparison",false);composition.put("splitAfter",null);
        var root=new LinkedHashMap<String,Object>();root.put("composition",composition);root.put("constraints",constraints);root.put("presentation",presentation);
        return JSON.writeValueAsString(root);
    }
    static List<AiMessage> context(String question){return List.of(new AiMessage(AiMessage.Role.USER,question));}
    void classify(String wire){doAnswer(c->{((TurnBudget)c.getArgument(1)).consume(new com.example.recommend.chat.dto.ChatResponse.Usage(10,3,13));return ClassifierPlan.parseProvider(wire,c.getArgument(0));}).when(client).classify(anyList(),any());}
    @Test void defaultWeeklyAndExplicitDailyRequestsReachTrendToolWithoutTitleSearchOrGeneration(){
        for(String question:List.of("요즘 볼 만한 거 인기 있는 걸로","최근 관심이 몰리는 영화 골라줘","what is trending to watch?")){
            classify(wire(question,"ANY",null,"NEW","WEEK",null,List.of(),null));
            when(tool.trending(any(),eq(TrendingDiscovery.Window.WEEK),any(),any())).thenReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.FOUND,List.of(data(101,85)),Instant.EPOCH,false));
            var reply=router.reply(7,context(question));assertTrue(reply.message().contains("week(주간)"));assertFalse(reply.message().contains("제목이나"));
            assertFalse(reply.catalogGrounded());assertTrue(reply.contentIds().isEmpty());assertEquals(101,reply.externalReferences().get(0).tmdbId());assertEquals(13,reply.usage().totalTokens());
        }
        String question="오늘 영화 트렌드";classify(wire("트렌드","MOVIE","영화","NEW","DAY","오늘",List.of(),null));
        when(tool.trending(eq(ChatIntent.Media.MOVIE),eq(TrendingDiscovery.Window.DAY),any(),any())).thenReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.FOUND,List.of(data(101,85)),Instant.EPOCH,true));
        var reply=router.reply(7,context(question));assertTrue(reply.message().contains("day(일간)"));assertTrue(reply.message().contains("캐시"));assertTrue(reply.message().contains("KST"));
        verifyNoInteractions(rec,details,lists);verify(client,times(4)).classify(anyList(),any());verifyNoMoreInteractions(client);
        verify(tool,never()).findTitle(any(),any(),any());verify(tool,never()).discover(any(),any(),any());
    }
    @Test void filtersRemainMandatoryAndExplicitSingleSpoilerFreePresentationIsHonored(){
        String q="요즘 인기 영화 90분 이하 한 편만 스포일러 없이";
        var constraint=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        var display=new ResponsePresentation(1,ResponsePresentation.Focus.FULL,true,true,"한 편만 스포일러 없이");
        classify(wire("인기","MOVIE","영화","NEW","WEEK",null,List.of(constraint),display));
        when(tool.trending(any(),any(),any(),any())).thenReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.FOUND,List.of(data(102,120),data(101,85)),Instant.EPOCH,false));
        var reply=router.reply(7,context(q));assertEquals(List.of(101L),reply.externalReferences().stream().map(ExternalWorkReference::tmdbId).toList());
        assertFalse(reply.message().contains("합성 반전 결말"));assertTrue(reply.message().contains("원문 줄거리는 생략"));assertTrue(reply.contentIds().isEmpty());
    }
    @Test void conditionSourcesAndExplicitReleaseResetAreValidatedAsExistingRecommendationModes(){
        var c=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        var history=List.of(new AiMessage(AiMessage.Role.USER,"90분 이하 영화 추천"),new AiMessage(AiMessage.Role.ASSISTANT,"앞선 공개 추천",List.of(1L)),new AiMessage(AiMessage.Role.USER,"같은 조건으로 요즘 인기 작품"));
        var plan=ClassifierPlan.parseProvider(wire("인기","MOVIE","영화","CONTINUE","WEEK",null,List.of(c),null),history);
        assertEquals(2,plan.constraints().size());assertEquals(ChatPlan.RecommendationMode.CONTINUE,plan.recommendationMode());
        assertThrows(ChatException.class,()->ClassifierPlan.parseProvider(wire("인기","MOVIE","영화","NEW","WEEK",null,List.of(c),null),history));
        assertThrows(ChatException.class,()->ClassifierPlan.parseProvider(wire("인기","ANY",null,"RESET","WEEK",null,List.of(c),null),history));
        var reset=ClassifierPlan.parseProvider(wire("인기","ANY",null,"RESET","WEEK",null,List.of(),null),history);assertTrue(reset.constraints().isEmpty());
        assertEquals(reset,ChatPlan.parse(JSON.writeValueAsString(reset)));
    }
    @Test void forgedTrendPeriodAndAssistantOnlySourcesAreRejectedBeforeAnyTool(){
        for(String wire:List.of(wire("없는 구절","ANY",null,"NEW","WEEK",null,List.of(),null),
                wire("요즘","ANY",null,"NEW","DAY",null,List.of(),null),wire("요즘","ANY",null,"NEW","DAY","어제",List.of(),null),
                wire("요즘","ANY",null,"NEW","MONTH","요즘",List.of(),null))){
            classify(wire);assertThrows(ChatException.class,()->router.reply(7,context("요즘 인기 작품")));
        }
        var past=List.of(new AiMessage(AiMessage.Role.USER,"이전 질문"),new AiMessage(AiMessage.Role.ASSISTANT,"인기"),new AiMessage(AiMessage.Role.USER,"다시"));
        assertThrows(ChatException.class,()->ClassifierPlan.parseProvider(wire("인기","ANY",null,"NEW","WEEK",null,List.of(),null),past));
        String locator=wire("인기","ANY",null,"NEW","WEEK",null,List.of(),null).replace("\"route\":\"TRENDING\"","\"route\":\"TRENDING\",\"contentId\":999");
        assertThrows(ChatException.class,()->ClassifierPlan.parseProvider(locator,context("인기")));
        verifyNoInteractions(tool,rec,details,lists);
    }
    @Test void conflictsAndUnsupportedExtraConditionsCauseNoLookupOrAutomaticRelaxation(){
        for(var constraints:List.of(List.of(new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MIN,"120","120분 이상",List.of()),new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of())),
                List.of(new RecommendationConstraint(RecommendationConstraint.Kind.ORDER,"NEWER","최근 개봉",List.of())))){
            String q="요즘 인기 영화 120분 이상 90분 이하 최근 개봉";classify(wire("인기","MOVIE","영화","NEW","WEEK",null,constraints,null));
            var reply=router.reply(7,context(q));assertTrue(reply.externalReferences().isEmpty());assertTrue(reply.message().contains("조건"));
        }
        verifyNoInteractions(tool,rec,details,lists);
    }
    @Test void disabledTimeoutEmptyAndPartialResultsNeverBecomeSilentCatalogFallback(){
        for(var status:List.of(TmdbHttpClient.Status.DISABLED,TmdbHttpClient.Status.TIMEOUT,TmdbHttpClient.Status.BUSY,TmdbHttpClient.Status.INVALID_RESPONSE)){
            classify(wire("인기","ANY",null,"NEW","WEEK",null,List.of(),null));
            when(tool.trending(any(),any(),any(),any())).thenReturn(new TmdbCatalogTool.TrendingResult(status,List.of(),null,false));
            var reply=router.reply(7,context("인기 작품 추천"));assertTrue(reply.message().contains("동의 전"));assertTrue(reply.externalReferences().isEmpty());
        }
        when(tool.trending(any(),any(),any(),any())).thenReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.TIMEOUT,List.of(data(101,85)),Instant.EPOCH,false));
        assertTrue(router.reply(7,context("인기 작품 추천")).message().contains("일부 상세"));verifyNoInteractions(rec,details,lists);
    }
    @Test void registeredIdsRequireServerMappingAndNeverMixExternalSlotsWithCatalogCards(){
        classify(wire("인기","ANY",null,"NEW","WEEK",null,List.of(),null));
        when(tool.trending(any(),any(),any(),any())).thenReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.FOUND,List.of(data(101,85),data(102,85)),Instant.EPOCH,false));
        when(tool.registered(eq(data(101,85)),any())).thenReturn(Optional.of(new TmdbSourceRepository.Mapping(42,TmdbMetadata.Media.MOVIE,101,"합성101",LocalDate.of(2020,1,1))));
        var reply=router.reply(7,context("인기 작품"));assertTrue(reply.message().contains("Content ID 42"));assertTrue(reply.message().contains("외부 후보 · 카탈로그 ID 연결 미확인"));
        assertTrue(reply.contentIds().isEmpty());assertFalse(reply.catalogGrounded());assertEquals(2,reply.externalReferences().size());
        assertTrue(reply.message().contains("ko-KR는 표시 언어"));assertTrue(reply.message().contains("한국 흥행"));
    }
    @Test void supportedTrendResultsKeepResetAndNewFiltersWithoutClaimingWorkEvidence(){
        String q="기존 조건은 풀고 인기 작품";classify(wire("인기","ANY",null,"RESET","WEEK",null,List.of(),null));
        for(var result:List.of(
                new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.FOUND,List.of(data(101,85)),Instant.EPOCH,false),
                new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.FOUND,List.of(),Instant.EPOCH,false),
                new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.UNAVAILABLE,List.of(),null,false))){
            doReturn(result).when(tool).trending(any(),any(),any(),any());var reply=router.reply(7,context(q));
            assertNotNull(reply.provenance());assertTrue(reply.provenance().conditionOnly());assertEquals(List.of(),reply.provenance().conditions());
            assertEquals(q,reply.provenance().request());assertFalse(reply.catalogGrounded());assertTrue(reply.contentIds().isEmpty());
            assertFalse(JSON.writeValueAsString(reply).contains("provenance"));
        }
        var horror=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"horror","공포",List.of());
        q="공포 인기 작품";classify(wire("인기","ANY",null,"NEW","WEEK",null,List.of(horror),null));
        doReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.FOUND,List.of(data(101,85)),Instant.EPOCH,false)).when(tool).trending(any(),any(),any(),any());
        var reply=router.reply(7,context(q));assertEquals(List.of(horror),reply.provenance().conditions());assertTrue(reply.externalReferences().isEmpty());
        verify(tool,times(4)).trending(any(),any(),any(),any());verifyNoInteractions(rec,details,lists);
    }
    @Test void unsupportedOrUnboundTrendRequestsCannotCreateAStateOrReachTheTool(){
        var topic=new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC,"요리","요리",List.of("요리"));
        classify(wire("인기","ANY",null,"NEW","WEEK",null,List.of(topic),null));
        assertNull(router.reply(7,context("요리 인기 추천")).provenance());
        var request=new TrendingDiscovery(TrendingDiscovery.Window.WEEK,"인기",null);var budget=new TurnBudget(new AiProperties());
        assertThrows(ChatException.class,()->discovery.trending(request,RecommendationCriteria.NONE,ResponsePresentation.DEFAULT,budget,"인기 추천"));
        var planned=new RecommendationCriteria(List.of(),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.RESET);
        assertThrows(ChatException.class,()->discovery.trending(request,planned,ResponsePresentation.DEFAULT,budget,"없는 출처"));
        verifyNoInteractions(tool,rec,details,lists);
    }
    @Test void legacyTrendSignatureDoesNotGuessCurrentQuestionOrInventAConditionState(){
        doReturn(new TmdbCatalogTool.TrendingResult(TmdbHttpClient.Status.FOUND,List.of(data(101,85)),Instant.EPOCH,false)).when(tool).trending(any(),any(),any(),any());
        var reply=discovery.trending(new TrendingDiscovery(TrendingDiscovery.Window.WEEK,"인기",null),RecommendationCriteria.NONE,
                ResponsePresentation.DEFAULT,new TurnBudget(new AiProperties()));
        assertNull(reply.provenance());assertEquals(1,reply.externalReferences().size());assertTrue(reply.contentIds().isEmpty());
        verify(tool,times(1)).trending(any(),any(),any(),any());
    }
    static TmdbMetadata data(long id,int runtime){return new TmdbMetadata(TmdbMetadata.Media.MOVIE,id,"합성"+id,"","합성 반전 결말",false,LocalDate.of(2020,1,1),List.of("Comedy"),runtime,List.of(),null,List.of(),List.of(),List.of(),false,"FEATURE","https://www.themoviedb.org/movie/"+id,"ko-KR",Instant.EPOCH);}
}
