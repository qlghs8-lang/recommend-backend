package com.example.recommend.chat.client;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class ResearchSourcesTest {
    private final WebSearchRequest.OttWork movie=new WebSearchRequest.OttWork("확인 작품","MOVIE","2020-01-02");
    private final Set<String> domains=Set.of("kobis.or.kr","kofic.or.kr","netflix.com","namu.wiki","pedia.watcha.com");
    boolean eligible(String url,String title,WebSearchRequest.Purpose purpose,WebSearchRequest.OttWork work){return ResearchSources.eligible(new WebSearchEvidence.Citation(0,1,url,title),purpose,work,domains);}
    @Test void sourceFamiliesIntersectOperatorApproval(){
        assertEquals(Set.of("namu.wiki"),ResearchSources.domains(WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR,List.of("namu.wiki","netflix.com")));
        assertEquals(Set.of("kobis.or.kr"),ResearchSources.domains(WebSearchRequest.Purpose.TREND_KR,List.of("kobis.or.kr","namu.wiki")));
        assertTrue(ResearchSources.domains(WebSearchRequest.Purpose.TREND_KR,List.of("namu.wiki")).isEmpty());
    }
    @Test void watchaRequiresMovieOrTvIdentityAndExactYearNotBooks(){
        assertTrue(eligible("https://pedia.watcha.com/ko/contents/mabcdef","확인 작품 (2020) - 왓챠피디아",WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR,movie));
        assertFalse(eligible("https://pedia.watcha.com/ko/contents/babcdef","확인 작품 (2020) - 왓챠피디아",WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR,movie));
        assertFalse(eligible("https://pedia.watcha.com/ko/contents/mabcdef","확인 작품 (2021) - 왓챠피디아",WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR,movie));
        assertFalse(eligible("https://pedia.watcha.com/ko/contents/mabcdef","확인 작품 2 (2020) - 왓챠피디아",WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR,movie));
    }
    @Test void officialChartsDoNotAuthorizeApiKeysRedirectsOrOtherCountries(){
        String base="https://www.kobis.or.kr/kobis/business/mast/mvie/searchMovieDtl.do";
        assertTrue(eligible(base+"?movieCd=12345678","KOBIS",WebSearchRequest.Purpose.TREND_KR,movie));
        assertFalse(eligible(base+"?movieCd=12345678&key=private","KOBIS",WebSearchRequest.Purpose.TREND_KR,movie));
        assertTrue(eligible("https://www.netflix.com/tudum/top10/south-korea/films","Top10",WebSearchRequest.Purpose.TREND_KR,movie));
        assertFalse(eligible("https://www.netflix.com/tudum/top10/united-states/tv","Top10",WebSearchRequest.Purpose.TREND_KR,movie));
        assertFalse(eligible("https://www.kobis.or.kr.evil.example/kobis/business/stat/boxs/findDailyBoxOfficeList.do","KOBIS",WebSearchRequest.Purpose.TREND_KR,movie));
    }
}
