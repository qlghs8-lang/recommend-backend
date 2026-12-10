package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.tmdb.*;
import org.junit.jupiter.api.Test;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalTitleLookupTest {
    TmdbCatalogTool tool=mock(TmdbCatalogTool.class);
    ExternalDiscoveryEnrichment service=new ExternalDiscoveryEnrichment(tool);
    ChatResponse miss=new ChatResponse("카탈로그 없음",null,false);
    ChatIntent intent=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"amazing digital circus",null,null);
    String question="amazing digital circus라는 애니메이션 알아?";
    TurnBudget budget(){return new TurnBudget(new AiProperties());}
    TmdbMetadata data(long id,String original,int year,TmdbMetadata.Media media){
        return new TmdbMetadata(media,id,"가상 서커스",original,"확인된 공개 줄거리",false,LocalDate.of(year,1,1),List.of("애니메이션"),90,List.of(25),null,List.of(),List.of(),List.of(),false,"UNKNOWN","https://www.themoviedb.org/"+(media==TmdbMetadata.Media.TV?"tv/":"movie/")+id,"ko-KR",Instant.now());
    }
    void found(TmdbMetadata... data){when(tool.findTitle(anyString(),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data)));}
    @Test void localizedTitleIsBoundToOriginalAndRenderedWithoutExtraLookup(){
        found(data(7,"The Amazing Digital Circus",2023,TmdbMetadata.Media.TV));
        var result=service.lookupTitle(miss,intent,question,budget());
        assertTrue(result.message().contains("가상 서커스"));assertTrue(result.message().contains("원제: The Amazing Digital Circus"));assertTrue(result.message().contains("확인된 공개 줄거리"));
        assertEquals(7,result.externalReferences().get(0).tmdbId());assertTrue(result.contentIds().isEmpty());assertFalse(result.catalogGrounded());assertNull(result.provenance());
        verify(tool).findTitle(eq("amazing digital circus"),any(),eq(Duration.ofSeconds(5)));verifyNoMoreInteractions(tool);
    }
    @Test void sequelSubstringsAndWrongYearOrMediaNeverBecomeSelectedFacts(){
        found(data(7,"The Amazing Digital Circus 2",2023,TmdbMetadata.Media.TV));
        assertTrue(service.lookupTitle(miss,intent,question,budget()).externalReferences().isEmpty());
        found(data(7,"The Amazing Digital Circus",2023,TmdbMetadata.Media.TV));
        var wrongYear=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,intent.title(),null,2024);
        assertTrue(service.lookupTitle(miss,wrongYear,question+" 2024",budget()).externalReferences().isEmpty());
        var movie=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.MOVIE,intent.title(),null,null);
        assertTrue(service.lookupTitle(miss,movie,question,budget()).externalReferences().isEmpty());
    }
    @Test void ambiguityListsTwoTrustedChoicesInsteadOfPickingFirst(){
        found(data(7,"The Amazing Digital Circus",2023,TmdbMetadata.Media.TV),data(8,"Amazing Digital Circus",2024,TmdbMetadata.Media.MOVIE));
        var result=service.lookupTitle(miss,intent,question,budget());assertEquals(2,result.externalReferences().size());assertTrue(result.message().contains("여러 개"));assertFalse(result.message().contains("확인된 공개 줄거리"));
    }
    @Test void catalogMatchesBoundaryClarificationHistoryOnlyTitleAndIdsDoNotSearch(){
        var registered=new ChatResponse("등록",null,true,List.of(42L));assertSame(registered,service.lookupTitle(registered,intent,question,budget()));
        assertSame(miss,service.lookupTitle(miss,intent,"다른 작품 알려줘",budget()));
        assertSame(miss,service.lookupTitle(miss,intent,"\"amazing digital circus 2\" 알아?",budget()));
        var id=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,42L,null);assertSame(miss,service.lookupTitle(miss,id,"ID42 상세",budget()));verifyNoInteractions(tool);
    }
    @Test void disabledReturnsOriginalAndFailureNeverClaimsSuccessfulSearch(){
        when(tool.findTitle(anyString(),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.DISABLED,List.of()));assertSame(miss,service.lookupTitle(miss,intent,question,budget()));
        when(tool.findTitle(anyString(),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.TIMEOUT,List.of()));
        var result=service.lookupTitle(miss,intent,question,budget());assertTrue(result.message().contains("완료하지 못했어요"));assertTrue(result.externalReferences().isEmpty());
    }
    @Test void rejectsUnsafeProviderIdentityEvenWithMatchingOriginalTitle(){
        var invalid=new TmdbMetadata(TmdbMetadata.Media.TV,7,"<bad>","Amazing Digital Circus","untrusted",false,LocalDate.of(2023,1,1),List.of(),null,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","https://evil.invalid/","ko-KR",Instant.now());
        found(invalid);var result=service.lookupTitle(miss,intent,question,budget());assertTrue(result.externalReferences().isEmpty());assertFalse(result.message().contains("untrusted"));
    }
}
