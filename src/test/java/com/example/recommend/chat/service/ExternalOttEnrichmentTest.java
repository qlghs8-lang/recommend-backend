package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.repository.CatalogSnapshotRepository;
import com.example.recommend.chat.tmdb.*;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.ObjectProvider;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalOttEnrichmentTest {
    AiProperties properties=new AiProperties();AiClient client=mock(AiClient.class);
    CatalogSnapshotRepository repository=mock(CatalogSnapshotRepository.class);TmdbCatalogTool tool=mock(TmdbCatalogTool.class);
    @SuppressWarnings("unchecked") ObjectProvider<OttDetailEnrichment> provider=mock(ObjectProvider.class);
    OttDetailEnrichment ott=new OttDetailEnrichment(client,properties,repository);
    ExternalDiscoveryEnrichment external=new ExternalDiscoveryEnrichment(tool,provider);
    TmdbMetadata data=new TmdbMetadata(TmdbMetadata.Media.TV,77,"확인 작품","Public work","확인된 줄거리",false,LocalDate.of(2020,1,2),List.of(),null,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","https://www.themoviedb.org/tv/77","ko-KR",Instant.now());
    ExternalWorkReference ref=ExternalWorkReference.from(data);
    ChatResponse current(){return new ChatResponse("TMDB 사실",null,false,List.of(),null,List.of(ref));}
    TurnBudget budget(){return new TurnBudget(properties);}
    @BeforeEach void setup(){
        properties.setEnabled(true);properties.setWebSearchEnabled(true);properties.setWebSearchAllowedDomains(List.of("netflix.com","tv.apple.com","namu.wiki"));
        when(provider.getIfAvailable()).thenReturn(ott);when(tool.getExternal(eq(ref),any(),any())).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,data,true));
        when(tool.isExternalCurrent(eq(ref),eq(data),any())).thenReturn(true);
        when(client.searchWebEvidence(any(),any(),any())).thenAnswer(c->{((TurnBudget)c.getArgument(1)).claimWebSearch();return OttDetailEnrichmentTest.evidence("https://www.netflix.com/kr/title/12345","확인 작품 | 넷플릭스");});
    }
    @Test void verifiedExternalFollowupUsesSharedPolicyAndPreservesReferenceWithoutInternalDatabaseRead(){
        var result=external.detail(ref,"그 작품 어디서 볼 수 있어? 비공개취향",budget());
        assertTrue(result.message().contains("한국 OTT 확인용 출처"));assertTrue(result.message().contains("검색 제목과 TMDB 제목"));assertTrue(result.message().contains("현재 재생 가능 여부는 미확인"));
        assertFalse(result.message().contains("비공개취향"));assertEquals(List.of(ref),result.externalReferences());assertTrue(result.contentIds().isEmpty());assertNull(result.provenance());assertFalse(result.catalogGrounded());
        verify(client).searchWebEvidence(argThat(r->r.work().title().equals("확인 작품")&&r.work().media().equals("TV")&&r.work().releaseDate().equals("2020-01-02")&&!r.question().contains("비공개")&&!r.question().contains("77")),any(),eq(Duration.ofSeconds(5)));
        verify(tool).isExternalCurrent(eq(ref),eq(data),any());verifyNoInteractions(repository);
    }
    @Test void namedTitleLookupCanSearchOttOnceAndReuseFetchedMetadata(){
        when(tool.findTitle(anyString(),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data)));
        var intent=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"Public work",null,null);
        var result=external.lookupTitle(new ChatResponse("miss",null,false),intent,"Public work 어디서 볼 수 있어?",budget());
        assertTrue(result.message().contains("한국 OTT 확인용 출처"));assertEquals(List.of(ref),result.externalReferences());verify(tool,never()).getExternal(any(),any(),any());verify(client,times(1)).searchWebEvidence(any(),any(),any());
    }
    @Test void metadataOnlyAmbiguousAndWrongIdentityNeverSearch(){
        external.detail(ref,"그 작품 출연진",budget());
        when(tool.findTitle(anyString(),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data,new TmdbMetadata(TmdbMetadata.Media.MOVIE,78,data.title(),data.originalTitle(),"",false,data.releaseDate(),List.of(),null,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","","ko-KR",Instant.now()))));
        var i=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"Public work",null,null);assertEquals(2,external.lookupTitle(new ChatResponse("miss",null,false),i,"Public work 어디서 봐?",budget()).externalReferences().size());
        when(tool.getExternal(eq(ref),any(),any())).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.CHANGED,null,false));external.detail(ref,"그 작품 어디서 봐?",budget());verifyNoInteractions(client,repository);
    }
    @Test void disabledAndLowTimePreserveReferencesAndDoNotCallProvider(){
        properties.setWebSearchEnabled(false);var disabled=external.detail(ref,"어디서 볼 수 있어?",budget());assertTrue(disabled.message().contains("비활성화"));assertEquals(List.of(ref),disabled.externalReferences());
        properties.setWebSearchEnabled(true);properties.setTimeoutSeconds(3);var low=external.detail(ref,"어디서 볼 수 있어?",budget());assertTrue(low.message().contains("시간이 부족"));assertEquals(List.of(ref),low.externalReferences());verifyNoInteractions(client);
    }
    @Test void unapprovedRegionAndYearMismatchReturnNoLinksOrAbsenceClaimAndKeepReference(){
        for(var cite:List.of(new String[]{"https://www.netflix.com/us/title/123","확인 작품 | 넷플릭스"},new String[]{"https://www.netflix.com/kr/title/123","다른 작품 | 넷플릭스"},new String[]{"https://tv.apple.com/kr/movie/example/umc.cmc.abc123","확인 작품 - Apple TV"},new String[]{"https://www.netflix.com/kr/title/123","확인 작품 (2021) | 넷플릭스"})){
            doReturn(OttDetailEnrichmentTest.evidence(cite[0],cite[1])).when(client).searchWebEvidence(any(),any(),any());var result=external.detail(ref,"어디서 봐?",budget());
            assertTrue(result.message().contains("작품이 없다는 뜻이 아니"));assertFalse(result.message().contains("출처: "+cite[0]));assertEquals(List.of(ref),result.externalReferences());
        }
    }
    @Test void providerFailureAndStaleEvidenceKeepSafeNoticeAndFollowupIdentity(){
        doThrow(ChatException.unavailable()).when(client).searchWebEvidence(any(),any(),any());assertEquals(List.of(ref),external.detail(ref,"OTT",budget()).externalReferences());
        doReturn(new WebSearchEvidence(WebSearchRequest.Purpose.OTT_KR,List.of(),Instant.now().minusSeconds(180),1,null)).when(client).searchWebEvidence(any(),any(),any());assertTrue(external.detail(ref,"OTT",budget()).message().contains("검증할 수 있는"));
    }
    @Test void snapshotEvictedOrChangedAfterSearchDiscardsBothMetadataAndOttLinks(){
        when(tool.isExternalCurrent(eq(ref),eq(data),any())).thenReturn(false);var result=external.detail(ref,"OTT",budget());
        assertTrue(result.message().contains("동일성을 다시 확인하지 못했어요"));assertFalse(result.message().contains("확인된 줄거리"));assertFalse(result.message().contains("netflix.com"));assertEquals(List.of(ref),result.externalReferences());
    }
    @Test void namuRemainsSecondaryAndSharedTurnBudgetPreventsSecondSearch(){
        doAnswer(c->{((TurnBudget)c.getArgument(1)).claimWebSearch();return OttDetailEnrichmentTest.evidence("https://namu.wiki/w/%ED%99%95%EC%9D%B8%20%EC%9E%91%ED%92%88","확인 작품 - 나무위키");}).when(client).searchWebEvidence(any(),any(),any());
        var b=budget();var one=ott.supplementExternal(current(),ref,"OTT",b);assertTrue(one.hasSources());assertTrue(one.answer().message().contains("편집형 보조자료"));assertTrue(one.answer().message().contains("나무위키만으로 시청 가능 여부를 확정하지 않아요"));
        assertFalse(ott.supplementExternal(current(),ref,"OTT",b).hasSources());assertEquals(List.of(ref),one.answer().externalReferences());
    }
    @Test void titlesContainingOttWordsDoNotTriggerAndMismatchedResponseCannotAuthorizeSearch(){
        var netflix=new ExternalWorkReference(TmdbMetadata.Media.TV,88,"넷플릭스의 하루",LocalDate.of(2020,1,1));
        var base=new ChatResponse("사실",null,false,List.of(),null,List.of(netflix));assertSame(base,ott.supplementExternal(base,netflix,"넷플릭스의 하루 알아?",budget()).answer());
        assertSame(base,ott.supplementExternal(base,ref,"OTT",budget()).answer());verifyNoInteractions(client,repository);
    }
}
