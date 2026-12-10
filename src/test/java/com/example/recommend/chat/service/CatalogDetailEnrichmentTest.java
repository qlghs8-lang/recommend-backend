package com.example.recommend.chat.service;

import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.repository.CatalogSnapshotRepository;
import com.example.recommend.chat.tmdb.*;
import com.example.recommend.domain.Content;
import org.junit.jupiter.api.*;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class CatalogDetailEnrichmentTest {
    TmdbProperties properties=new TmdbProperties();
    TmdbCatalogTool tool=mock(TmdbCatalogTool.class);
    TmdbCatalogTool.Session session=mock(TmdbCatalogTool.Session.class);
    CatalogSnapshotRepository contents=mock(CatalogSnapshotRepository.class);
    CatalogDetailEnrichment service=new CatalogDetailEnrichment(properties,tool,contents);
    Content work; ChatResponse base=new ChatResponse("카탈로그 줄거리\n\n"+CatalogDetails.CATALOG_LIMITS,new ChatResponse.Usage(1,1,2),true,List.of(42L));
    @BeforeEach void setUp() {
        properties.setEnabled(true);
        work=Content.builder().id(42L).type("MOVIE").title("확인 작품").overview("DB 원본 줄거리").genres("drama")
                .runtimeMinutes(90).releaseDate(LocalDate.of(2020,1,2)).build();
        when(contents.findByIdIn(List.of(42L))).thenReturn(List.of(work));
        when(tool.session(eq(List.of(42L)),any())).thenReturn(session);
        found(data(TmdbMetadata.Media.MOVIE,"확인 작품",LocalDate.of(2020,1,2)));
        when(session.isCurrent(eq(42L),any())).thenReturn(true);
    }
    @Test void disabledUnresolvedAndAmbiguousAnswersKeepOriginalContractWithoutReads() {
        properties.setEnabled(false);assertSame(base,service.supplement(base,"감독",budget()).answer());
        properties.setEnabled(true);
        for(var response:List.of(new ChatResponse("없음",base.usage(),false),new ChatResponse("모호함",base.usage(),true,List.of(1L,2L))))
            assertSame(response,service.supplement(response,"감독",budget()).answer());
        verifyNoInteractions(contents,tool);
    }
    @Test void rendersVerifiedCastAndCanonicalSourceAsExternalFactsWithRealCatalogId() {
        var supplement=service.supplement(base,"ID 42 감독과 배우",budget());var answer=supplement.answer();
        assertFalse(answer.catalogGrounded());assertEquals(List.of(42L),answer.contentIds());
        assertTrue(answer.message().contains("TMDB 감독: 감독"));assertTrue(answer.message().contains("배우"));
        assertTrue(answer.message().contains("https://www.themoviedb.org/movie/7"));
        assertFalse(answer.message().contains("evil.example"));assertTrue(answer.message().contains("KST"));
        assertFalse(answer.message().contains(CatalogDetails.CATALOG_LIMITS));
        service.verify(supplement,budget());verify(session).isCurrent(42L,supplement.metadata());
        verify(session).getMetadata(42L,Duration.ofSeconds(5));
    }
    @Test void strictTitleMediaAndFullDateMatchPreventsWrongRemakeOrMissingDateEnrichment() {
        for(var data:List.of(data(TmdbMetadata.Media.MOVIE,"다른 작품",LocalDate.of(2020,1,2)),
                data(TmdbMetadata.Media.TV,"확인 작품",LocalDate.of(2020,1,2)),
                data(TmdbMetadata.Media.MOVIE,"확인 작품",LocalDate.of(2020,1,3)),
                data(TmdbMetadata.Media.MOVIE,"확인 작품",null))) {
            found(data);var response=service.supplement(base,"감독",budget()).answer();
            assertTrue(response.message().contains("일치하지 않아"));assertFalse(response.message().contains("TMDB 감독:"));
            assertFalse(response.message().contains("TMDB 출처:"));assertTrue(response.catalogGrounded());
        }
    }
    @Test void everyExternalFailureFallsBackButChangedBindingFailsClosed() {
        for(var status:TmdbHttpClient.Status.values()) {
            if(status==TmdbHttpClient.Status.FOUND||status==TmdbHttpClient.Status.CHANGED)continue;
            when(session.getMetadata(42L,Duration.ofSeconds(5))).thenReturn(new TmdbCatalogTool.Result(status,42L,null,false));
            var supplement=service.supplement(base,"감독",budget());
            assertTrue(supplement.answer().message().startsWith(base.message()));assertTrue(supplement.requiresRecheck());
            assertTrue(supplement.answer().message().contains("현재 확인하지 못해"));assertNull(supplement.metadata());
        }
        when(session.getMetadata(42L,Duration.ofSeconds(5))).thenReturn(new TmdbCatalogTool.Result(TmdbHttpClient.Status.CHANGED,42L,null,false));
        assertThrows(ChatException.class,()->service.supplement(base,"감독",budget()));
    }
    @Test void laterMappingChangeRejectsPreviouslyRenderedSourceWithoutRetry() {
        var supplement=service.supplement(base,"감독",budget());when(session.isCurrent(eq(42L),any())).thenReturn(false);
        assertThrows(ChatException.class,()->service.verify(supplement,budget()));
        verify(session,times(1)).getMetadata(anyLong(),any());
    }
    @Test void filledPlotAndEndingOnlyQuestionsDoNotFetchRemoteMetadata() {
        for(var q:List.of("확인 작품 줄거리","확인 작품 결말")) {
            var supplement=service.supplement(base,q,budget());assertSame(base,supplement.answer());assertTrue(supplement.requiresRecheck());
        }
        verifyNoInteractions(tool);
    }
    @Test void creditWordsInsideTheTitleDoNotTurnAFilledPlotQuestionIntoRemoteResearch() {
        work.setTitle("감독의 하루");
        assertSame(base,service.supplement(base,"감독의 하루 줄거리",budget()).answer());
        verifyNoInteractions(tool);
    }
    @Test void missingIdentityDateSkipsRemoteReadAndDeletedSnapshotFailsClosed() {
        work.setReleaseDate(null);var answer=service.supplement(base,"감독",budget()).answer();
        assertTrue(answer.message().contains("공개일 정보가 부족"));verifyNoInteractions(tool);
        when(contents.findByIdIn(List.of(42L))).thenReturn(List.of());
        assertThrows(ChatException.class,()->service.supplement(base,"감독",budget()));
    }
    @Test void televisionCreatorsAndEpisodeDirectorsRemainDistinctAndMissingFieldsStaySourced() {
        work.setType("TV");work.setOverview(null);work.setGenres(null);work.setEpisodeRuntimeMinutes(null);
        found(data(TmdbMetadata.Media.TV,"확인 작품",LocalDate.of(2020,1,2)));
        String text=service.supplement(base,"상세 정보",budget()).answer().message();
        assertTrue(text.contains("회차 참여 감독"));assertTrue(text.contains("기획·창작자"));assertTrue(text.contains("창작자"));
        assertTrue(text.contains("TMDB 줄거리(앞부분): 외부 줄거리"));assertTrue(text.contains("전체 시청 시간 아님"));
        assertTrue(text.contains("https://www.themoviedb.org/tv/7"));assertFalse(text.contains("TMDB 감독:"));
    }
    private void found(TmdbMetadata data){when(session.getMetadata(42L,Duration.ofSeconds(5))).thenReturn(new TmdbCatalogTool.Result(TmdbHttpClient.Status.FOUND,42L,data,false));}
    private TurnBudget budget(){return new TurnBudget(new AiProperties());}
    private static TmdbMetadata data(TmdbMetadata.Media media,String title,LocalDate date){return new TmdbMetadata(media,7,title,"Original","외부 줄거리",false,date,List.of("외부 장르"),100,List.of(45),null,
            List.of(new TmdbMetadata.Person(1,"배우\n이름")),List.of(new TmdbMetadata.Person(2,"감독")),List.of(new TmdbMetadata.Person(3,"창작자")),true,
            "UNKNOWN","https://evil.example/never-render","ko-KR",Instant.parse("2026-11-30T00:00:00Z"));}
}
