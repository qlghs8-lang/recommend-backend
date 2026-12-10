package com.example.recommend.chat.client;

import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class KoreanOttSourcesTest {
    WebSearchRequest.OttWork work=new WebSearchRequest.OttWork("확인 작품","MOVIE","2020-01-02");
    Set<String> domains=KoreanOttSources.domains(List.of("netflix.com","tv.apple.com","namu.wiki","kbs.co.kr"));
    Optional<KoreanOttSources.Candidate> candidate(String url,String title){return KoreanOttSources.candidate(new WebSearchEvidence.Citation(0,1,url,title),work,domains);}
    @Test void intersectsOperatorDomainsWithoutImplicitlyApprovingAnything(){
        assertEquals(Set.of("netflix.com","tv.apple.com","namu.wiki"),domains);
        assertTrue(KoreanOttSources.domains(List.of("kbs.co.kr")).isEmpty());assertTrue(KoreanOttSources.domains(List.of()).isEmpty());
        assertEquals(Set.of("www.netflix.com"),KoreanOttSources.domains(List.of("www.netflix.com")));
    }
    @Test void acceptsOnlyExactTitleAndLabelsPresentYear(){
        assertTrue(candidate("https://www.netflix.com/kr/title/123","확인 작품 보기 | 넷플릭스 공식 사이트").isPresent());
        var result=candidate("https://www.netflix.com/kr/title/123","확인 작품 (2020) | Netflix").orElseThrow();assertTrue(result.yearPresent());assertTrue(result.official());
        for(var title:List.of("확인 작품 2 | Netflix","다른 확인 작품 | Netflix","확인 작품 (2021) | Netflix","확인 작품\n | Netflix"))
            assertTrue(candidate("https://www.netflix.com/kr/title/123",title).isEmpty());
    }
    @Test void rejectsCountryHelpSearchRedirectCredentialsAndSuffixSpoofs(){
        for(var url:List.of("https://www.netflix.com/us/title/123","https://www.netflix.com/kr/","https://help.netflix.com/kr/title/123",
                "https://www.netflix.com/search/123","https://www.netflix.com/kr/title/123?next=https://evil.example",
                "https://www.netflix.com/kr/title/123#x","https://www.netflix.com/kr/../kr/title/123","https://www.netflix.com.evil.example/kr/title/123",
                "https://user@www.netflix.com/kr/title/123","http://www.netflix.com/kr/title/123","https://www.netflix.com:443/kr/title/123"))
            assertTrue(candidate(url,"확인 작품 | Netflix").isEmpty(),url);
    }
    @Test void appleRequiresKrAndMatchingMovieOrTvPath(){
        assertTrue(candidate("https://tv.apple.com/kr/movie/example/umc.cmc.abc123","확인 작품 - Apple TV (KR)").isPresent());
        assertTrue(candidate("https://tv.apple.com/us/movie/example/umc.cmc.abc123","확인 작품 - Apple TV").isEmpty());
        assertTrue(candidate("https://tv.apple.com/kr/tv-show/example/umc.cmc.abc123","확인 작품 - Apple TV").isEmpty());
    }
    @Test void namuRequiresApprovedArticlePathAndMatchingTitleAndStaysSecondary(){
        String url="https://namu.wiki/w/%ED%99%95%EC%9D%B8%20%EC%9E%91%ED%92%88";
        var result=candidate(url,"확인 작품 - 나무위키").orElseThrow();assertFalse(result.official());
        assertTrue(candidate("https://namu.wiki/w/%EB%8B%A4%EB%A5%B8","확인 작품 - 나무위키").isEmpty());
        assertTrue(candidate("https://namu.wiki/w/사용자:이름","확인 작품 - 나무위키").isEmpty());
        assertTrue(KoreanOttSources.candidate(new WebSearchEvidence.Citation(0,1,url,"확인 작품 - 나무위키"),work,Set.of("netflix.com")).isEmpty());
    }
    @Test void normalizesPublicApplePresentationWithoutAssertingPlayback(){
        var movie=new WebSearchRequest.OttWork("인사이드 아웃","MOVIE","2015-06-19");
        String path="/kr/movie/"+"인사이드 아웃".replace(" ","-")+"/umc.cmc.e8rnwzv7klnnt9d5gq9m45nv";
        // Public page shape: leading LRM, NBSP site name, decomposed Korean path, optional play query.
        String nfd=java.text.Normalizer.normalize(path,java.text.Normalizer.Form.NFD);
        String url="https://tv.apple.com"+nfd+"?action=play&utm_source=chatgpt.com";
        var result=KoreanOttSources.assess(new WebSearchEvidence.Citation(0,1,url,"\u200e인사이드 아웃 - Apple\u00a0TV"),movie,domains);
        assertEquals(KoreanOttSources.Reason.ACCEPTED,result.reason());
        assertEquals(java.net.URI.create("https://tv.apple.com"+nfd).toASCIIString(),result.candidate().orElseThrow().url());
        assertTrue(result.candidate().orElseThrow().official());assertFalse(result.candidate().orElseThrow().yearPresent());
    }
    @Test void canonicalizesApprovedTrackingAndTrailingSlashForDeduplication(){
        String base="https://www.netflix.com/kr/title/123";
        assertEquals(base,candidate(base+"/?utm_source=chatgpt.com&utm_medium=referral","\u200f 확인 작품 | Netflix \u200e").orElseThrow().url());
        assertEquals(base,candidate(base,"확인 작품 | Netflix").orElseThrow().url());
        String apple="https://tv.apple.com/kr/movie/example/umc.cmc.abc123";
        assertEquals(apple,candidate(apple+"?action=play","확인 작품 - Apple TV").orElseThrow().url());
    }
    @Test void supportsShowPathOnlyForTvAndStillRejectsEpisodesSeasonsAndWrongMedia(){
        var tv=new WebSearchRequest.OttWork("확인 작품","TV","2020-01-02");
        for(String kind:List.of("show","tv-show"))assertTrue(KoreanOttSources.candidate(new WebSearchEvidence.Citation(0,1,
                "https://tv.apple.com/kr/"+kind+"/example/umc.cmc.abc123","확인 작품 - Apple TV"),tv,domains).isPresent());
        for(String kind:List.of("episode","season","movie"))assertEquals(KoreanOttSources.Reason.PAGE_OR_MEDIA_MISMATCH,
                KoreanOttSources.assess(new WebSearchEvidence.Citation(0,1,"https://tv.apple.com/kr/"+kind+"/example/umc.cmc.abc123","확인 작품 - Apple TV"),tv,domains).reason());
        assertTrue(candidate("https://tv.apple.com/kr/show/example/umc.cmc.abc123","확인 작품 - Apple TV").isEmpty());
    }
    @Test void rejectsUnknownRedirectEncodedDuplicateAndUnboundedQueryValues(){
        String base="https://tv.apple.com/kr/movie/example/umc.cmc.abc123";
        for(String query:List.of("next=https://evil.example","action=buy","utm_source=https://evil.example","utm_source=a%26next%3Devil",
                "utm_source=a&utm_source=b","utm_Source=a","utm_source=","utm_source=a;next=b","utm_source="+"a".repeat(129),
                "utm_source=a&","utm_source=a=redirect","action=play&token=private-secret",""))
            assertEquals(KoreanOttSources.Reason.QUERY_NOT_ALLOWED,reason(base+"?"+query,"확인 작품 - Apple TV"),query);
        assertEquals(KoreanOttSources.Reason.QUERY_NOT_ALLOWED,reason("https://www.netflix.com/kr/title/123?action=play","확인 작품 | Netflix"));
        assertTrue(candidate("https://namu.wiki/w/확인%20작품?utm_source=a","확인 작품 - 나무위키").isEmpty());
    }
    @Test void boundaryMarksNeverEraseInteriorOrDangerousTitleInstructions(){
        for(String title:List.of("확인\u200e 작품 | Netflix","\u202e확인 작품 | Netflix","\u2066확인 작품 | Netflix\u2069",
                "확인\u200b 작품 | Netflix","확인 작품\n | Netflix"))
            assertEquals(KoreanOttSources.Reason.UNSAFE_TITLE,reason("https://www.netflix.com/kr/title/123",title));
        assertEquals(KoreanOttSources.Reason.TITLE_MISMATCH,reason("https://www.netflix.com/kr/title/123?utm_source=a","\u200e확인 작품 2 | Netflix"));
        assertEquals(KoreanOttSources.Reason.YEAR_MISMATCH,reason("https://www.netflix.com/kr/title/123","\u200e확인 작품 (2021) | Netflix"));
    }
    @Test void firstFailureCodesRemainFiniteAndPathEncodingCannotChangeIdentity(){
        assertEquals(KoreanOttSources.Reason.REGION_MISMATCH,reason("https://tv.apple.com/us/movie/example/umc.cmc.abc123","확인 작품 - Apple TV"));
        assertEquals(KoreanOttSources.Reason.DOMAIN_NOT_ALLOWED,reason("https://tv.apple.com.evil.example/kr/movie/example/umc.cmc.abc123","확인 작품"));
        for(String slug:List.of("a%2fb","a%5cb","%2e%2e","a%252fb"))assertEquals(KoreanOttSources.Reason.UNSAFE_PATH,
                reason("https://tv.apple.com/kr/movie/"+slug+"/umc.cmc.abc123","확인 작품 - Apple TV"));
        assertEquals(KoreanOttSources.Reason.INVALID_URL,reason("https://tv.apple.com/bad space","확인 작품"));
        assertEquals(KoreanOttSources.Reason.UNSAFE_URL,reason("https://user@tv.apple.com/kr/movie/example/umc.cmc.abc123","확인 작품"));
        assertEquals(KoreanOttSources.Reason.INVALID_CITATION,KoreanOttSources.assess(null,work,domains).reason());
    }
    KoreanOttSources.Reason reason(String url,String title){return KoreanOttSources.assess(new WebSearchEvidence.Citation(0,1,url,title),work,domains).reason();}
    @Test void benignProviderLocaleAndTrackingAreRemovedButQueryFailuresStayClassified(){
        String apple="https://tv.apple.com/kr/movie/example/umc.cmc.abc123";
        assertEquals(apple,candidate(apple+"?l=ko-KR&action=play","확인 작품 - Apple TV").orElseThrow().url());
        String netflix="https://www.netflix.com/kr/title/123";
        assertEquals(netflix,candidate(netflix+"?trackId=123456&trkid=1","확인 작품 | Netflix").orElseThrow().url());
        assertEquals(KoreanOttSources.QueryIssue.UNKNOWN_KEY,KoreanOttSources.queryIssue(new WebSearchEvidence.Citation(0,1,apple+"?token=private-secret","x")));
        assertEquals(KoreanOttSources.QueryIssue.DUPLICATE_KEY,KoreanOttSources.queryIssue(new WebSearchEvidence.Citation(0,1,apple+"?l=ko&l=ko","x")));
        assertEquals(KoreanOttSources.QueryIssue.UNSAFE_VALUE,KoreanOttSources.queryIssue(new WebSearchEvidence.Citation(0,1,apple+"?utm_source=a%26token","x")));
        assertTrue(candidate(apple+"?l=en","확인 작품 - Apple TV").isEmpty());
        assertTrue(candidate(netflix+"?trkid=https://evil.example","확인 작품 | Netflix").isEmpty());
    }
    @Test void canonicalEnvironmentBindsOperatorListWithoutEnablingPaidSearch(){
        var env=new org.springframework.core.env.StandardEnvironment();
        env.getPropertySources().remove("systemEnvironment");env.getPropertySources().remove("systemProperties");
        env.getPropertySources().addFirst(new org.springframework.core.env.SystemEnvironmentPropertySource("systemEnvironment",Map.of(
                "APP_AI_WEBSEARCHALLOWEDDOMAINS","netflix.com,tv.apple.com,namu.wiki","APP_AI_WEBSEARCHENABLED","false")));
        org.springframework.boot.context.properties.source.ConfigurationPropertySources.attach(env);
        var properties=org.springframework.boot.context.properties.bind.Binder.get(env).bind("app.ai",com.example.recommend.chat.config.AiProperties.class)
                .orElseThrow(()->new IllegalStateException("Missing test binding"));
        assertFalse(properties.isWebSearchEnabled());assertEquals(List.of("netflix.com","tv.apple.com","namu.wiki"),properties.getWebSearchAllowedDomains());
    }
}
