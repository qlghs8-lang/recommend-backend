package com.example.recommend.chat.tmdb;

import org.junit.jupiter.api.Test;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class TmdbReadinessProbeTest {
    static List<TmdbReadinessProbe.Work> works() {
        return List.of(new TmdbReadinessProbe.Work(1,"MOVIE",7,"공개 영화","등록 줄거리","drama","2020-01-02",90,null),
                new TmdbReadinessProbe.Work(2,"TV",8,"공개 TV","등록 줄거리","drama","2020-01-02",null,40));
    }
    static TmdbProperties properties(){var p=new TmdbProperties();p.setEnabled(true);p.setReadAccessToken("synthetic-tmdb-probe-token");return p;}
    static TmdbMetadata data(TmdbMetadata.Media media,long id,String title){
        return new TmdbMetadata(media,id,title,title,"공개 줄거리",false,LocalDate.of(2020,1,2),List.of("drama"),90,List.of(40),null,
                List.of(new TmdbMetadata.Person(1,"배우")),List.of(new TmdbMetadata.Person(2,"감독")),List.of(),true,
                "partial","https://unused.example","ko-KR",Instant.parse("2026-11-30T00:00:00Z"));
    }
    TmdbHttpClient successful(){
        var client=mock(TmdbHttpClient.class);
        when(client.fetch(any(),anyLong(),any())).thenAnswer(call -> new TmdbHttpClient.Fetch(TmdbHttpClient.Status.FOUND,
                data(call.getArgument(0),call.getArgument(1),(long)call.getArgument(1)==7?"공개 영화":"공개 TV")));
        return client;
    }
    @Test void twoSourcesReuseActualToolCacheAndRenderRepeatableSourcedDetail() {
        var client=successful();var report=TmdbReadinessProbe.check(works(),properties(),client);
        assertEquals("PASS",report.get("status"));assertEquals(2,report.get("remoteCalls"));
        verify(client,times(2)).fetch(any(),anyLong(),any());
        assertTrue(report.toString().contains("cacheAndRepeatStable=true"));assertFalse(report.toString().contains("synthetic-tmdb-probe-token"));
    }
    @Test void upstreamFailureStopsWithoutAutomaticRetryOrSecondWork() {
        var client=mock(TmdbHttpClient.class);when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(TmdbHttpClient.Status.UNAVAILABLE,null));
        var report=TmdbReadinessProbe.check(works(),properties(),client);
        assertEquals("FAIL",report.get("status"));assertEquals(1,report.get("remoteCalls"));verify(client,times(1)).fetch(any(),anyLong(),any());
    }
    @Test void wrongIdentityCannotBeReportedAsPassOrDisplayForeignFacts() {
        var client=successful();when(client.fetch(eq(TmdbMetadata.Media.MOVIE),eq(7L),any())).thenReturn(
                new TmdbHttpClient.Fetch(TmdbHttpClient.Status.FOUND,data(TmdbMetadata.Media.MOVIE,7,"다른 작품")));
        var report=TmdbReadinessProbe.check(works(),properties(),client);
        assertEquals("FAIL",report.get("status"));assertEquals(2,report.get("remoteCalls"));
        assertTrue(report.toString().contains("IDENTITY_NOT_CONFIRMED"));assertFalse(report.toString().contains("다른 작품"));
    }
    @Test void malformedScopeFailsBeforeAnyProviderRequest() {
        var client=successful();assertThrows(IllegalArgumentException.class,()->TmdbReadinessProbe.check(List.of(works().get(0)),properties(),client));
        assertThrows(IllegalArgumentException.class,()->TmdbReadinessProbe.check(List.of(works().get(0),works().get(0)),properties(),client));
        verifyNoInteractions(client);
    }
    @Test void transportExceptionRetainsAttemptCountAndWithholdsExceptionDetails() {
        var client=mock(TmdbHttpClient.class);when(client.fetch(any(),anyLong(),any())).thenThrow(new IllegalStateException("private-token-do-not-show"));
        var report=TmdbReadinessProbe.check(works(),properties(),client);
        assertEquals("NOT_COMPLETED",report.get("status"));assertEquals(1,report.get("remoteCalls"));
        assertFalse(report.toString().contains("private-token-do-not-show"));
    }
}
