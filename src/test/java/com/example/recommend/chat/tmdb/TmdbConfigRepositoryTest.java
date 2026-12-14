package com.example.recommend.chat.tmdb;

import org.h2.jdbcx.JdbcDataSource;
import org.junit.jupiter.api.Test;
import org.springframework.context.annotation.AnnotationConfigApplicationContext;
import org.springframework.core.env.MapPropertySource;
import org.springframework.jdbc.core.JdbcTemplate;
import javax.sql.DataSource;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class TmdbConfigRepositoryTest {
    @Test void boundedGroupedInspectionKeepsDuplicatesFromHidingOtherIdsAndPreservesNormalLookupLimit(){
        var source=new JdbcDataSource();source.setURL("jdbc:h2:mem:coverage-mapping-"+UUID.randomUUID()+";DB_CLOSE_DELAY=-1");var jdbc=new JdbcTemplate(source);
        jdbc.execute("CREATE TABLE contents(id BIGINT PRIMARY KEY,type VARCHAR(10),title VARCHAR(200),release_date DATE)");
        jdbc.execute("CREATE TABLE catalog_import_sources(content_id BIGINT,media_type VARCHAR(10),tmdb_id BIGINT)");
        jdbc.update("INSERT INTO contents VALUES(1,'MOVIE','작품1','2020-01-01'),(100,'TV','작품100','2020-01-01')");
        for(int i=0;i<150;i++)jdbc.update("INSERT INTO catalog_import_sources VALUES(1,'MOVIE',101)");jdbc.update("INSERT INTO catalog_import_sources VALUES(100,'TV',200)");
        var repo=new TmdbSourceRepository(source);var ids=java.util.stream.LongStream.rangeClosed(1,100).boxed().toList();var result=repo.inspectMappings(ids);
        assertEquals(100,result.size());assertEquals(TmdbSourceRepository.MappingState.AMBIGUOUS,result.get(1L).state());
        assertEquals(TmdbSourceRepository.MappingState.FOUND,result.get(100L).state());assertEquals(TmdbSourceRepository.MappingState.NO_MAPPING,result.get(50L).state());
        assertEquals(200,repo.find(100).orElseThrow().tmdbId());assertTrue(repo.find(1).isEmpty());
        assertThrows(IllegalArgumentException.class,()->repo.inspectMappings(java.util.Collections.nCopies(101,1L)));
    }
    @Test void optionalMappingInspectionFailureAndEmptyScopeNeverInventMappingCoverage(){
        var source=new JdbcDataSource();source.setURL("jdbc:h2:mem:coverage-unavailable-"+UUID.randomUUID());var repo=new TmdbSourceRepository(source);
        assertTrue(repo.inspectMappings(java.util.List.of()).isEmpty());
        assertEquals(TmdbSourceRepository.MappingState.UNAVAILABLE,repo.inspectMappings(java.util.List.of(1L)).get(1L).state());
        assertThrows(IllegalArgumentException.class,()->repo.inspectMappings(java.util.List.of(1L,1L)));
    }
    @Test void defaultDisabledContextRequiresNoTokenOrDatabaseQuery() {
        var source=mock(DataSource.class);
        try(var context=isolatedContext()) {
            context.registerBean(DataSource.class,()->source);context.register(TmdbConfig.class);context.refresh();
            assertFalse(context.getBean(TmdbProperties.class).isEnabled());assertNotNull(context.getBean(TmdbCatalogTool.class));
            verifyNoInteractions(source);
        }
    }
    @Test void invalidEnabledConfigurationFailsWithSanitizedError() {
        try(var context=isolatedContext()) {
            context.getEnvironment().getPropertySources().addFirst(new MapPropertySource("test",Map.of("app.tmdb.enabled","true","app.tmdb.read-access-token","private\r\nvalue")));
            context.registerBean(DataSource.class,()->mock(DataSource.class));context.register(TmdbConfig.class);
            var error=assertThrows(org.springframework.beans.BeansException.class,context::refresh);
            assertFalse(error.toString().contains("private"));
        }
    }
    private AnnotationConfigApplicationContext isolatedContext(){
        var context=new AnnotationConfigApplicationContext();
        context.getEnvironment().getPropertySources().remove("systemEnvironment");
        context.getEnvironment().getPropertySources().remove("systemProperties");
        return context;
    }
    @Test void limitsMustRemainWithinSupportedBounds() {
        var p=new TmdbProperties();p.validate();p.setTimeoutSeconds(0);assertThrows(IllegalArgumentException.class,p::validate);
        p.setTimeoutSeconds(4);p.setCacheMaxEntries(1025);assertThrows(IllegalArgumentException.class,p::validate);
        p.setCacheMaxEntries(256);p.setCacheTtlSeconds(0);assertThrows(IllegalArgumentException.class,p::validate);
    }
    @Test void mappingLookupUsesRealJoinAndRejectsMismatchedMediaDeletedAndDuplicateMappings() {
        var source=new JdbcDataSource();source.setURL("jdbc:h2:mem:tmdb-"+UUID.randomUUID()+";DB_CLOSE_DELAY=-1");
        var jdbc=new JdbcTemplate(source);
        jdbc.execute("CREATE TABLE contents(id BIGINT PRIMARY KEY,type VARCHAR(10),title VARCHAR(200),release_date DATE)");
        jdbc.execute("CREATE TABLE catalog_import_sources(content_id BIGINT,media_type VARCHAR(10),tmdb_id BIGINT)");
        jdbc.update("INSERT INTO contents VALUES(1,'MOVIE','영화','2020-01-01'),(2,'TV','시리즈','2020-02-01'),(3,'MOVIE','빈 매핑',NULL)");
        jdbc.update("INSERT INTO catalog_import_sources VALUES(1,'MOVIE',7),(2,'MOVIE',7),(3,'MOVIE',0),(99,'MOVIE',9)");
        var repo=new TmdbSourceRepository(source);
        assertEquals(7,repo.find(1).orElseThrow().tmdbId());assertTrue(repo.find(2).isEmpty());assertTrue(repo.find(3).isEmpty());assertTrue(repo.find(99).isEmpty());
        assertEquals(1,repo.findExternal(TmdbMetadata.Media.MOVIE,7).orElseThrow().contentId());
        assertTrue(repo.findExternal(TmdbMetadata.Media.TV,7).isEmpty());assertTrue(repo.findExternal(TmdbMetadata.Media.MOVIE,9).isEmpty());
        jdbc.update("UPDATE catalog_import_sources SET media_type='TV' WHERE content_id=2");
        assertEquals(TmdbMetadata.Media.TV,repo.find(2).orElseThrow().media());
        jdbc.update("INSERT INTO catalog_import_sources VALUES(1,'MOVIE',8)");assertTrue(repo.find(1).isEmpty());
        jdbc.update("INSERT INTO catalog_import_sources VALUES(3,'MOVIE',7)");assertTrue(repo.findExternal(TmdbMetadata.Media.MOVIE,7).isEmpty());
        assertEquals(5,jdbc.queryForObject("SELECT COUNT(*) FROM catalog_import_sources WHERE tmdb_id<>8",Integer.class));
    }
}
