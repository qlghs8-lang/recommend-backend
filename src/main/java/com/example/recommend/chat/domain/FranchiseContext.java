package com.example.recommend.chat.domain;

import com.example.recommend.chat.service.ChatException;
import com.example.recommend.chat.tmdb.TmdbMetadata;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Stream;
import tools.jackson.databind.json.JsonMapper;

/** Owner-scoped collection choices or a snapshot of the displayed movies. Only works has numbered slots. */
public record FranchiseContext(List<Choice> choices, List<ExternalWorkReference> works,
                               List<ExternalWorkReference> upcoming) {
    public static final int MAX_WORKS = 12;
    public static final int MAX_COLLECTION_PARTS = 100;
    public static final int MAX_CHOICES = 5;
    private static final int MAX_LENGTH = 60000;
    private static final JsonMapper JSON = JsonMapper.builder().build();
    public static final Comparator<ExternalWorkReference> RELEASE_ORDER =
            Comparator.comparing(ExternalWorkReference::releaseDate).thenComparingLong(ExternalWorkReference::tmdbId);

    public record Choice(int id, String name) {
        public Choice {
            if (id < 1 || name == null || name.isBlank() || name.length() > 200
                    || name.matches("(?s).*[\\p{Cc}\\p{Cf}<>\\[\\]{}\\\\].*")
                    || name.matches("(?is).*(?:https?://|www\\.).*"))
                throw ChatException.invalidResponse();
        }
        public String sourceUrl() { return "https://www.themoviedb.org/collection/" + id; }
    }

    public FranchiseContext(List<Choice> choices, List<ExternalWorkReference> works) {
        this(choices, works, List.of());
    }

    public FranchiseContext {
        choices = List.copyOf(choices);
        works = List.copyOf(works);
        upcoming = upcoming == null ? List.of() : List.copyOf(upcoming);
        var movies = Stream.concat(works.stream(), upcoming.stream()).toList();
        if (choices.isEmpty() == movies.isEmpty() || choices.size() > MAX_CHOICES || choices.size() == 1
                || choices.stream().map(Choice::id).distinct().count() != choices.size()
                || works.size() > MAX_WORKS || movies.size() > MAX_COLLECTION_PARTS
                || movies.stream().anyMatch(work -> work.media() != TmdbMetadata.Media.MOVIE)
                || movies.stream().map(ExternalWorkReference::tmdbId).distinct().count() != movies.size()
                || !movies.equals(movies.stream().sorted(RELEASE_ORDER).toList())
                || !works.isEmpty() && !upcoming.isEmpty()
                    && !works.get(works.size() - 1).releaseDate().isBefore(upcoming.get(0).releaseDate()))
            throw ChatException.invalidResponse();
    }

    public static String encode(FranchiseContext context) {
        if (context == null) return null;
        String json = JSON.writeValueAsString(new Stored(1, context));
        if (json.length() > MAX_LENGTH) throw ChatException.invalidResponse();
        return json;
    }

    public static FranchiseContext decode(String json) {
        if (json == null) return null;
        if (json.length() > MAX_LENGTH) throw ChatException.invalidResponse();
        try {
            var stored = JSON.readValue(json, Stored.class);
            if (stored.version() != 1 || stored.context() == null) throw ChatException.invalidResponse();
            return stored.context();
        } catch (RuntimeException invalid) { throw ChatException.invalidResponse(); }
    }

    private record Stored(int version, FranchiseContext context) { }
}
