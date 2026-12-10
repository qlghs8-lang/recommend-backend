package com.example.recommend.chat.tmdb;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalIdentityV2PreflightTest {
    @TempDir Path temp;
    static TmdbMetadata tv(){return ExternalIdentityReadinessTest.data(TmdbMetadata.Media.TV,261145,"어메이징 디지털 서커스","The Amazing Digital Circus","2023-10-13");}
    static TmdbMetadata movie(){return ExternalIdentityReadinessTest.data(TmdbMetadata.Media.MOVIE,1154154,"대도시의 사랑법","Love in the Big City","2024-10-01");}
    @Test void fixedTvTitleAndMovieIdUsePublicProductMetadataOnly(){
        var tool=mock(TmdbCatalogTool.class);var http=mock(TmdbHttpClient.class);
        when(tool.findTitle(eq("amazing digital circus"),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(tv())));
        when(http.fetch(eq(TmdbMetadata.Media.MOVIE),eq(1154154L),any())).thenReturn(new TmdbHttpClient.Fetch(TmdbHttpClient.Status.FOUND,movie()));
        var report=ExternalIdentityV2PreflightCheck.inspect(tool,http);assertEquals(1,((List<?>)report.get("tvCandidates")).size());
        assertEquals(1154154L,((Map<?,?>)report.get("movie")).get("tmdbId"));verify(tool).findTitle(eq("amazing digital circus"),any(),any());
        verify(http).fetch(eq(TmdbMetadata.Media.MOVIE),eq(1154154L),any());verifyNoMoreInteractions(tool,http);
    }
    @Test void ambiguousOrUnavailableTvStopsBeforeAnotherPublicRead(){
        for(var found:List.of(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(tv(),tv())),
                             new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.UNAVAILABLE,List.of()))){
            var tool=mock(TmdbCatalogTool.class);var http=mock(TmdbHttpClient.class);when(tool.findTitle(anyString(),any(),any())).thenReturn(found);
            assertThrows(IllegalStateException.class,()->ExternalIdentityV2PreflightCheck.inspect(tool,http));verifyNoInteractions(http);
        }
    }
    @Test void wrongMovieIdentityCannotBeCertified(){
        var tool=mock(TmdbCatalogTool.class);var http=mock(TmdbHttpClient.class);
        when(tool.findTitle(anyString(),any(),any())).thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND,List.of(tv())));
        when(http.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(TmdbHttpClient.Status.FOUND,tv()));
        assertThrows(IllegalStateException.class,()->ExternalIdentityV2PreflightCheck.inspect(tool,http));
    }
    @Test void everyAttemptIsDurableAndSixIsAnAbsoluteLimit()throws Exception{
        var counter=new ExternalIdentityV2PreflightCheck.Attempts(temp);
        for(int i=1;i<=6;i++){counter.before("SEARCH");assertTrue(Files.isRegularFile(temp.resolve("attempt-"+i+".lock")));}
        assertThrows(IllegalStateException.class,()->counter.before("SEARCH"));assertEquals(6,counter.count());assertFalse(Files.exists(temp.resolve("attempt-7.lock")));
        var next=new ExternalIdentityV2PreflightCheck.Attempts(temp);assertThrows(IllegalStateException.class,()->next.before("SEARCH"));
    }
}
