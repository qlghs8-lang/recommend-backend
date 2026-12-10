package com.example.recommend.chat.service;

import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.repository.CatalogSnapshotRepository;
import com.example.recommend.chat.tmdb.*;
import com.example.recommend.domain.Content;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import java.text.Normalizer;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;

/** Deterministic external supplement after catalog resolution; never sends metadata for LLM generation. */
@Service
@RequiredArgsConstructor
public class CatalogDetailEnrichment {
    private static final Duration COMPLETION_RESERVE = Duration.ofSeconds(5);
    private static final DateTimeFormatter COLLECTED = DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm:ss 'KST'")
            .withZone(ZoneId.of("Asia/Seoul"));
    private final TmdbProperties properties;
    private final TmdbCatalogTool tool;
    private final CatalogSnapshotRepository contents;

    /** Per-turn proof only; persisted/public response remains the existing ChatResponse contract. */
    public record Supplement(ChatResponse answer, boolean requiresRecheck, TmdbMetadata metadata) { }
    public boolean enabled() { return properties.isEnabled(); }

    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public Supplement supplement(ChatResponse base, String question, TurnBudget budget) {
        if (!enabled() || !base.catalogGrounded() || base.contentIds().size() != 1) return new Supplement(base, false, null);
        long id = base.contentIds().get(0);
        var rows = contents.findByIdIn(List.of(id)); budget.remainingTime();
        if (rows.size() != 1 || rows.get(0).getId() != id) throw ChatException.invalidResponse();
        var work = rows.get(0);
        if (!needsMetadata(question, work)) return new Supplement(base, true, null);
        // Conservative identity gate: missing dates do not establish which remake/release this is.
        if (work.getReleaseDate() == null) return fallback(base, "TMDB 작품 식별에 필요한 공개일 정보가 부족해 카탈로그 정보만 안내해요.");
        var fetched = tool.session(List.of(id), budget).getMetadata(id, COMPLETION_RESERVE);
        if (fetched.status() == TmdbHttpClient.Status.CHANGED) throw ChatException.invalidResponse();
        if (fetched.status() != TmdbHttpClient.Status.FOUND)
            return fallback(base, "TMDB 보강 정보를 현재 확인하지 못해 카탈로그 정보만 안내해요.");
        var data = fetched.metadata();
        if (fetched.contentId() != id || !sameWork(work, data))
            return fallback(base, "카탈로그와 TMDB의 작품 식별 정보가 일치하지 않아 TMDB 보강 정보는 표시하지 않았어요.");
        String text = base.message();
        if (text.endsWith(CatalogDetails.CATALOG_LIMITS)) text = text.substring(0, text.length() - CatalogDetails.CATALOG_LIMITS.length()).stripTrailing();
        text += render(work, data);
        // IDs still reference the real catalog work, but the whole answer is no longer DB-only.
        return new Supplement(new ChatResponse(text, base.usage(), false, base.contentIds(), base.provenance()), true, data);
    }

    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public void verify(Supplement supplement, TurnBudget budget) {
        if (supplement.metadata() == null) return;
        long id = supplement.answer().contentIds().get(0);
        if (!tool.session(List.of(id), budget).isCurrent(id, supplement.metadata())) throw ChatException.invalidResponse();
    }

    private static Supplement fallback(ChatResponse base, String notice) {
        return new Supplement(new ChatResponse(base.message() + "\n\n" + notice, base.usage(), base.catalogGrounded(),
                base.contentIds(), base.provenance()), true, null);
    }

