package com.example.recommend.chat.tmdb;

import org.springframework.jdbc.core.JdbcTemplate;
import javax.sql.DataSource;
import java.time.LocalDate;
import java.util.Optional;

/** Reuse importer-owned mapping; never create a table, guess an external ID, or write catalog data. */
public class TmdbSourceRepository {
    private final JdbcTemplate jdbc;
    public record Mapping(long contentId, TmdbMetadata.Media media, long tmdbId, String title, LocalDate releaseDate) { }

    public TmdbSourceRepository(DataSource source) {
        jdbc = new JdbcTemplate(source); jdbc.setQueryTimeout(2); jdbc.setMaxRows(2);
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
}
