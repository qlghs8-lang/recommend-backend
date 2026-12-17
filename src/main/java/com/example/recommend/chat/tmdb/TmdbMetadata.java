package com.example.recommend.chat.tmdb;

import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Set;

/** Bounded, untrusted provider facts. No internal Content ID, user data or credentials. */
public record TmdbMetadata(Media media, long tmdbId, String title, String originalTitle,
        String overview, boolean overviewTruncated, LocalDate releaseDate, List<String> genres,
        Integer runtimeMinutes, List<Integer> episodeRuntimeMinutes, String posterPath,
        List<Person> cast, List<Person> directors, List<Person> creators, boolean creditsAvailable,
        String directorScope, String sourceUrl, String requestedLanguage, Instant fetchedAt, Set<Integer> productionCompanyIds) {
    public enum Media { MOVIE, TV }
    public record Person(long id, String name) { }
    public TmdbMetadata(Media media, long tmdbId, String title, String originalTitle,
            String overview, boolean overviewTruncated, LocalDate releaseDate, List<String> genres,
            Integer runtimeMinutes, List<Integer> episodeRuntimeMinutes, String posterPath,
            List<Person> cast, List<Person> directors, List<Person> creators, boolean creditsAvailable,
            String directorScope, String sourceUrl, String requestedLanguage, Instant fetchedAt) {
        this(media, tmdbId, title, originalTitle, overview, overviewTruncated, releaseDate, genres, runtimeMinutes,
                episodeRuntimeMinutes, posterPath, cast, directors, creators, creditsAvailable, directorScope,
                sourceUrl, requestedLanguage, fetchedAt, Set.of());
    }
    public TmdbMetadata {
        genres = List.copyOf(genres); episodeRuntimeMinutes = List.copyOf(episodeRuntimeMinutes);
        cast = List.copyOf(cast); directors = List.copyOf(directors); creators = List.copyOf(creators);
        productionCompanyIds = Set.copyOf(productionCompanyIds);
    }
    /** Same conservative catalog identity gate for detail enrichment and cache-only diagnostics. */
    public boolean matchesCatalogIdentity(String type,String catalogTitle,LocalDate date){
        return media!=null&&tmdbId>0&&tmdbId<=Integer.MAX_VALUE&&fetchedAt!=null&&type!=null&&media.name().equalsIgnoreCase(type)
                &&date!=null&&date.equals(releaseDate)&&!normalized(catalogTitle).isBlank()
                &&(normalized(catalogTitle).equals(normalized(title))||normalized(catalogTitle).equals(normalized(originalTitle)));
    }
    private static String normalized(String value){
        return value==null?"":java.text.Normalizer.normalize(value,java.text.Normalizer.Form.NFKC).toLowerCase(java.util.Locale.ROOT).replaceAll("[\\s\\p{Z}]+","");
    }
}
