package com.example.recommend.chat.tmdb;

import org.junit.jupiter.api.Test;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalIdentityReadinessTest {
    static TmdbMetadata data(TmdbMetadata.Media m,long id,String title,String original,String date){
        return new TmdbMetadata(m,id,title,original,"",false,LocalDate.parse(date),List.of(),null,List.of(),null,List.of(),List.of(),List.of(),false,"FEATURE","https://www.themoviedb.org/"+(m==TmdbMetadata.Media.MOVIE?"movie/":"tv/")+id,"ko-KR",Instant.now());
    }
    @Test void fixedQueriesUseProductIdentityMatchingAndNeverNeedDatabase(){
        var tool=mock(TmdbCatalogTool.class);
        when(tool.findTitle(eq("amazing digital circus"),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data(TmdbMetadata.Media.TV,261145,"어메이징 디지털 서커스","The Amazing Digital Circus","2023-10-13"))));
        when(tool.findTitle(eq("대도시의 사랑법"),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data(TmdbMetadata.Media.MOVIE,1,"대도시의 사랑법","Love in the Big City","2024-01-01"),data(TmdbMetadata.Media.TV,2,"대도시의 사랑법","Love in the Big City","2024-01-02"))));
        var report=ExternalIdentityReadinessCheck.inspect(tool);assertEquals(6,report.get("maxTmdbGets"));assertEquals(0,report.get("openAiCalls"));assertEquals(0,report.get("databaseCalls"));
        var rows=(List<?>)report.get("queries");assertEquals(2,rows.size());assertEquals(2,((List<?>)((Map<?,?>)rows.get(1)).get("candidates")).size());verify(tool,times(2)).findTitle(anyString(),any(),any());verifyNoMoreInteractions(tool);
    }
    @Test void mismatchAndUnavailableRemainUnconfirmedRatherThanInventingIdentity(){
        var tool=mock(TmdbCatalogTool.class);when(tool.findTitle(anyString(),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(data(TmdbMetadata.Media.MOVIE,3,"다른 작품","Other","2024-01-01"))))
                .thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.UNAVAILABLE,List.of()));
        var report=ExternalIdentityReadinessCheck.inspect(tool);for(var row:(List<?>)report.get("queries"))assertTrue(((List<?>)((Map<?,?>)row).get("candidates")).isEmpty());
    }
}
