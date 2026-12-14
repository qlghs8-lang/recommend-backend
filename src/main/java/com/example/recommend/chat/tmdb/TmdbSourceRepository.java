package com.example.recommend.chat.tmdb;

import org.springframework.jdbc.core.JdbcTemplate;
import javax.sql.DataSource;
import java.time.LocalDate;
import java.util.*;

/** Reuse importer-owned mapping; never create a table, guess an external ID, or write catalog data. */
public class TmdbSourceRepository {
    private final JdbcTemplate jdbc;
    private final JdbcTemplate inspectionJdbc;
    public record Mapping(long contentId, TmdbMetadata.Media media, long tmdbId, String title, LocalDate releaseDate) { }

    public TmdbSourceRepository(DataSource source) {
        jdbc = new JdbcTemplate(source); jdbc.setQueryTimeout(2); jdbc.setMaxRows(2);
        inspectionJdbc=new JdbcTemplate(source);inspectionJdbc.setQueryTimeout(2);inspectionJdbc.setMaxRows(100);
    }

    public Optional<Mapping> find(long contentId) {
        var rows = jdbc.query("""
                SELECT c.id, c.type, s.tmdb_id, c.title, c.release_date
                FROM catalog_import_sources s JOIN contents c ON c.id=s.content_id AND c.type=s.media_type
                WHERE c.id=? AND s.media_type IN ('MOVIE','TV') AND s.tmdb_id>0 AND s.tmdb_id<=2147483647
                """, (rs, index) -> new Mapping(rs.getLong("id"), TmdbMetadata.Media.valueOf(rs.getString("type")),
                rs.getLong("tmdb_id"), rs.getString("title"), rs.getDate("release_date") == null
                        ? null : rs.getDate("release_date").toLocalDate()), contentId);
        return rows.size() == 1 && rows.get(0).title() != null && !rows.get(0).title().isBlank()
                ? Optional.of(rows.get(0)) : Optional.empty();
    }
    public Optional<Mapping> findExternal(TmdbMetadata.Media media,long tmdbId){
        if(media==null||tmdbId<1||tmdbId>Integer.MAX_VALUE)return Optional.empty();
        var rows=jdbc.query("""
                SELECT c.id, c.type, s.tmdb_id, c.title, c.release_date
                FROM catalog_import_sources s JOIN contents c ON c.id=s.content_id AND c.type=s.media_type
                WHERE s.media_type=? AND s.tmdb_id=?
                """,(rs,index)->new Mapping(rs.getLong("id"),TmdbMetadata.Media.valueOf(rs.getString("type")),rs.getLong("tmdb_id"),
                        rs.getString("title"),rs.getDate("release_date")==null?null:rs.getDate("release_date").toLocalDate()),media.name(),tmdbId);
        return rows.size()==1?Optional.of(rows.get(0)):Optional.empty();
    }
    public enum MappingState { FOUND, NO_MAPPING, AMBIGUOUS, INVALID, UNAVAILABLE }
    public record MappingInspection(MappingState state,Mapping mapping,java.time.Instant importedAt){}
    /** Bounded public IDs from a catalog page. Aggregate first so duplicate rows cannot hide another ID. */
    public Map<Long,MappingInspection> inspectMappings(Collection<Long> contentIds){
        if(contentIds==null||contentIds.size()>100||contentIds.stream().anyMatch(id->id==null||id<1)
                ||new HashSet<>(contentIds).size()!=contentIds.size())throw new IllegalArgumentException("Invalid coverage scope");
        var result=new LinkedHashMap<Long,MappingInspection>();contentIds.forEach(id->result.put(id,new MappingInspection(MappingState.NO_MAPPING,null,null)));
        if(contentIds.isEmpty())return Map.of();
        try{
            try{readInspection(contentIds,result,true);}
            catch(org.springframework.jdbc.BadSqlGrammarException e){
                if(e.getSQLException()==null||!"42S22".equals(e.getSQLException().getSQLState()))throw e;
                readInspection(contentIds,result,false); // Older optional schema: timestamp is unknown, not absent mapping.
            }
        }catch(org.springframework.dao.DataAccessException e){result.replaceAll((id,entry)->new MappingInspection(MappingState.UNAVAILABLE,null,null));}
        return Collections.unmodifiableMap(result);
    }
    private void readInspection(Collection<Long> contentIds,Map<Long,MappingInspection> result,boolean includeTimestamp){
        String parameters=String.join(",",Collections.nCopies(contentIds.size(),"?"));
        String timestamp=includeTimestamp?"MIN(s.fetched_at)":"NULL";
        inspectionJdbc.query("""
                    SELECT s.content_id,COUNT(*) AS mapping_count,MIN(s.media_type) AS source_type,MIN(s.tmdb_id) AS tmdb_id,
                           MIN(c.type) AS catalog_type,MIN(c.title) AS title,MIN(c.release_date) AS release_date, %s AS imported_at
                    FROM catalog_import_sources s LEFT JOIN contents c ON c.id=s.content_id
                    WHERE s.content_id IN (
                    """.formatted(timestamp)+parameters+") GROUP BY s.content_id",rs->{
                long id=rs.getLong("content_id");MappingInspection entry;
                if(rs.getLong("mapping_count")!=1)entry=new MappingInspection(MappingState.AMBIGUOUS,null,null);
                else{
                    String sourceType=rs.getString("source_type"),type=rs.getString("catalog_type");long external=rs.getLong("tmdb_id");
                    boolean invalid=rs.wasNull()||external<1||external>Integer.MAX_VALUE||!Set.of("MOVIE","TV").contains(sourceType==null?"":sourceType)||!Objects.equals(type,sourceType);
                    var date=rs.getDate("release_date");var fetched=rs.getObject("imported_at",java.time.LocalDateTime.class);
                    entry=invalid?new MappingInspection(MappingState.INVALID,null,null):new MappingInspection(MappingState.FOUND,new Mapping(id,TmdbMetadata.Media.valueOf(type),external,rs.getString("title"),date==null?null:date.toLocalDate()),fetched==null?null:fetched.toInstant(java.time.ZoneOffset.UTC));
                }
                if(result.containsKey(id))result.put(id,entry);
            },contentIds.toArray());
    }
}
