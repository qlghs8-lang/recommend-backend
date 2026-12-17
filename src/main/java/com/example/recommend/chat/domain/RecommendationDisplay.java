package com.example.recommend.chat.domain;

import com.fasterxml.jackson.annotation.JsonFormat;
import com.fasterxml.jackson.annotation.JsonInclude;
import java.time.LocalDate;
import java.util.List;
import java.util.Objects;
import java.util.stream.IntStream;
import tools.jackson.databind.json.JsonMapper;

/** Public, server-rendered presentation independent of model context and authorization. */
public record RecommendationDisplay(String summary, List<Work> works, String note, boolean releaseOrdered,
                                    @JsonInclude(JsonInclude.Include.NON_EMPTY) List<UpcomingWork> upcoming) {
    private static final int MAX_STORAGE_LENGTH = 84000;
    private static final JsonMapper JSON = JsonMapper.builder().build();

    public record Work(Long contentId, String title, Integer year, String reason, String overview,
                       String posterUrl, String sourceUrl) {
        public Work {
            if ((contentId == null) == (sourceUrl == null) || contentId != null && contentId <= 0
                    || sourceUrl != null && !sourceUrl.matches("https://www\\.themoviedb\\.org/(movie|tv)/[1-9][0-9]{0,9}"))
                throw new IllegalArgumentException("Invalid recommendation work identity");
            if (posterUrl != null && (contentId != null
                    || !posterUrl.matches("https://image\\.tmdb\\.org/t/p/w185/[A-Za-z0-9_-]{1,190}\\.(jpg|png|webp)")))
                posterUrl = null;
            title = compact(title, 200);
            if (title == null) throw new IllegalArgumentException("Recommendation work needs a title");
            if (year != null && (year < 1800 || year > 2200)) year = null;
            reason = compact(reason, 320);
            overview = compact(overview, 900);
        }
    }

    public record UpcomingWork(String title, @JsonFormat(shape = JsonFormat.Shape.STRING) LocalDate releaseDate,
                               String sourceUrl) {
        public UpcomingWork {
            title = compact(title, 200);
            if (title == null || releaseDate == null || sourceUrl == null
                    || !sourceUrl.matches("https://www\\.themoviedb\\.org/movie/[1-9][0-9]{0,9}"))
                throw new IllegalArgumentException("Invalid upcoming movie");
        }

        public static UpcomingWork from(ExternalWorkReference reference) {
            return new UpcomingWork(reference.title(), reference.releaseDate(), reference.sourceUrl());
        }
    }

    public RecommendationDisplay(String summary, List<Work> works, String note) {
        this(summary, works, note, false, List.of());
    }

    public RecommendationDisplay {
        summary = compact(summary, 160);
        note = compact(note, 900);
        works = List.copyOf(works);
        upcoming = upcoming == null ? List.of() : List.copyOf(upcoming);
        if (summary == null || works.isEmpty() && upcoming.isEmpty()
                || works.size() > (releaseOrdered ? FranchiseContext.MAX_WORKS : 3)
                || works.size() + upcoming.size() > FranchiseContext.MAX_COLLECTION_PARTS
                || !releaseOrdered && !upcoming.isEmpty()
                || releaseOrdered && works.stream().anyMatch(work -> work.contentId() != null))
            throw new IllegalArgumentException("Invalid recommendation display");
    }

    public boolean matches(List<Long> ids, List<ExternalWorkReference> external, FranchiseContext franchise) {
        if (releaseOrdered != (franchise != null)) return false;
        if (franchise == null) return matchesWorks(ids, external);
        return franchise.choices().isEmpty() && ids.isEmpty() && external.isEmpty()
                && matchesWorks(List.of(), franchise.works())
                && upcoming.equals(franchise.upcoming().stream().map(UpcomingWork::from).toList());
    }

    private boolean matchesWorks(List<Long> ids, List<ExternalWorkReference> external) {
        if (!ids.isEmpty() && external.isEmpty())
            return works.stream().map(Work::contentId).toList().equals(ids);
        return ids.isEmpty() && external.size() == works.size()
                && IntStream.range(0, works.size()).allMatch(index -> {
                    var reference = external.get(index);
                    var work = works.get(index);
                    return reference.sourceUrl().equals(work.sourceUrl())
                            && Objects.equals(compact(reference.title(), 200), work.title())
                            && Objects.equals(reference.releaseDate().getYear(), work.year());
                });
    }

    public static String encode(RecommendationDisplay display) {
        if (display == null) return null;
        String encoded = JSON.writeValueAsString(new Stored(1, display));
        if (encoded.length() > MAX_STORAGE_LENGTH) throw new IllegalArgumentException("Recommendation display too large");
        return encoded;
    }

    public static RecommendationDisplay decode(String stored) {
        if (stored == null || stored.length() > MAX_STORAGE_LENGTH) return null;
        try {
            var record = JSON.readValue(stored, Stored.class);
            return record.version() == 1 ? record.display() : null;
        } catch (RuntimeException malformed) {
            // A malformed display must not hide the saved plain-text answer.
            return null;
        }
    }

    private static String compact(String value, int max) {
        if (value == null) return null;
        var text = value.replaceAll("[\\p{Cc}\\p{Z}\\s]+", " ").strip();
        if (text.isEmpty()) return null;
        if (text.codePointCount(0, text.length()) <= max) return text;
        return text.substring(0, text.offsetByCodePoints(0, max - 1)) + "…";
    }

    private record Stored(int version, RecommendationDisplay display) { }
}
