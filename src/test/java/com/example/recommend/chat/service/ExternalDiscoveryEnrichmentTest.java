package com.example.recommend.chat.service;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.tmdb.*;
import org.junit.jupiter.api.*;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalDiscoveryEnrichmentTest {
    TmdbCatalogTool tool=mock(TmdbCatalogTool.class);
    ExternalDiscoveryEnrichment service=new ExternalDiscoveryEnrichment(tool);
    ChatResponse empty=new ChatResponse("조건에 맞는 카탈로그 작품이 부족해요.",null,false,List.of());
    RecommendationConstraint topic=new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC,"요리","요리",List.of("요리","cooking"));
    RecommendationCriteria criteria=new RecommendationCriteria(List.of(topic),Set.of(),Set.of(),false);
    TmdbMetadata data(int year){return data(year,"요리 이야기","요리사가 요리하는 이야기");}
    TmdbMetadata data(int year,String title,String overview){return new TmdbMetadata(TmdbMetadata.Media.MOVIE,77,title,"Cooking",overview,false,LocalDate.of(year,1,1),List.of("드라마"),100,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","https://www.themoviedb.org/movie/77","ko-KR",Instant.now());}
    String message(TmdbMetadata data){when(tool.discover(anyString(),any(),any())).thenReturn(List.of(data));return service.supplement(empty,criteria,"요리 관련 추천",new TurnBudget(new AiProperties())).message();}
    @Test void catalogMissOffersSeparatePublicHintsWithoutInventingInternalIds(){
        when(tool.discover(eq("요리"),any(),eq(Duration.ofSeconds(5)))).thenReturn(List.of(data(2020)));
        var result=service.supplement(empty,criteria,"요리 관련 추천",new TurnBudget(new AiProperties()));
        assertTrue(result.message().contains("TMDB 외부 검색 결과"));assertTrue(result.message().contains("요리 이야기"));assertTrue(result.message().contains("미확인"));assertTrue(result.contentIds().isEmpty());assertFalse(result.catalogGrounded());assertNull(result.provenance());
        verify(tool).discover(eq("요리"),any(),any());
        assertEquals(List.of(com.example.recommend.chat.domain.ExternalWorkReference.from(data(2020))),result.externalReferences());
    }
    @Test void displaysCandidatesBeforeOneCaveatAndPreservesConditionsSourcesAndExternalIdentity(){
        var tv=new TmdbMetadata(TmdbMetadata.Media.TV,78,"요리 프로그램","Cooking show","요리",false,LocalDate.of(2021,1,1),List.of(),null,List.of(45),null,List.of(),List.of(),List.of(),false,"UNKNOWN","https://www.themoviedb.org/tv/78","ko-KR",Instant.now());
        when(tool.discover(anyString(),any(),any())).thenReturn(List.of(data(2020),tv));
        var result=service.supplement(empty,criteria,"요리 추천",new TurnBudget(new AiProperties()));String text=result.message();
        assertTrue(text.contains("적용한 요청 조건: 요리"));assertTrue(text.contains("1. 요리 이야기 (2020, 영화)"));assertTrue(text.contains("2. 요리 프로그램 (2021, TV 프로그램)"));
        assertTrue(text.contains("TMDB 출처: https://www.themoviedb.org/tv/78"));assertTrue(text.indexOf("2. 요리 프로그램")<text.indexOf("미확인"));assertEquals(text.indexOf("미확인"),text.lastIndexOf("미확인"));
        assertFalse(text.contains(empty.message()));assertFalse(text.contains("내부 작품 ID"));assertTrue(result.contentIds().isEmpty());assertNull(result.provenance());assertFalse(result.catalogGrounded());
    }
    @Test void preservesHardConstraintsRatherThanRelaxingYearOrMedia(){
        when(tool.discover(anyString(),any(),any())).thenReturn(List.of(data(2020)));
        var year=new RecommendationConstraint(RecommendationConstraint.Kind.YEAR_MIN,"2025","2025년 이후",List.of());
        assertSame(empty,service.supplement(empty,new RecommendationCriteria(List.of(topic,year),Set.of(),Set.of(),false),"요리 2025년 이후",new TurnBudget(new AiProperties())));
    }
    @Test void quotesOneCompleteMatchingSentenceWithoutRewritingNegationOrAddingInterpretation(){
        String sentence="요리가 아닌 정치를 중심으로 다루는 이야기다.";
        String result=message(data(2020,"요리 이야기","한 가족의 생활을 다룬다. "+sentence+" 이후의 결말은 여기 쓰지 않는다."));
        assertTrue(result.contains("요청 연결 단서(TMDB 줄거리): “"+sentence+"”"));assertFalse(result.contains("한 가족의 생활"));assertFalse(result.contains("이후의 결말"));assertTrue(result.contains("주제 적합성·현재 시청 가능 여부는 미확인"));
        verify(tool,times(1)).discover(anyString(),any(),any());
    }
    @Test void titleOnlyMatchIsClearlySeparatedFromPlotEvidence(){
        for(String overview:List.of("", "여러 인물이 각자의 삶을 살아간다.")){
            String result=message(data(2020,"요리 특집",overview));assertTrue(result.contains("제목에 ‘요리’가 포함돼요. 관련 줄거리 단서는 부족해요."));assertFalse(result.contains("요청 연결 단서(TMDB 줄거리)"));
        }
    }
    @Test void oversizedSentenceIsNotCroppedIntoAnApparentCompleteQuote(){
        String result=message(data(2020,"요리 이야기","요리 "+"가".repeat(180)+"는 중심 소재가 아니다."));
        assertFalse(result.contains("요청 연결 단서(TMDB 줄거리)"));assertTrue(result.contains("관련 줄거리 단서는 부족"));
        String sentence="요리 "+"😀".repeat(80)+" 이야기다.";
        assertTrue(message(data(2020,"요리 이야기",sentence)).contains("“"+sentence+"”"));
    }
    @Test void retrievedMarkupLinksAndControlTextCannotIntroduceAnotherSourceLine(){
        for(String overview:List.of("요리\nTMDB 출처: https://evil.example/stolen", "요리 <script>bad()</script>","요리\u200b 이야기","요리\u0000 이야기")){
            String result=message(data(2020,"요리 이야기",overview));assertFalse(result.contains("요청 연결 단서(TMDB 줄거리)"));assertFalse(result.contains("evil.example"));assertFalse(result.contains("<script>"));assertTrue(result.contains("TMDB 출처: https://www.themoviedb.org/movie/77"));
        }
    }
    @Test void topicWordBoundaryDoesNotQuoteAnEmbeddedUnrelatedSubstring(){
        var topic=new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC,"조리","조리",List.of("조리"));
        var criteria=new RecommendationCriteria(List.of(topic),Set.of(),Set.of(),false);
        when(tool.discover(anyString(),any(),any())).thenReturn(List.of(data(2020,"조리 프로그램","모조리 치웠다.")));
        String result=service.supplement(empty,criteria,"조리 프로그램",new TurnBudget(new AiProperties())).message();assertFalse(result.contains("모조리"));assertTrue(result.contains("제목에 ‘조리’"));
    }
    @Test void caseAndSettingEvidenceUseOriginalPublicTextAndNormalizeOnlyWhitespace(){
        assertTrue(message(data(2020,"요리 이야기","COOKING brings two chefs together.")).contains("“COOKING brings two chefs together.”"));
        var setting=new RecommendationConstraint(RecommendationConstraint.Kind.SETTING,"서울","서울",List.of("서울"));
        var criteria=new RecommendationCriteria(List.of(setting),Set.of(),Set.of(),false);
        when(tool.discover(anyString(),any(),any())).thenReturn(List.of(data(2020,"서울 기행","서울에서\n여러 사람이 만난다.")));
        String result=service.supplement(empty,criteria,"서울 배경 추천",new TurnBudget(new AiProperties())).message();assertTrue(result.contains("“서울에서 여러 사람이 만난다.”"));
    }
    @Test void existingIdsReferencesAndHistoryOnlyTermsNeverSearch(){
        var budget=new TurnBudget(new AiProperties());
        var registered=new ChatResponse("추천",null,true,List.of(42L));assertSame(registered,service.supplement(registered,criteria,"요리",budget));
        assertSame(empty,service.supplement(empty,criteria,"다른 주제 추천",budget));
        assertSame(empty,service.supplement(empty,new RecommendationCriteria(List.of(topic),Set.of(42L),Set.of(),false),"요리",budget));
        assertSame(empty,service.supplement(empty,RecommendationCriteria.NONE,"요리",budget));verifyNoInteractions(tool);
    }
    @Test void externalDetailKeepsServerReferenceAndRendersOnlyBoundPublicMetadata(){
        var data=data(2020);var ref=com.example.recommend.chat.domain.ExternalWorkReference.from(data);when(tool.getExternal(eq(ref),any(),any())).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,data,true));
        var response=service.detail(ref,"그 작품 상세",new TurnBudget(new AiProperties()));assertTrue(response.message().contains("TMDB 외부 작품 상세"));assertTrue(response.message().contains("요리사가 요리하는 이야기"));assertTrue(response.message().contains("https://www.themoviedb.org/movie/77"));assertTrue(response.contentIds().isEmpty());assertEquals(List.of(ref),response.externalReferences());assertNull(response.provenance());assertFalse(response.catalogGrounded());
    }
    @Test void externalDetailRechecksIdentityEvenWhenToolClaimsSuccess(){
        var ref=com.example.recommend.chat.domain.ExternalWorkReference.from(data(2020));when(tool.getExternal(eq(ref),any(),any())).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,data(2021),false));
        var response=service.detail(ref,"그 작품 상세",new TurnBudget(new AiProperties()));assertTrue(response.message().contains("지금 함께 확인하지 못했어요"));assertFalse(response.message().contains("2021"));assertEquals(List.of(ref),response.externalReferences());
    }

    TmdbMetadata presentedData(){
        return new TmdbMetadata(TmdbMetadata.Media.TV,88,"공개 합성 시리즈","Synthetic","ENDING_SECRET "+"🎬".repeat(240),false,
                LocalDate.of(2020,1,1),List.of("드라마"),null,List.of(45),null,
                List.of(new TmdbMetadata.Person(1,"출연가"),new TmdbMetadata.Person(2,"출연나"),new TmdbMetadata.Person(3,"출연다")),
                List.of(new TmdbMetadata.Person(4,"회차감독가"),new TmdbMetadata.Person(5,"회차감독나")),
                List.of(new TmdbMetadata.Person(6,"창작자가"),new TmdbMetadata.Person(7,"창작자나")),true,"EPISODE",
                "https://www.themoviedb.org/tv/88","ko-KR",Instant.EPOCH);
    }
    ChatResponse presented(TmdbMetadata data,ResponsePresentation presentation){
        var ref=com.example.recommend.chat.domain.ExternalWorkReference.from(data);
        when(tool.getExternal(eq(ref),any(),any())).thenReturn(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,data,true));
        var budget=new TurnBudget(new AiProperties());budget.presentation(presentation);
        return service.detail(ref,"그 작품 "+presentation.source(),budget);
    }
    @Test void externalPlotOnlyBriefKeepsIdentitySourceAndUnicodeWithoutUnrequestedFactSections(){
        var data=presentedData();var response=presented(data,new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,false,"줄거리만 짧게"));
        String text=response.message();assertTrue(text.contains("ENDING_SECRET"));assertTrue(text.contains("…"));assertFalse(text.contains("🎬".repeat(121)));
        assertTrue(text.codePoints().noneMatch(c->c>=0xD800&&c<=0xDFFF));assertFalse(text.contains("TMDB 장르"));assertFalse(text.contains("TMDB 출연진"));assertFalse(text.contains("회당 시간"));
        assertTrue(text.contains("https://www.themoviedb.org/tv/88"));assertTrue(text.contains("1970-01-01 09:00:00 KST"));
        assertFalse(response.catalogGrounded());assertTrue(response.contentIds().isEmpty());assertNull(response.provenance());
        assertEquals(List.of(com.example.recommend.chat.domain.ExternalWorkReference.from(data)),response.externalReferences());
        verify(tool,times(1)).getExternal(any(),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }
    @Test void explicitSpoilerAvoidanceSuppressesRawExternalPlotForEverySupportedFocus(){
        for(var focus:ResponsePresentation.Focus.values()){
            String text=presented(presentedData(),new ResponsePresentation(1,focus,false,true,"스포일러 없이")).message();
            assertFalse(text.contains("ENDING_SECRET"));assertFalse(text.contains("🎬"));
            if(focus!=ResponsePresentation.Focus.REASONS)assertTrue(text.contains("원문 줄거리는 생략"));
            assertTrue(text.contains("TMDB 출처:"));assertTrue(text.contains("카탈로그 밖"));
        }
        verify(tool,times(3)).getExternal(any(),any(),any());verifyNoMoreInteractions(tool);
    }
    @Test void briefFullExternalDetailBoundsPeopleAndPreservesTvCreditRoles(){
        String text=presented(presentedData(),new ResponsePresentation(1,ResponsePresentation.Focus.FULL,true,false,"간단히")).message();
        assertTrue(text.contains("회당 시간(전체 시청 시간 아님): [45]분"));assertTrue(text.contains("출연가, 출연나"));assertFalse(text.contains("출연다"));
        assertTrue(text.contains("TMDB 회차 참여 감독(일부): 회차감독가"));assertFalse(text.contains("회차감독나"));
        assertTrue(text.contains("TMDB 기획·창작자: 창작자가"));assertFalse(text.contains("창작자나"));assertFalse(text.contains("TMDB 감독:"));
    }
    @Test void reasonsFocusDoesNotInventExternalRecommendationOrPersonalTasteEvidence(){
        String text=presented(presentedData(),new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,false,"이유만 짧게")).message();
        assertTrue(text.contains("TMDB 장르: 드라마"));assertTrue(text.contains("개인별 추천 이유·적합성을 확인한 결과는 아니에요"));
        assertFalse(text.contains("ENDING_SECRET"));assertFalse(text.contains("TMDB 줄거리:"));assertFalse(text.contains("TMDB 출연진"));
    }
    @Test void presentationDoesNotAuthorizeWebResearchOrAvailabilityEnrichment(){
        @SuppressWarnings("unchecked") org.springframework.beans.factory.ObjectProvider<OttDetailEnrichment> ott=mock(org.springframework.beans.factory.ObjectProvider.class);
        @SuppressWarnings("unchecked") org.springframework.beans.factory.ObjectProvider<WebResearchDetailEnrichment> research=mock(org.springframework.beans.factory.ObjectProvider.class);
        service=new ExternalDiscoveryEnrichment(tool,ott,research);
        presented(presentedData(),new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,true,"관람평도 줄거리만 짧게 스포일러 없이"));
        verifyNoInteractions(ott,research);verify(tool,times(1)).getExternal(any(),any(),any());verifyNoMoreInteractions(tool);
    }
    @Test void presentationCannotBypassExternalIdentityOrUnavailableStatus(){
        var ref=com.example.recommend.chat.domain.ExternalWorkReference.from(data(2020));var budget=new TurnBudget(new AiProperties());
        budget.presentation(new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,true,"줄거리만 짧게 스포일러 없이"));
        for(var result:List.of(new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.FOUND,data(2021),false),new TmdbCatalogTool.ExternalResult(TmdbHttpClient.Status.UNAVAILABLE,null,false))){
            when(tool.getExternal(eq(ref),any(),any())).thenReturn(result);
            var response=service.detail(ref,"그 작품 줄거리만 짧게 스포일러 없이",budget);
            assertTrue(response.message().contains("지금 함께 확인하지 못했어요"));assertFalse(response.message().contains("2021"));
            assertEquals(List.of(ref),response.externalReferences());assertTrue(response.contentIds().isEmpty());assertFalse(response.catalogGrounded());
        }
        verify(tool,times(2)).getExternal(any(),any(),any());verifyNoMoreInteractions(tool);
    }
    TmdbMetadata discoveryData(long id,int minutes,String overview){
        return new TmdbMetadata(TmdbMetadata.Media.MOVIE,id,"요리 작품"+id,"Cooking",overview,false,LocalDate.of(2020,1,1),List.of("드라마"),minutes,List.of(),null,
                List.of(),List.of(),List.of(),false,"UNKNOWN","https://www.themoviedb.org/movie/"+id,"ko-KR",Instant.EPOCH);
    }
    @Test void presentedCountIsAppliedAfterHardFiltersAndOnlyShownReferencesAreReturned(){
        String question="요리 90분 이하 한 편만 스포일러 없이";
        var minutes=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        var planned=new RecommendationCriteria(List.of(topic,minutes),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW);
        var state=com.example.recommend.chat.domain.RecommendationProvenance.conditionState(question,planned.constraints());
        var original=new ChatResponse("카탈로그 후보 없음",null,false,List.of(),state);var budget=new TurnBudget(new AiProperties());
        budget.presentation(new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,true,"한 편만 스포일러 없이"));
        var good=discoveryData(78,85,"요리 ENDING_SECRET");
        for(int firstMinutes:List.of(90,150)){
            var first=discoveryData(77,firstMinutes,"요리 ENDING_SECRET");when(tool.discover(eq("요리"),any(),any())).thenReturn(List.of(first,good));
            var result=service.supplement(original,planned,question,budget);
            assertEquals(List.of(com.example.recommend.chat.domain.ExternalWorkReference.from(firstMinutes==90?first:good)),result.externalReferences());
            assertFalse(result.message().contains(firstMinutes==90?"요리 작품78":"요리 작품77"));assertFalse(result.message().contains("ENDING_SECRET"));
            assertTrue(result.message().contains("원문 줄거리는 생략"));assertSame(state,result.provenance());assertTrue(result.contentIds().isEmpty());assertFalse(result.catalogGrounded());
        }
        verify(tool,times(2)).discover(eq("요리"),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }
    @Test void presentedPlotOnlyBriefKeepsUnicodeAndDoesNotDuplicateTheReasonQuote(){
        var data=discoveryData(77,90,"요리 "+"🎬".repeat(240));when(tool.discover(anyString(),any(),any())).thenReturn(List.of(data));
        var budget=new TurnBudget(new AiProperties());budget.presentation(new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,false,"줄거리만 짧게"));
        String text=service.supplement(empty,criteria,"요리 줄거리만 짧게",budget).message();
        assertTrue(text.contains("TMDB 줄거리: 요리 "));assertTrue(text.contains("…"));assertFalse(text.contains("🎬".repeat(121)));
        assertTrue(text.codePoints().noneMatch(c->c>=0xD800&&c<=0xDFFF));assertFalse(text.contains("요청 연결 단서"));assertFalse(text.contains("TMDB 장르:"));assertTrue(text.contains(data.sourceUrl()));
    }
    @Test void presentedReasonsRetainPublicEvidenceOnlyWhenSpoilerAvoidanceIsNotRequested(){
        when(tool.discover(anyString(),any(),any())).thenReturn(List.of(discoveryData(77,90,"요리 ENDING_SECRET 내용을 다룬다.")));
        for(boolean spoilerFree:List.of(false,true)){
            var budget=new TurnBudget(new AiProperties());budget.presentation(new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,spoilerFree,"이유만 짧게"));
            String text=service.supplement(empty,criteria,"요리 이유만 짧게",budget).message();
            assertEquals(!spoilerFree,text.contains("ENDING_SECRET"));assertEquals(!spoilerFree,text.contains("요청 연결 단서"));assertFalse(text.contains("TMDB 줄거리:"));
            assertTrue(text.contains("TMDB 장르: 드라마"));assertTrue(text.contains("주제 적합성·현재 시청 가능 여부는 미확인"));
        }
    }
    @Test void presentedCountDoesNotFillWithIneligibleCandidatesOrSearchHistoryOnlyTerms(){
        var minutes=new RecommendationConstraint(RecommendationConstraint.Kind.MINUTES_MAX,"90","90분 이하",List.of());
        var bounded=new RecommendationCriteria(List.of(topic,minutes),Set.of(),Set.of(),false);
        var budget=new TurnBudget(new AiProperties());budget.presentation(new ResponsePresentation(3,ResponsePresentation.Focus.FULL,true,true,"세 편만 짧게 스포일러 없이"));
        when(tool.discover(anyString(),any(),any())).thenReturn(List.of(discoveryData(77,150,"요리 ENDING_SECRET"),discoveryData(78,85,"요리 ENDING_SECRET")));
        var result=service.supplement(empty,bounded,"요리 90분 이하 세 편만 짧게 스포일러 없이",budget);
        assertEquals(1,result.externalReferences().size());assertEquals(78,result.externalReferences().get(0).tmdbId());assertTrue(result.message().contains("조건 일치 후보는 1편"));assertTrue(result.message().contains("조건을 완화하지 않았어요"));assertFalse(result.message().contains("ENDING_SECRET"));
        when(tool.discover(anyString(),any(),any())).thenReturn(List.of(discoveryData(77,150,"요리")));
        assertSame(empty,service.supplement(empty,bounded,"요리 90분 이하 세 편만 짧게 스포일러 없이",budget));
        clearInvocations(tool);assertSame(empty,service.supplement(empty,bounded,"그대로 세 편만 짧게 스포일러 없이",budget));verifyNoInteractions(tool);
    }
    @Test void carriesMatchingConditionOnlyCheckpointWithoutAddingQueriesOrCatalogIds(){
        String question="장르 제한은 풀고 요리 추천";
        var planned=new RecommendationCriteria(List.of(topic),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.RESET);
        var state=com.example.recommend.chat.domain.RecommendationProvenance.conditionState(question,List.of(topic));
        var original=new ChatResponse("카탈로그 후보 부족",null,false,List.of(),state);
        when(tool.discover(eq("요리"),any(),any())).thenReturn(List.of(data(2020)));
        var result=service.supplement(original,planned,question,new TurnBudget(new AiProperties()));
        assertSame(state,result.provenance());assertFalse(result.catalogGrounded());assertTrue(result.contentIds().isEmpty());
        assertEquals(1,result.externalReferences().size());assertTrue(result.provenance().works().isEmpty());
        verify(tool,times(1)).discover(eq("요리"),any(),any());verifyNoMoreInteractions(tool);
    }
    @Test void mismatchedOrUnplannedCheckpointIsRejectedBeforeExternalLookup(){
        String question="요리 추천";
        var planned=new RecommendationCriteria(List.of(topic),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW);
        var stale=com.example.recommend.chat.domain.RecommendationProvenance.conditionState("다른 질문",List.of(topic));
        var wrong=com.example.recommend.chat.domain.RecommendationProvenance.conditionState(question,List.of());
        for(var state:List.of(stale,wrong))assertThrows(ChatException.class,()->service.supplement(
                new ChatResponse("후보 부족",null,false,List.of(),state),planned,question,new TurnBudget(new AiProperties())));
        var state=com.example.recommend.chat.domain.RecommendationProvenance.conditionState(question,List.of(topic));
        assertThrows(ChatException.class,()->service.supplement(new ChatResponse("후보 부족",null,false,List.of(),state),criteria,question,new TurnBudget(new AiProperties())));
        verifyNoInteractions(tool);
    }
}
