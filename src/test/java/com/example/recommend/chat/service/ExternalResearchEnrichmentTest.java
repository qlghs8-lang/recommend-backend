package com.example.recommend.chat.service;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.repository.CatalogSnapshotRepository;
import com.example.recommend.chat.tmdb.*;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.ObjectProvider;
import tools.jackson.databind.json.JsonMapper;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalResearchEnrichmentTest {
    static final String REVIEW="https://namu.wiki/w/확인%20작품",TREND="https://www.netflix.com/tudum/top10/south-korea/tv";
    AiClient client=mock(AiClient.class);AiProperties properties=new AiProperties();CatalogSnapshotRepository repository=mock(CatalogSnapshotRepository.class);TmdbCatalogTool tool=mock(TmdbCatalogTool.class);
    @SuppressWarnings("unchecked") ObjectProvider<WebResearchDetailEnrichment> provider=mock(ObjectProvider.class);
    @SuppressWarnings("unchecked") ObjectProvider<OttDetailEnrichment> ottProvider=mock(ObjectProvider.class);
    WebResearchDetailEnrichment research=new WebResearchDetailEnrichment(client,properties,repository);
    OttDetailEnrichment ott=new OttDetailEnrichment(client,properties,repository);
    ExternalDiscoveryEnrichment service=new ExternalDiscoveryEnrichment(tool,ottProvider,provider);
    TmdbMetadata data=new TmdbMetadata(TmdbMetadata.Media.TV,77,"확인 작품","Public work","확인된 줄거리",false,LocalDate.of(2020,1,2),List.of(),null,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","https://www.themoviedb.org/tv/77","ko-KR",Instant.now());
    ExternalWorkReference ref=ExternalWorkReference.from(data);
    TurnBudget budget(){return new TurnBudget(properties);}
    ChatResponse current(){return new ChatResponse("TMDB 사실",null,false,List.of(),null,List.of(ref));}
    Map<String,Object> payload(WebSearchRequest.Purpose purpose){
        boolean review=purpose==WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR;var d=new LinkedHashMap<String,Object>();d.put("title",ref.title());d.put("year",2020);d.put("region","KR");d.put("metric",review?"REVIEW_KEYWORDS":"PLATFORM_RANK");
        String date=LocalDate.now(ZoneId.of("Asia/Seoul")).minusDays(1).toString();d.put("periodStart",review?null:date);d.put("periodEnd",review?null:date);d.put("points",List.of(Map.of("keyword",review?"성장":"플랫폼 순위","text",review?"일부 자료에서 성장이라는 주제를 언급해요.":"플랫폼 순위는 해당 집계 기간의 범위예요.","sourceUrl",review?REVIEW:TREND)));return d;
    }
    WebSearchEvidence evidence(Map<String,Object> payload,WebSearchRequest.Purpose purpose){return new WebSearchEvidence(purpose,List.of(new WebSearchEvidence.Passage(JsonMapper.builder().build().writeValueAsString(payload),List.of(new WebSearchEvidence.Citation(0,1,purpose==WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR?REVIEW:TREND,"확인 작품 - 나무위키")))),Instant.now(),1,null);}
    @BeforeEach void setup(){
        properties.setEnabled(true);properties.setWebSearchEnabled(true);properties.setWebSearchAllowedDomains(List.of("netflix.com","namu.wiki"));when(provider.getIfAvailable()).thenReturn(research);when(ottProvider.getIfAvailable()).thenReturn(ott);
        when(tool.getExternal(eq(ref),any(),any())).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,data,true));when(tool.isExternalCurrent(eq(ref),eq(data),any())).thenReturn(true);
        when(client.searchWebEvidence(any(),any(),any())).thenAnswer(c->{WebSearchRequest r=c.getArgument(0);TurnBudget b=c.getArgument(1);b.claimWebSearch();return evidence(payload(r.purpose()),r.purpose());});
    }
    @Test void reviewFollowupPreservesExternalIdentityAndSendsOnlyPublicWork(){
        var result=service.detail(ref,"그 작품 관람평 키워드 비공개취향",budget());assertTrue(result.message().contains("일부 공개자료의 AI 요약"));assertTrue(result.message().contains("전체 관객의 합의는 아니"));assertTrue(result.message().contains("출처: "+REVIEW));assertEquals(List.of(ref),result.externalReferences());assertTrue(result.contentIds().isEmpty());assertFalse(result.catalogGrounded());assertNull(result.provenance());
        verify(client).searchWebEvidence(argThat(r->r.purpose()==WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR&&r.work().title().equals(ref.title())&&r.work().media().equals("TV")&&!r.question().contains("비공개")&&!r.question().contains("77")),any(),eq(Duration.ofSeconds(5)));verifyNoInteractions(repository);
    }
    @Test void namedTitleAndNetflixTrendUseResearchInsteadOfAvailabilityAndKeepPeriodAndMetric(){
        when(tool.findTitle(anyString(),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data)));
        var i=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"Public work",null,null);var result=service.lookupTitle(new ChatResponse("miss",null,false),i,"Public work 넷플릭스 인기 순위",budget());
        assertTrue(result.message().contains("지표: 플랫폼 순위"));assertTrue(result.message().contains("기간:"));assertFalse(result.message().contains("한국 OTT 확인용 출처"));verify(client).searchWebEvidence(argThat(r->r.purpose()==WebSearchRequest.Purpose.TREND_KR),any(),any());verify(tool,never()).getExternal(any(),any(),any());
    }
    @Test void incorrectTitleYearRegionMetricAndUncitedPointsNeverRender(){
        var purpose=WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR;
        for(String field:List.of("title","year","region","metric","extra")){var d=payload(purpose);d.put(field,field.equals("year")?2021:"bad");doReturn(evidence(d,purpose)).when(client).searchWebEvidence(any(),any(),any());var result=service.detail(ref,"리뷰",budget());assertFalse(result.message().contains("일부 공개자료의 AI 요약"));assertEquals(List.of(ref),result.externalReferences());}
        var d=payload(purpose);d.put("points",List.of(Map.of("keyword","성장","text","성장 이야기","sourceUrl","https://evil.invalid")));doReturn(evidence(d,purpose)).when(client).searchWebEvidence(any(),any(),any());assertFalse(service.detail(ref,"리뷰",budget()).message().contains("성장 이야기"));
    }
    @Test void trendRequiresRecentDocumentedPeriodAndMatchingSourceMedia(){
        var purpose=WebSearchRequest.Purpose.TREND_KR;var d=payload(purpose);d.put("periodStart",LocalDate.now().minusDays(40).toString());doReturn(evidence(d,purpose)).when(client).searchWebEvidence(any(),any(),any());assertFalse(service.detail(ref,"흥행",budget()).message().contains("지표: 플랫폼 순위"));
        d=payload(purpose);d.put("points",List.of(Map.of("keyword","관객수","text","관객수의 범위","sourceUrl","https://www.kobis.or.kr/kobis/business/stat/boxs/findDailyBoxOfficeList.do")));doReturn(evidence(d,purpose)).when(client).searchWebEvidence(any(),any(),any());assertFalse(service.detail(ref,"흥행",budget()).message().contains("관객수의 범위"));
    }
    @Test void mixedResearchAndAvailabilityAskForSinglePurposeWithoutAnyWebCall(){
        for(String q:List.of("흥행과 관람평","어디서 볼 수 있어? 리뷰도 알려줘","OTT와 관람평","넷플릭스에 있어? 관람평도")){var result=service.detail(ref,q,budget());assertTrue(result.message().contains("한 목적만"),q);assertEquals(List.of(ref),result.externalReferences());}verifyNoInteractions(client);
    }
    @Test void metadataAmbiguityAndChangedIdentityNeverSearch(){
        service.detail(ref,"출연진",budget());when(tool.getExternal(eq(ref),any(),any())).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.CHANGED,null,false));service.detail(ref,"관람평",budget());
        when(tool.findTitle(anyString(),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data,new TmdbMetadata(TmdbMetadata.Media.MOVIE,78,data.title(),data.originalTitle(),"",false,data.releaseDate(),List.of(),null,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","","ko-KR",Instant.now()))));
        var i=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"Public work",null,null);assertEquals(2,service.lookupTitle(new ChatResponse("miss",null,false),i,"Public work 관람평",budget()).externalReferences().size());verifyNoInteractions(client);
    }
    @Test void disabledMissingDomainLowTimeAndMismatchedReferenceNeverSearch(){
        properties.setWebSearchEnabled(false);assertTrue(service.detail(ref,"관람평",budget()).message().contains("비활성화"));properties.setWebSearchEnabled(true);properties.setWebSearchAllowedDomains(List.of("tv.apple.com"));assertTrue(service.detail(ref,"관람평",budget()).message().contains("승인된 검색 출처가 없어"));
        properties.setWebSearchAllowedDomains(List.of("namu.wiki"));properties.setTimeoutSeconds(3);assertTrue(service.detail(ref,"관람평",budget()).message().contains("시간이 부족"));var other=new ExternalWorkReference(TmdbMetadata.Media.TV,78,ref.title(),ref.releaseDate());var base=current();assertSame(base,research.supplementExternal(base,other,"리뷰",budget()).answer());verifyNoInteractions(client);
    }
    @Test void snapshotLossAfterResearchDiscardsFactsAndSummaryAndKeepsReference(){
        when(tool.isExternalCurrent(eq(ref),eq(data),any())).thenReturn(false);var result=service.detail(ref,"관람평",budget());assertTrue(result.message().contains("동일성을 다시 확인하지 못했어요"));assertFalse(result.message().contains("확인된 줄거리"));assertFalse(result.message().contains("성장"));assertEquals(List.of(ref),result.externalReferences());
    }
    @Test void failedSearchCannotBeRetriedAcrossOttAndResearchInSameTurn(){
        var b=budget();research.supplementExternal(current(),ref,"관람평",b);var two=ott.supplementExternal(current(),ref,"OTT",b);assertFalse(two.hasSources());assertTrue(two.answer().message().contains("지금 확인하지 못했어요"));
        doThrow(ChatException.unavailable()).when(client).searchWebEvidence(any(),any(),any());assertEquals(List.of(ref),service.detail(ref,"리뷰",budget()).externalReferences());
    }
    @Test void titleWordsAloneNeverBecomeResearchPurpose(){
        var literal=new ExternalWorkReference(TmdbMetadata.Media.TV,88,"흥행 리뷰",LocalDate.of(2020,1,1));var base=new ChatResponse("사실",null,false,List.of(),null,List.of(literal));assertSame(base,research.supplementExternal(base,literal,"흥행 리뷰 줄거리",budget()).answer());verifyNoInteractions(client);
        var titled=new TmdbMetadata(TmdbMetadata.Media.TV,89,"한글 제목","The Review","줄거리",false,data.releaseDate(),List.of(),null,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","","ko-KR",Instant.now());
        when(tool.findTitle(anyString(),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(titled)));
        var i=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"Review",null,null);assertFalse(service.lookupTitle(new ChatResponse("miss",null,false),i,"Review라는 작품 알아?",budget()).message().contains("AI 요약"));verifyNoInteractions(client);
    }
}
