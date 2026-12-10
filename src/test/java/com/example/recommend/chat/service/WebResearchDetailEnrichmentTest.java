package com.example.recommend.chat.service;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.repository.CatalogSnapshotRepository;
import com.example.recommend.domain.Content;
import org.junit.jupiter.api.*;
import tools.jackson.databind.json.JsonMapper;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class WebResearchDetailEnrichmentTest {
    static final JsonMapper JSON=JsonMapper.builder().build();
    static final String URL="https://namu.wiki/w/확인%20작품";
    AiClient client=mock(AiClient.class);AiProperties properties=new AiProperties();CatalogSnapshotRepository repository=mock(CatalogSnapshotRepository.class);
    WebResearchDetailEnrichment service=new WebResearchDetailEnrichment(client,properties,repository);
    Content work=Content.builder().id(42L).title("확인 작품").type("MOVIE").releaseDate(LocalDate.of(2020,1,2)).build();
    ChatResponse base=new ChatResponse("카탈로그 사실",new ChatResponse.Usage(1,1,2),true,List.of(42L));
    @BeforeEach void start(){properties.setEnabled(true);properties.setWebSearchEnabled(true);properties.setWebSearchAllowedDomains(List.of("namu.wiki","kobis.or.kr","netflix.com"));when(repository.findByIdIn(List.of(42L))).thenReturn(List.of(work));
        when(client.searchWebEvidence(any(),any(),any())).thenReturn(evidence(data(),URL,WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR));}
    Map<String,Object> data(){var data=new LinkedHashMap<String,Object>();data.put("title","확인 작품");data.put("year",2020);data.put("region","KR");data.put("metric","REVIEW_KEYWORDS");data.put("periodStart",null);data.put("periodEnd",null);data.put("points",List.of(Map.of("keyword","성장","text","일부 감상에서 성장이라는 주제를 언급해요.","sourceUrl",URL)));return data;}
    WebSearchEvidence evidence(Map<String,Object> data,String url,WebSearchRequest.Purpose purpose){return new WebSearchEvidence(purpose,List.of(new WebSearchEvidence.Passage(JSON.writeValueAsString(data),List.of(new WebSearchEvidence.Citation(0,1,url,"확인 작품 - 나무위키")))),Instant.now(),1,base.usage());}
    WebResearchDetailEnrichment.Supplement ask(String q,WebResearchDetailEnrichment.Session session){return service.supplement(base,base,q,new TurnBudget(properties),session);}
    @Test void rendersStructuredReviewWithSourceAndNoPrivateQuestionTransfer(){
        var result=ask("ID42 관람평 키워드 private-question",service.session());assertTrue(result.hasSources());assertFalse(result.answer().catalogGrounded());assertEquals(List.of(42L),result.answer().contentIds());
        assertTrue(result.answer().message().contains("성장"));assertTrue(result.answer().message().contains("전체 관객의 합의는 아니"));assertTrue(result.answer().message().contains("출처: "+URL));assertFalse(result.answer().message().contains("private-question"));
        verify(client).searchWebEvidence(argThat(r->r.purpose()==WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR&&r.work().title().equals("확인 작품")&&!r.question().contains("private-question")),any(),eq(Duration.ofSeconds(5)));
    }
    @Test void rejectsWrongIdentityRegionMetricExtraFieldsAndMarkup(){
        for(String field:List.of("title","year","region","metric","extra")){
            var d=data();d.put(field,field.equals("year")?2021:"invalid");when(client.searchWebEvidence(any(),any(),any())).thenReturn(evidence(d,URL,WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR));assertFalse(ask("관람평",service.session()).hasSources());
        }
        var d=data();d.put("points",List.of(Map.of("keyword","성장","text","<script>성장</script>","sourceUrl",URL)));when(client.searchWebEvidence(any(),any(),any())).thenReturn(evidence(d,URL,WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR));assertFalse(ask("관람평",service.session()).hasSources());
    }
    @Test void metadataQuestionsDisabledAmbiguousAndLiteralTitleNeverSearch(){
        assertSame(base,ask("줄거리와 감독",service.session()).answer());work.setTitle("흥행 리뷰");assertSame(base,ask("흥행 리뷰 줄거리",service.session()).answer());verifyNoInteractions(client);
        properties.setWebSearchEnabled(false);assertSame(base,ask("관람평",service.session()).answer());
        service.supplement(new ChatResponse("모호함",base.usage(),true,List.of(1L,2L)),base,"리뷰",new TurnBudget(properties),service.session());verifyNoInteractions(client);
    }
    @Test void requiresCitedApprovedSourceAndOneSearchPerSession(){
        var d=data();d.put("points",List.of(Map.of("keyword","성장","text","성장", "sourceUrl","https://evil.example")));
        when(client.searchWebEvidence(any(),any(),any())).thenReturn(evidence(d,URL,WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR));var session=service.session();assertFalse(ask("리뷰",session).hasSources());assertFalse(ask("리뷰",session).hasSources());verify(client,times(1)).searchWebEvidence(any(),any(),any());
    }
    @Test void combinedPurposesAskForOnePurposeWithoutSilentlyDroppingTheOther(){
        var result=ask("흥행과 관람평 키워드",service.session());assertFalse(result.hasSources());assertTrue(result.answer().message().contains("한 목적만"));verifyNoInteractions(client);
    }
    @Test void trendsRequireRecentDocumentedPeriodAndSeparateMetric(){
        String chart="https://www.kobis.or.kr/kobis/business/stat/boxs/findDailyBoxOfficeList.do";var d=data();d.put("metric","AUDIENCE");d.put("periodStart",LocalDate.now(ZoneId.of("Asia/Seoul")).minusDays(1).toString());d.put("periodEnd",LocalDate.now(ZoneId.of("Asia/Seoul")).minusDays(1).toString());d.put("points",List.of(Map.of("keyword","관객수","text","관객수는 해당 집계일 기준 자료예요.","sourceUrl",chart)));
        when(client.searchWebEvidence(any(),any(),any())).thenReturn(evidence(d,chart,WebSearchRequest.Purpose.TREND_KR));assertTrue(ask("흥행 관객수",service.session()).hasSources());
        d.put("periodStart",LocalDate.now().minusDays(40).toString());when(client.searchWebEvidence(any(),any(),any())).thenReturn(evidence(d,chart,WebSearchRequest.Purpose.TREND_KR));assertFalse(ask("흥행",service.session()).hasSources());
    }
}
