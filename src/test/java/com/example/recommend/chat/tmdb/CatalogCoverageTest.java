package com.example.recommend.chat.tmdb;

import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.service.CatalogCoverageService;
import org.h2.jdbcx.JdbcDataSource;
import org.junit.jupiter.api.*;
import org.springframework.jdbc.core.JdbcTemplate;
import java.time.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicLong;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static com.example.recommend.chat.service.CatalogCoverageService.Field.*;
import static com.example.recommend.chat.service.CatalogCoverageService.State.*;

class CatalogCoverageTest {
    JdbcTemplate jdbc;TmdbHttpClient client;TmdbCatalogTool tool;CatalogCoverageService service;AtomicLong clock=new AtomicLong();
    @BeforeEach void start(){
        var source=new JdbcDataSource();source.setURL("jdbc:h2:mem:coverage-"+UUID.randomUUID()+";DB_CLOSE_DELAY=-1");jdbc=new JdbcTemplate(source);
        jdbc.execute("CREATE TABLE contents(id BIGINT PRIMARY KEY,type VARCHAR(10),title VARCHAR(500),overview VARCHAR(2000),genres VARCHAR(200),release_date DATE,runtime_minutes INT,episode_runtime_minutes INT)");
        jdbc.execute("CREATE TABLE catalog_import_sources(content_id BIGINT,media_type VARCHAR(10),tmdb_id BIGINT)");
        jdbc.update("INSERT INTO contents VALUES(1,'MOVIE','PRIVATE_TITLE_MARKER',NULL,'Comedy','2020-01-01',0,NULL),(2,'TV','시리즈',? ,NULL,'2020-01-01',NULL,20),(3,'MOVIE','영화3',?,'Drama',NULL,NULL,NULL),(4,'OTHER',?,NULL,NULL,NULL,NULL,NULL),(5,'MOVIE','마지막','줄거리','Drama','2020-01-01',90,NULL)","　", "가".repeat(500),"\u00a0");
        jdbc.update("INSERT INTO catalog_import_sources VALUES(1,'MOVIE',101),(2,'TV',102),(3,'MOVIE',103),(3,'MOVIE',103),(4,'MOVIE',104)");
        var properties=new TmdbProperties();properties.setEnabled(true);properties.setReadAccessToken("synthetic-tmdb-test-token");properties.setCacheTtlSeconds(1);
        client=mock(TmdbHttpClient.class);var sources=new TmdbSourceRepository(source);tool=new TmdbCatalogTool(properties,client,sources,clock::get);
        var data=new TmdbMetadata(TmdbMetadata.Media.MOVIE,101,"PRIVATE_TITLE_MARKER","","PRIVATE_PLOT_MARKER",false,LocalDate.of(2020,1,1),List.of("Comedy"),85,List.of(),null,
                List.of(new TmdbMetadata.Person(1,"PRIVATE_ACTOR_MARKER")),List.of(),List.of(),true,"FEATURE","https://www.themoviedb.org/movie/101","ko-KR",Instant.parse("2026-12-12T00:00:00Z"));
        when(client.fetch(any(),anyLong(),any())).thenReturn(new TmdbHttpClient.Fetch(TmdbHttpClient.Status.FOUND,data));
        assertEquals(TmdbHttpClient.Status.FOUND,tool.session(List.of(1L),new TurnBudget(new AiProperties())).getMetadata(1).status());reset(client);
        service=new CatalogCoverageService(source,sources,tool);
    }
    @Test void boundedActualCatalogMappingAndCacheReportDistinguishesMissingInvalidAndUnknown(){
        var report=service.inspect(0,4);assertEquals(4,report.inspected());assertTrue(report.hasMore());assertEquals(4,report.nextAfterId());
        assertEquals(3,report.catalogFields().get(OVERVIEW).get(MISSING));assertEquals(1,report.catalogFields().get(OVERVIEW).get(PARTIAL));
        assertEquals(1,report.catalogFields().get(MOVIE_RUNTIME).get(INVALID));assertEquals(1,report.catalogFields().get(MOVIE_RUNTIME).get(MISSING));
        assertEquals(1,report.catalogFields().get(MOVIE_RUNTIME).get(NOT_APPLICABLE));assertEquals(1,report.catalogFields().get(MOVIE_RUNTIME).get(UNKNOWN));
        assertEquals(3,report.catalogFields().get(CAST).get(NOT_STORED));assertEquals(1,report.cacheFields().get(CAST).get(AVAILABLE));
        assertEquals(1,report.cacheFields().get(DIRECTORS).get(MISSING));assertEquals(3,report.cacheFields().get(DIRECTORS).get(UNKNOWN));
        assertEquals(2,report.mappings().get(TmdbSourceRepository.MappingState.FOUND));assertEquals(1,report.mappings().get(TmdbSourceRepository.MappingState.AMBIGUOUS));
        assertEquals(1,report.mappings().get(TmdbSourceRepository.MappingState.INVALID));assertEquals(1,report.caches().get(TmdbCatalogTool.CacheState.FRESH));
        assertEquals(1,report.caches().get(TmdbCatalogTool.CacheState.MISS));assertEquals(2,report.caches().get(TmdbCatalogTool.CacheState.NOT_CHECKED));
        assertEquals(1,report.priorities().stream().filter(p->p.field()==MOVIE_RUNTIME).findFirst().orElseThrow().freshCacheAvailable());
        assertEquals("UNKNOWN_NO_SOURCE_TIMESTAMP",report.catalogFreshness());assertNotNull(report.cacheWindow().oldestCollectedAt());
        verifyNoInteractions(client);assertEquals(0,jdbc.queryForObject("SELECT runtime_minutes FROM contents WHERE id=1",Integer.class));
        assertEquals(5,jdbc.queryForObject("SELECT COUNT(*) FROM contents",Integer.class));assertEquals(5,jdbc.queryForObject("SELECT COUNT(*) FROM catalog_import_sources",Integer.class));
    }
    @Test void keysetPagesHaveExplicitDenominatorsAndZeroRowsNeverClaimCatalogCompleteness(){
        long cursor=0;int total=0;
        for(int i=0;i<5;i++){var report=service.inspect(cursor,1);assertEquals(1,report.inspected());total+=report.inspected();
            for(var counts:report.catalogFields().values())assertEquals(1,counts.values().stream().mapToLong(Long::longValue).sum());
            if(report.hasMore()){assertTrue(report.nextAfterId()>cursor);cursor=report.nextAfterId();}else assertNull(report.nextAfterId());}
        assertEquals(5,total);var empty=service.inspect(Long.MAX_VALUE,100);assertEquals(0,empty.inspected());assertFalse(empty.hasMore());assertTrue(empty.priorities().isEmpty());
        verifyNoInteractions(client);
    }
    @Test void importerUtcCollectionTimesAreReusedWithoutClaimingPerFieldFreshness(){
        jdbc.execute("ALTER TABLE catalog_import_sources ADD fetched_at TIMESTAMP");
        jdbc.update("UPDATE catalog_import_sources SET fetched_at='2026-10-01 12:00:00' WHERE content_id=1");
        jdbc.update("UPDATE catalog_import_sources SET fetched_at='2026-11-01 12:00:00' WHERE content_id=2");
        var report=service.inspect(0,4);assertEquals(2,report.importWindow().known());assertEquals(2,report.importWindow().unknown());
        assertEquals(Instant.parse("2026-10-01T12:00:00Z"),report.importWindow().oldestImportedAt());assertEquals(Instant.parse("2026-11-01T12:00:00Z"),report.importWindow().newestImportedAt());
        assertEquals("UNKNOWN_NO_SOURCE_TIMESTAMP",report.catalogFreshness());verifyNoInteractions(client);
    }
    @Test void missingOptionalMappingTableIsUnavailableRatherThanUnmappedOrFresh(){
        jdbc.execute("DROP TABLE catalog_import_sources");var report=service.inspect(0,4);
        assertEquals(4,report.mappings().get(TmdbSourceRepository.MappingState.UNAVAILABLE));assertEquals(0,report.mappings().get(TmdbSourceRepository.MappingState.NO_MAPPING));
        assertEquals(4,report.cacheFields().get(OVERVIEW).get(UNKNOWN));verifyNoInteractions(client);
    }
    @Test void remappedOrChangedCatalogIdentityCannotExposeCachedSupplement(){
        jdbc.update("UPDATE contents SET title='교체 제목' WHERE id=1");var report=service.inspect(0,1);
        assertEquals(1,report.caches().get(TmdbCatalogTool.CacheState.IDENTITY_UNVERIFIED));assertEquals(1,report.cacheFields().get(OVERVIEW).get(UNKNOWN));
        assertEquals(0,report.priorities().stream().filter(p->p.field()==OVERVIEW).findFirst().orElseThrow().freshCacheAvailable());verifyNoInteractions(client);
    }
    @Test void expiredCacheStaysExpiredAcrossInspectionsAndIsNeverCountedAsSupplement(){
        clock.set(Duration.ofSeconds(1).toNanos());
        for(int i=0;i<2;i++){var report=service.inspect(0,1);assertEquals(1,report.caches().get(TmdbCatalogTool.CacheState.EXPIRED));assertEquals(1,report.cacheFields().get(CAST).get(UNKNOWN));assertNull(report.cacheWindow().oldestCollectedAt());}
        verifyNoInteractions(client);
    }
    @Test void aggregatesContainNoTitlesPlotsPeopleNamesCredentialsOrRawMappings(){
        String encoded=tools.jackson.databind.json.JsonMapper.builder().build().writeValueAsString(service.inspect(0,4));
        for(String secret:List.of("PRIVATE_TITLE_MARKER","PRIVATE_PLOT_MARKER","PRIVATE_ACTOR_MARKER","synthetic-tmdb-test-token","tmdbId","metadata","rows"))assertFalse(encoded.contains(secret),secret);
        verifyNoInteractions(client);
    }
    @Test void invalidRequestBoundsAreRejectedBeforeQueriesOrProviderWork(){
        for(int limit:new int[]{-1,0,101,Integer.MAX_VALUE})assertThrows(org.springframework.web.server.ResponseStatusException.class,()->service.inspect(0,limit));
        assertThrows(org.springframework.web.server.ResponseStatusException.class,()->service.inspect(-1,1));verifyNoInteractions(client);
    }
}