    private static boolean sameWork(Content work, TmdbMetadata data) {
        return data != null && data.media() != null && data.tmdbId() > 0 && data.tmdbId() <= Integer.MAX_VALUE
                && data.fetchedAt() != null && work.getType() != null && data.media().name().equalsIgnoreCase(work.getType())
                && work.getReleaseDate() != null && work.getReleaseDate().equals(data.releaseDate())
                && !normalized(work.getTitle()).isBlank()
                && (normalized(work.getTitle()).equals(normalized(data.title()))
                    || normalized(work.getTitle()).equals(normalized(data.originalTitle())));
    }
    private static String normalized(String value) {
        return value == null ? "" : Normalizer.normalize(value, Normalizer.Form.NFKC).toLowerCase(Locale.ROOT)
                .replaceAll("[\\s\\p{Z}]+", "");
    }
    private static boolean needsMetadata(String question, Content work) {
        String q = question == null ? "" : question.toLowerCase(Locale.ROOT);
        if (!blank(work.getTitle())) q = q.replace(work.getTitle().toLowerCase(Locale.ROOT), " ");
        if (q.matches("(?s).*(감독|출연|배우|캐스팅|제작|창작자|연출|director|cast|creator|상세|정보|소개|어떤|비교).*") || q.isBlank()) return true;
        boolean specific = false, missing = false;
        if (q.matches("(?s).*(줄거리|시놉시스|plot|overview).*")) { specific = true; missing |= blank(work.getOverview()); }
        if (q.matches("(?s).*(장르|genre).*")) { specific = true; missing |= blank(work.getGenres()); }
        if (q.matches("(?s).*(러닝타임|상영시간|회당|길이|runtime).*")) {
            specific = true; missing |= "MOVIE".equalsIgnoreCase(work.getType()) ? !validDuration(work.getRuntimeMinutes())
                    : !validDuration(work.getEpisodeRuntimeMinutes());
        }
        if (q.matches("(?s).*(공개일|개봉|방영|release).*")) { specific = true; missing |= work.getReleaseDate() == null; }
        if (q.matches("(?s).*(결말|스포일러|ending|spoiler).*")) specific = true;
        if (OttDetailEnrichment.isAvailabilityQuestion(q)) specific = true;
        if (WebResearchDetailEnrichment.purpose(q)!=null) specific=true;
        return missing || !specific;
    }
    private static boolean blank(String value) { return value == null || value.isBlank(); }
    private static boolean validDuration(Integer value) { return value != null && value > 0 && value <= 1440; }

    private static String render(Content work, TmdbMetadata data) {
        var text = new StringBuilder("\n\nTMDB 보강 정보 · 카탈로그와 별도인 외부 자료예요.");
        if (data.creditsAvailable()) {
            text.append("\nTMDB 출연진(일부): ").append(people(data.cast(), 5));
            text.append(data.media() == TmdbMetadata.Media.MOVIE ? "\nTMDB 감독: " : "\nTMDB 회차 참여 감독(일부, 대표 감독과 다를 수 있음): ")
                    .append(people(data.directors(), 3));
        } else text.append("\nTMDB 출연진·감독: 확인 가능한 정보가 없어요.");
        if (data.media() == TmdbMetadata.Media.TV) text.append("\nTMDB 기획·창작자(created_by, 일부): ").append(people(data.creators(), 3));
        if (blank(work.getOverview()) && !blank(data.overview())) text.append("\nTMDB 줄거리(앞부분): ").append(safe(data.overview(), 800));
        if (blank(work.getGenres()) && !data.genres().isEmpty()) text.append("\nTMDB 장르: ")
                .append(String.join(", ", data.genres().stream().limit(10).map(s -> safe(s, 60)).toList()));
        if (data.media() == TmdbMetadata.Media.MOVIE && !validDuration(work.getRuntimeMinutes()) && data.runtimeMinutes() != null)
            text.append("\nTMDB 러닝타임: ").append(data.runtimeMinutes()).append("분");
        if (data.media() == TmdbMetadata.Media.TV && !validDuration(work.getEpisodeRuntimeMinutes()) && !data.episodeRuntimeMinutes().isEmpty())
            text.append("\nTMDB에 제공된 회당 시간(전체 시청 시간 아님): ").append(data.episodeRuntimeMinutes()).append("분");
        text.append("\nTMDB 출처: https://www.themoviedb.org/").append(data.media() == TmdbMetadata.Media.MOVIE ? "movie/" : "tv/").append(data.tmdbId());
        text.append("\n자료 수집: ").append(COLLECTED.format(data.fetchedAt())).append(" · 캐시 자료일 수 있어요.");
        text.append("\n결말 해설·현재 시청 가능 서비스는 이번 자료로 확인하지 않았어요.");
        if (text.length() > 4000) throw ChatException.invalidResponse();
        return text.toString();
    }
    private static String people(List<TmdbMetadata.Person> values, int max) {
        return values.isEmpty() ? "정보 없음" : String.join(", ", values.stream().limit(max).map(p -> safe(p.name(), 80)).toList());
    }
    private static String safe(String value, int max) {
        String clean = value.replaceAll("[\\p{Cc}\\p{Cf}]", " ").replaceAll("[\\s\\p{Z}]+", " ").strip();
        int end = Math.min(clean.length(), max);
        if (end > 0 && end < clean.length() && Character.isHighSurrogate(clean.charAt(end - 1))) end--;
        return clean.substring(0, end);
    }
}
