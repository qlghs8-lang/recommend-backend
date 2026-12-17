package com.example.recommend.chat.tmdb;

import com.example.recommend.chat.client.ProductionStudio;
import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.config.AiProperties;
import org.junit.jupiter.api.*;
import org.springframework.dao.DataAccessResourceFailureException;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicLong;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static com.example.recommend.chat.tmdb.TmdbHttpClient.Status.*;

class TmdbCatalogToolTest {
    TmdbProperties properties=new TmdbProperties(); TmdbHttpClient client=mock(TmdbHttpClient.class);
    TmdbSourceRepository sources=mock(TmdbSourceRepository.class); AtomicLong clock=new AtomicLong();
    TmdbCatalogTool tool;
    @BeforeEach void start() {
        properties.setEnabled(true); properties.setReadAccessToken("synthetic-tmdb-test-token");
        when(sources.find(anyLong())).thenAnswer(call -> Optional.of(mapping(call.getArgument(0))));
        when(client.fetch(any(),anyLong(),any())).thenAnswer(call -> new TmdbHttpClient.Fetch(FOUND,data(call.getArgument(0),call.getArgument(1))));
        tool=new TmdbCatalogTool(properties,client,sources,clock::get);
    }
    @Test void disabledAndOutOfScopeRequestsNeverReadDatabaseOrProvider() {
        assertEquals(NOT_ALLOWED,session(budget()).getMetadata(99).status());
        properties.setEnabled(false); assertEquals(DISABLED,session(budget()).getMetadata(1).status());
        verifyNoInteractions(sources,client);
    }
    @Test void sourceCacheIsReusedButMappingIsRecheckedOnEveryReturn() {
        var one=session(budget()).getMetadata(1); var two=session(budget()).getMetadata(1);
        assertEquals(FOUND,one.status()); assertFalse(one.cacheHit()); assertTrue(two.cacheHit());
        assertEquals(1,two.contentId()); assertEquals(101,two.metadata().tmdbId());
        verify(client,times(1)).fetch(any(),anyLong(),any()); verify(sources,times(4)).find(1);
    }
    @Test void missingMappingAndDeletedOrRemappedContentCannotProduceFacts() {
        when(sources.find(1)).thenReturn(Optional.empty());
        assertEquals(NO_MAPPING,session(budget()).getMetadata(1).status()); verifyNoInteractions(client);
        when(sources.find(1)).thenReturn(Optional.of(mapping(1)),Optional.empty());
        var result=session(budget()).getMetadata(1); assertEquals(CHANGED,result.status()); assertNull(result.metadata());
    }
    @Test void missingImporterTableIsSanitizedWithoutRemoteCalls() {
        when(sources.find(1)).thenThrow(new DataAccessResourceFailureException("private connection string"));
        assertEquals(UNAVAILABLE,session(budget()).getMetadata(1).status()); verifyNoInteractions(client);
    }
    @Test void cacheExpiresAndDoesNotServeStaleFactsOnUpstreamFailure() {
        properties.setCacheTtlSeconds(1); session(budget()).getMetadata(1); clock.set(Duration.ofSeconds(1).toNanos());
        when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(UNAVAILABLE,null));
        var result=session(budget()).getMetadata(1); assertEquals(UNAVAILABLE,result.status()); assertNull(result.metadata());
        verify(client,times(2)).fetch(any(),anyLong(),any());
    }
    @Test void cacheCapacityEvictsLeastRecentlyUsedEntries() {
        properties.setCacheMaxEntries(1);session(budget()).getMetadata(1);session(budget()).getMetadata(2);
        assertFalse(session(budget()).getMetadata(1).cacheHit()); verify(client,times(3)).fetch(any(),anyLong(),any());
    }
    @Test void sharedTurnBudgetBlocksFourthRequestAcrossSessionsAndRetryOfUnknownResult() {
        var budget=budget(); when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(UNAVAILABLE,null));
        assertEquals(UNAVAILABLE,session(budget).getMetadata(1).status());
        assertEquals(LIMIT_REACHED,session(budget).getMetadata(1).status());
        assertEquals(UNAVAILABLE,session(budget).getMetadata(2).status());
        assertEquals(UNAVAILABLE,session(budget).getMetadata(3).status());
        assertEquals(LIMIT_REACHED,session(budget).getMetadata(4).status()); verify(client,times(3)).fetch(any(),anyLong(),any());
    }
    @Test void globalRateLimitCountsFailuresAndCacheHitsDoNotConsumeNetworkSlots() {
        properties.setRequestsPerMinute(1);assertEquals(FOUND,session(budget()).getMetadata(1).status());
        assertTrue(session(budget()).getMetadata(1).cacheHit());assertEquals(BUSY,session(budget()).getMetadata(2).status());
        clock.set(Duration.ofMinutes(1).toNanos());assertEquals(FOUND,session(budget()).getMetadata(2).status());
        verify(client,times(2)).fetch(any(),anyLong(),any());
    }
    @Test void concurrentLimitRejectsExtraWorkWithoutWaiting() throws Exception {
        properties.setMaxConcurrent(1);tool=new TmdbCatalogTool(properties,client,sources,clock::get);
        var entered=new CountDownLatch(1);var release=new CountDownLatch(1);
        when(client.fetch(any(),anyLong(),any())).thenAnswer(call -> {
            entered.countDown();release.await(2,TimeUnit.SECONDS);return new TmdbHttpClient.Fetch(FOUND,data(call.getArgument(0),call.getArgument(1)));
        });
        var first=CompletableFuture.supplyAsync(()->session(budget()).getMetadata(1));
        try {assertTrue(entered.await(1,TimeUnit.SECONDS));assertEquals(BUSY,session(budget()).getMetadata(2).status());}
        finally {release.countDown();}
        assertEquals(FOUND,first.get(2,TimeUnit.SECONDS).status());verify(client,times(1)).fetch(any(),anyLong(),any());
    }
    @Test void wrongProviderBindingAndInvalidToolScopeAreRejected() {
        when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(FOUND,data(TmdbMetadata.Media.TV,999)));
        assertEquals(INVALID_RESPONSE,session(budget()).getMetadata(1).status());
        assertThrows(IllegalArgumentException.class,()->tool.session(List.of(-1L),budget()));
        assertThrows(IllegalArgumentException.class,()->tool.session(Collections.nCopies(13,1L),budget()));
    }
    @Test void directTitleLookupSharesSearchAndTwoDetailsBudgetWithDiscovery(){
        when(client.fetch(any(),anyLong(),any())).thenAnswer(c->{TmdbMetadata.Media media=c.getArgument(0);long id=c.getArgument(1);return new TmdbHttpClient.Fetch(FOUND,new TmdbMetadata(media,id,"작품","","",false,LocalDate.of(2020,1,1),List.of(),null,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","https://www.themoviedb.org/"+(media==TmdbMetadata.Media.TV?"tv/":"movie/")+id,"ko-KR",Instant.EPOCH));});
        when(client.search(eq("Public title 2"),any())).thenReturn(new TmdbHttpClient.Search(FOUND,List.of(new TmdbHttpClient.Reference(TmdbMetadata.Media.MOVIE,101,"작품"),new TmdbHttpClient.Reference(TmdbMetadata.Media.TV,102,"작품"),new TmdbHttpClient.Reference(TmdbMetadata.Media.TV,103,"작품"))));
        var budget=budget();var result=tool.findTitle("Public title 2",budget,Duration.ofSeconds(5));assertEquals(2,result.candidates().size());
        assertEquals(FOUND,tool.getExternal(com.example.recommend.chat.domain.ExternalWorkReference.from(result.candidates().get(0)),budget,Duration.ofSeconds(5)).status());
        assertEquals(LIMIT_REACHED,tool.findTitle("Public title 2",budget,Duration.ofSeconds(5)).status());
        verify(client,times(1)).search(anyString(),any());verify(client,times(2)).fetch(any(),anyLong(),any());verifyNoInteractions(sources);
    }
    @Test void directTitleLookupDistinguishesUnavailableFromEmptyAndKeepsTopicGuard(){
        when(client.search(anyString(),any())).thenReturn(new TmdbHttpClient.Search(UNAVAILABLE,List.of()));
        assertEquals(UNAVAILABLE,tool.findTitle("Public title",budget(),Duration.ofSeconds(5)).status());
        assertTrue(tool.discover("Public title 2",budget(),Duration.ofSeconds(5)).isEmpty());
        assertEquals(NOT_ALLOWED,tool.findTitle("https://evil.invalid",budget(),Duration.ofSeconds(5)).status());verify(client,times(1)).search(anyString(),any());
        properties.setEnabled(false);assertEquals(DISABLED,tool.findTitle("Public title",budget(),Duration.ofSeconds(5)).status());
    }
    @Test void namedStudioResolvesExactCompanyBeforeDiscoveryWithinThreeReads() {
        var media = TmdbMetadata.Media.MOVIE;
        when(client.searchCompanies(eq("Sony Pictures"), any())).thenReturn(new TmdbHttpClient.SearchResults<>(
                FOUND, List.of(new TmdbHttpClient.Company(71, "Sony Pictures Animation"),
                        new TmdbHttpClient.Company(72, "Sony Pictures"), new TmdbHttpClient.Company(73, "Sony Pictures Entertainment"),
                        new TmdbHttpClient.Company(34, "Sony Pictures"))));
        when(client.discoverStudio(eq(Set.of(34)), eq(media), eq(false), any())).thenReturn(new TmdbHttpClient.Search(FOUND,
                List.of(new TmdbHttpClient.Reference(media, 101, "작품"), new TmdbHttpClient.Reference(media, 102, "작품"))));
        when(client.fetch(eq(media), eq(101L), any())).thenReturn(new TmdbHttpClient.Fetch(FOUND,
                new TmdbMetadata(media, 101, "작품", "", "", false, LocalDate.of(2020, 1, 1), List.of(), null,
                        List.of(), null, List.of(), List.of(), List.of(), false, "FEATURE",
                        "https://www.themoviedb.org/movie/101", "ko-KR", Instant.EPOCH, Set.of(34))));
        var budget = budget();
        var result = tool.discoverNamedStudio("소니", media, false, budget, Duration.ofSeconds(5));
        assertEquals(FOUND, result.status());
        assertEquals(Map.of(34, "Sony Pictures"), result.companies());
        assertEquals(1, result.candidates().size());
        assertEquals(LIMIT_REACHED, tool.findTitle("Public title",budget,Duration.ofSeconds(5)).status());
        verify(client).fetch(eq(media), eq(101L), any());
        verify(client, never()).fetch(eq(media), eq(102L), any());
        verifyNoInteractions(sources);
    }

    @Test void companyNamesCanBeArbitraryButAmbiguousAndFuzzyMatchesNeverTriggerDiscovery() {
        var media = TmdbMetadata.Media.MOVIE;
        when(client.searchCompanies(eq("Orbit A24"), any())).thenReturn(
                new TmdbHttpClient.SearchResults<>(FOUND, List.of(new TmdbHttpClient.Company(70, "Orbit A24 Films"))),
                new TmdbHttpClient.SearchResults<>(FOUND, List.of(new TmdbHttpClient.Company(71, "Orbit A24"),
                        new TmdbHttpClient.Company(72, "Orbit A24"))));
        assertEquals(NOT_FOUND, tool.discoverNamedStudio("Orbit A24", media, false, budget(), Duration.ofSeconds(5)).status());
        assertEquals(AMBIGUOUS, tool.discoverNamedStudio("Orbit A24", media, false, budget(), Duration.ofSeconds(5)).status());
        verify(client, never()).discoverStudio(anySet(), any(), anyBoolean(), any());
        verify(client, never()).discoverStudio(any(ProductionStudio.class), any(), anyBoolean(), any());
        verify(client, never()).fetch(any(), anyLong(), any());
        verifyNoInteractions(sources);
    }
    @Test void discoverySharesThreeRequestBudgetAndNeverReadsInternalMappings(){
        when(client.search(eq("요리"),any())).thenReturn(new TmdbHttpClient.Search(FOUND,List.of(new TmdbHttpClient.Reference(TmdbMetadata.Media.MOVIE,101,"작품"),new TmdbHttpClient.Reference(TmdbMetadata.Media.MOVIE,102,"작품"),new TmdbHttpClient.Reference(TmdbMetadata.Media.MOVIE,103,"작품"))));
        var budget=budget();tool.discover("요리",budget,Duration.ofSeconds(5));tool.discover("요리",budget,Duration.ofSeconds(5));
        verify(client,times(1)).search(anyString(),any());verify(client,times(2)).fetch(any(),anyLong(),any());verifyNoInteractions(sources);
        assertEquals(LIMIT_REACHED,session(budget).getMetadata(4).status());
    }
    @Test void externalReferenceUsesSharedCacheWithoutReadingCatalogMappings(){
        var data=externalData();var ref=com.example.recommend.chat.domain.ExternalWorkReference.from(data);
        when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(FOUND,data));
        assertEquals(FOUND,tool.getExternal(ref,budget(),Duration.ofSeconds(5)).status());assertTrue(tool.getExternal(ref,budget(),Duration.ofSeconds(5)).cacheHit());
        verify(client,times(1)).fetch(eq(TmdbMetadata.Media.MOVIE),eq(101L),any(Duration.class));verifyNoInteractions(sources);
    }
    @Test void externalSnapshotRecheckUsesOnlySameUnexpiredCachedValueWithoutNetwork(){
        var data=externalData();var ref=com.example.recommend.chat.domain.ExternalWorkReference.from(data);var budget=budget();
        when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(FOUND,data));
        assertFalse(tool.isExternalCurrent(ref,data,budget));assertEquals(FOUND,tool.getExternal(ref,budget,Duration.ZERO).status());assertTrue(tool.isExternalCurrent(ref,data,budget));
        properties.setCacheTtlSeconds(1);clock.set(Duration.ofSeconds(1).toNanos());assertFalse(tool.isExternalCurrent(ref,data,budget));verify(client,times(1)).fetch(any(),anyLong(),any());verifyNoInteractions(sources);
    }
    @Test void externalIdentityMismatchAndFailedAttemptsCannotBeRetriedWithinTurn(){
        var ref=com.example.recommend.chat.domain.ExternalWorkReference.from(externalData());var budget=budget();
        when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(FOUND,data(TmdbMetadata.Media.TV,999)));
        assertEquals(CHANGED,tool.getExternal(ref,budget,Duration.ofSeconds(5)).status());assertEquals(LIMIT_REACHED,tool.getExternal(ref,budget,Duration.ofSeconds(5)).status());verify(client,times(1)).fetch(any(),anyLong(),any());verifyNoInteractions(sources);
    }
    @Test void trendFeedPlusTwoDetailsShareExistingThreeRequestBudgetAndMetadataCache(){
        stubTrend();var budget=budget();var first=tool.trending(com.example.recommend.chat.client.ChatIntent.Media.ANY,com.example.recommend.chat.client.TrendingDiscovery.Window.WEEK,budget,Duration.ofSeconds(5));
        assertEquals(FOUND,first.status());assertEquals(2,first.candidates().size());assertFalse(first.cacheHit());
        assertEquals(LIMIT_REACHED,session(budget).getMetadata(4).status());
        var second=tool.trending(com.example.recommend.chat.client.ChatIntent.Media.ANY,com.example.recommend.chat.client.TrendingDiscovery.Window.WEEK,budget(),Duration.ofSeconds(5));
        assertEquals(first.candidates(),second.candidates());assertTrue(second.cacheHit());assertEquals(first.fetchedAt(),second.fetchedAt());
        verify(client,times(1)).trending(any(),any(),any());verify(client,times(2)).fetch(any(),anyLong(),any());verify(sources).find(4);verifyNoMoreInteractions(sources);
    }
    @Test void trendFeedExpiresWithinFifteenMinutesAndNeverFallsBackToStaleFeed(){
        stubTrend();var media=com.example.recommend.chat.client.ChatIntent.Media.ANY;var window=com.example.recommend.chat.client.TrendingDiscovery.Window.WEEK;
        tool.trending(media,window,budget(),Duration.ofSeconds(5));clock.set(Duration.ofMinutes(15).toNanos());
        when(client.trending(any(),any(),any())).thenReturn(new TmdbHttpClient.Trends(UNAVAILABLE,List.of(),null));
        var result=tool.trending(media,window,budget(),Duration.ofSeconds(5));assertEquals(UNAVAILABLE,result.status());assertTrue(result.candidates().isEmpty());assertNull(result.fetchedAt());
        verify(client,times(2)).trending(any(),any(),any());
    }
    @Test void trendFailureCountsAgainstRateAndTurnLimitsAndNeverRetries(){
        when(client.trending(any(),any(),any())).thenReturn(new TmdbHttpClient.Trends(UNAVAILABLE,List.of(),null));var budget=budget();
        var media=com.example.recommend.chat.client.ChatIntent.Media.MOVIE;var window=com.example.recommend.chat.client.TrendingDiscovery.Window.DAY;
        assertEquals(UNAVAILABLE,tool.trending(media,window,budget,Duration.ZERO).status());assertEquals(LIMIT_REACHED,tool.trending(media,window,budget,Duration.ZERO).status());
        properties.setRequestsPerMinute(1);assertEquals(BUSY,tool.trending(media,window,budget(),Duration.ZERO).status());verify(client,times(1)).trending(any(),any(),any());
        properties.setEnabled(false);assertEquals(DISABLED,tool.trending(media,window,budget(),Duration.ZERO).status());
    }
    @Test void trendWrongDetailIdentityAndMissingOrChangedMappingNeverProduceRegisteredIds(){
        stubTrend();when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(FOUND,data(TmdbMetadata.Media.TV,999)));
        var result=tool.trending(com.example.recommend.chat.client.ChatIntent.Media.ANY,com.example.recommend.chat.client.TrendingDiscovery.Window.WEEK,budget(),Duration.ZERO);
        assertEquals(CHANGED,result.status());assertTrue(result.candidates().isEmpty());
        when(sources.findExternal(any(),anyLong())).thenReturn(Optional.of(new TmdbSourceRepository.Mapping(1,TmdbMetadata.Media.MOVIE,101,"外部",LocalDate.of(2020,1,1))));
        assertTrue(tool.registered(externalData(),budget()).isEmpty());
        when(sources.findExternal(any(),anyLong())).thenThrow(new DataAccessResourceFailureException("private database"));assertTrue(tool.registered(externalData(),budget()).isEmpty());
    }
    private void stubTrend(){
        var data=externalData();when(client.fetch(any(),anyLong(),any())).thenAnswer(c->{long id=c.getArgument(1);return new TmdbHttpClient.Fetch(FOUND,new TmdbMetadata(data.media(),id,data.title(),"",data.overview(),false,data.releaseDate(),data.genres(),100,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","https://www.themoviedb.org/movie/"+id,"ko-KR",Instant.EPOCH));});
        when(client.trending(any(),any(),any())).thenReturn(new TmdbHttpClient.Trends(FOUND,List.of(new TmdbHttpClient.Reference(TmdbMetadata.Media.MOVIE,101,"외부"),new TmdbHttpClient.Reference(TmdbMetadata.Media.MOVIE,102,"외부"),new TmdbHttpClient.Reference(TmdbMetadata.Media.MOVIE,103,"외부")),Instant.EPOCH));
    }
    @Test void cacheInspectionIsIdentityCheckedAndDoesNoProviderOrMappingLookup(){
        var data=externalData();when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(FOUND,data));
        tool.getExternal(com.example.recommend.chat.domain.ExternalWorkReference.from(data),budget(),Duration.ZERO);clearInvocations(client,sources);
        var mapping=new TmdbSourceRepository.Mapping(1,data.media(),data.tmdbId(),data.title(),data.releaseDate());
        var inspected=tool.inspectCached(mapping);assertEquals(TmdbCatalogTool.CacheState.FRESH,inspected.state());assertEquals(data,inspected.metadata());
        assertEquals(TmdbCatalogTool.CacheState.IDENTITY_UNVERIFIED,tool.inspectCached(new TmdbSourceRepository.Mapping(1,data.media(),101,"다른 제목",data.releaseDate())).state());
        properties.setEnabled(false);assertEquals(TmdbCatalogTool.CacheState.DISABLED,tool.inspectCached(mapping).state());verifyNoInteractions(client,sources);
    }
    @Test void cacheInspectionDoesNotEvictExpiredEntriesOrRenewTheirTtl(){
        var data=externalData();when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(FOUND,data));
        tool.getExternal(com.example.recommend.chat.domain.ExternalWorkReference.from(data),budget(),Duration.ZERO);properties.setCacheTtlSeconds(1);clock.set(Duration.ofSeconds(1).toNanos());clearInvocations(client,sources);
        var mapping=new TmdbSourceRepository.Mapping(1,data.media(),101,data.title(),data.releaseDate());
        for(int i=0;i<2;i++){var result=tool.inspectCached(mapping);assertEquals(TmdbCatalogTool.CacheState.EXPIRED,result.state());assertNull(result.metadata());}
        verifyNoInteractions(client,sources);
    }
    @Test void inspectingLruEntryCannotProtectItFromNormalEviction(){
        stubTrend();properties.setCacheMaxEntries(2);session(budget()).getMetadata(1);session(budget()).getMetadata(2);
        var mapping=new TmdbSourceRepository.Mapping(1,TmdbMetadata.Media.MOVIE,101,"외부",LocalDate.of(2020,1,1));
        assertEquals(TmdbCatalogTool.CacheState.FRESH,tool.inspectCached(mapping).state());session(budget()).getMetadata(3);clearInvocations(client,sources);
        assertEquals(TmdbCatalogTool.CacheState.MISS,tool.inspectCached(mapping).state());verifyNoInteractions(client,sources);
    }
    @Test void identityGateReusesNormalizedOriginalTitleAndMissingDateRemainsUnverified(){
        var data=new TmdbMetadata(TmdbMetadata.Media.MOVIE,101,"번역 제목","Original Title","",false,LocalDate.of(2020,1,1),List.of(),100,List.of(),null,List.of(),List.of(),List.of(),false,"FEATURE","https://www.themoviedb.org/movie/101","ko-KR",Instant.EPOCH);
        when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(FOUND,data));tool.getExternal(com.example.recommend.chat.domain.ExternalWorkReference.from(data),budget(),Duration.ZERO);clearInvocations(client,sources);
        assertEquals(TmdbCatalogTool.CacheState.FRESH,tool.inspectCached(new TmdbSourceRepository.Mapping(1,data.media(),101,"ＯＲＩＧＩＮＡＬ　ＴＩＴＬＥ",data.releaseDate())).state());
        assertEquals(TmdbCatalogTool.CacheState.IDENTITY_UNVERIFIED,tool.inspectCached(new TmdbSourceRepository.Mapping(1,data.media(),101,"번역 제목",null)).state());verifyNoInteractions(client,sources);
    }
    private static TmdbMetadata externalData(){return new TmdbMetadata(TmdbMetadata.Media.MOVIE,101,"외부","","공개 줄거리",false,LocalDate.of(2020,1,1),List.of(),100,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","https://www.themoviedb.org/movie/101","ko-KR",Instant.EPOCH);}
    private TmdbCatalogTool.Session session(TurnBudget budget) {return tool.session(List.of(1L,2L,3L,4L),budget);}
    private TurnBudget budget(){return new TurnBudget(new AiProperties());}
    private static TmdbSourceRepository.Mapping mapping(long id){return new TmdbSourceRepository.Mapping(id,TmdbMetadata.Media.MOVIE,100+id,"카탈로그",LocalDate.of(2020,1,1));}
    private static TmdbMetadata data(TmdbMetadata.Media media,long id){return new TmdbMetadata(media,id,"작품","","",false,null,List.of(),null,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","https://www.themoviedb.org/movie/"+id,"ko-KR",Instant.EPOCH);}
}
