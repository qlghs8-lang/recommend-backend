package com.example.recommend.chat.service;

import com.example.recommend.chat.client.ResponsePresentation;
import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.domain.FranchiseContext;
import com.example.recommend.chat.domain.FranchiseContext.Choice;
import com.example.recommend.chat.domain.RecommendationDisplay;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.tmdb.TmdbCatalogTool;
import com.example.recommend.chat.tmdb.TmdbHttpClient;
import java.text.Normalizer;
import java.time.Duration;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.OptionalInt;
import java.util.regex.Pattern;

final class FranchiseDiscovery {
    private static final Duration RESERVE = Duration.ofSeconds(5);
    private static final List<Integer> SPIDER_MAN_ORDER = List.of(556, 125574, 531241, 573436);
    private static final Map<Integer, String> SPIDER_MAN_LABELS = Map.of(
            556, "스파이더맨 · 토비 맥과이어",
            125574, "어메이징 스파이더맨 · 앤드류 가필드",
            531241, "스파이더맨 · 톰 홀랜드",
            573436, "스파이더맨: 스파이더버스 · 애니메이션");
    private static final Map<String, String> SEARCH_NAMES = Map.of(
            "스파이더맨", "Spider-Man", "어메이징스파이더맨", "The Amazing Spider-Man",
            "해리포터", "Harry Potter", "반지의제왕", "The Lord of the Rings",
            "토이스토리", "Toy Story", "미션임파서블", "Mission: Impossible");
    private static final List<String> KOREAN_ORDINALS = List.of(
            "첫", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉", "열", "열한", "열두");
    private static final String ORDINAL = "([0-9]{1,2}|" + String.join("|", KOREAN_ORDINALS) + ")";
    private static final Pattern CHOICE = Pattern.compile("^" + ORDINAL
            + "\\s*(?:번|번째)?\\s*(?:시리즈)?\\s*(?:골라\\s*줘|보여\\s*줘|알려\\s*줘|으로|로|요)?[.!?]*$");
    private static final Pattern PLOT = Pattern.compile("^(?:(?:그\\s*중|위\\s*목록에서)\\s*)?" + ORDINAL
            + "\\s*(?:번|번째)\\s*(?:작품|영화)?\\s*(?:의\\s*)?줄거리(?:를)?"
            + "\\s*(?:알려\\s*줘|알려\\s*주세요|말해\\s*줘|보여\\s*줘)?[.!?]*$");
    private static final Pattern COLLECTION_REQUEST = Pattern.compile(
            "시리즈|프랜차이즈|컬렉션|전편|순서|(?:개봉|공개)\\s*순|부터|(?i:film series|franchise|collection|release order|in order|watch first)");
    private final TmdbCatalogTool tool;

    FranchiseDiscovery(TmdbCatalogTool tool) { this.tool = tool; }

    static boolean permitsRequest(String current, String title) {
        int start = current.indexOf(title);
        return start >= 0 && COLLECTION_REQUEST.matcher(
                current.substring(0, start) + " " + current.substring(start + title.length())).find();
    }

    ChatResponse search(String title, TurnBudget budget) {
        String searchName = SEARCH_NAMES.getOrDefault(key(title), title);
        String query = key(searchName);
        boolean spiderMan = query.equals("spiderman");
        var search = tool.searchCollections(searchName, budget, RESERVE);
        if (search.status() != TmdbHttpClient.Status.FOUND) return unavailable(search.status(), budget);
        var matched = search.entries().stream()
                .filter(choice -> spiderMan ? key(choice.name()).contains(query) : key(choice.name()).equals(query))
                .sorted(Comparator.<Choice>comparingInt(choice -> {
                    int order = SPIDER_MAN_ORDER.indexOf(choice.id());
                    return spiderMan && order >= 0 ? order : Integer.MAX_VALUE;
                }).thenComparing(Choice::name).thenComparingInt(Choice::id)).toList();
        if (matched.isEmpty()) return unavailable(TmdbHttpClient.Status.NOT_FOUND, budget);
        if (matched.size() > 1)
            return choices(matched.stream().limit(FranchiseContext.MAX_CHOICES).toList(), "", budget);
        if (spiderMan) return reply("스파이더맨은 영화 시리즈가 여러 갈래예요. 토비 맥과이어, 앤드류 가필드, 톰 홀랜드 또는 스파이더버스 중 원하는 버전을 알려 주세요.", budget);
        return list(matched.get(0), budget);
    }

    ChatResponse choose(FranchiseContext previous, String question, TurnBudget budget) {
        var offered = previous.choices();
        if (offered.isEmpty()) return null;
        var number = CHOICE.matcher(question.strip());
        if (number.matches()) {
            int position = ordinal(number.group(1));
            if (position < 1 || position > offered.size())
                return choices(offered, "앞 목록에 그 번호의 시리즈는 없어요. ", budget);
            return list(offered.get(position - 1), budget);
        }
        String query = key(question.replaceFirst("(?:시리즈|버전)?\\s*(?:으로|로)?\\s*(?:보여\\s*줘|알려\\s*줘|골라\\s*줘)?[.!?]*$", ""));
        if (query.length() < 3) return null;
        var matches = offered.stream().filter(choice -> key(label(choice)).contains(query)
                || key(choice.name()).equals(query)).toList();
        return matches.size() == 1 ? list(matches.get(0), budget) : null;
    }

    static OptionalInt plotPosition(String question) {
        var match = PLOT.matcher(question.strip());
        return match.matches() ? OptionalInt.of(ordinal(match.group(1))) : OptionalInt.empty();
    }

    private ChatResponse list(Choice choice, TurnBudget budget) {
        var result = tool.collectionParts(choice, budget, RESERVE);
        if (result.status() != TmdbHttpClient.Status.FOUND) return unavailable(result.status(), budget);
        var today = LocalDate.now(ZoneId.of("Asia/Seoul"));
        var ordered = result.entries().stream()
                .sorted(Comparator.comparing(TmdbHttpClient.CollectionPart::reference, FranchiseContext.RELEASE_ORDER))
                .toList();
        if (ordered.isEmpty()) return reply("이 시리즈에서 개봉일을 확인할 수 있는 작품을 찾지 못했어요.", budget);
        var released = ordered.stream().filter(part -> !part.reference().releaseDate().isAfter(today)).toList();
        var selected = released.stream().limit(FranchiseContext.MAX_WORKS).toList();
        var upcoming = ordered.stream().map(TmdbHttpClient.CollectionPart::reference)
                .filter(movie -> movie.releaseDate().isAfter(today)).toList();
        String name = label(choice);
        String summary = selected.isEmpty() ? name + "의 개봉 예정작을 확인했어요."
                : name + "의 개봉작 " + selected.size() + "편을 개봉순으로 정리했어요.";
        var presentation = budget.presentation();
        String note = "TMDB 컬렉션에 등록된 작품의 개봉일 기준이에요.";
        if (released.size() > selected.size()) note += " 확인한 " + released.size() + "편 중 앞 " + selected.size() + "편을 보여드려요.";
        if (presentation.spoilerFree()) note += " " + presentation.plot("");
        if (!upcoming.isEmpty()) note += " TMDB의 예정 날짜는 변경될 수 있어요. 한국 개봉일과 시청 가능 여부는 별도 확인이 필요해요.";
        var text = new StringBuilder(summary);
        var cards = new ArrayList<RecommendationDisplay.Work>();
        for (var part : selected) {
            var movie = part.reference();
            String poster = part.posterPath().isBlank() ? null : "https://image.tmdb.org/t/p/w185" + part.posterPath();
            String overview = presentation.spoilerFree() || presentation.focus() == ResponsePresentation.Focus.REASONS
                    || part.overview().isBlank() ? null : presentation.plot(part.overview());
            cards.add(new RecommendationDisplay.Work(null, movie.title(), movie.releaseDate().getYear(),
                    "TMDB 컬렉션 소속 확인 · 개봉일 " + movie.releaseDate(), overview, poster, movie.sourceUrl()));
            text.append("\n").append(cards.size()).append(". ").append(movie.title())
                    .append(" (").append(movie.releaseDate()).append(")");
        }
        if (!upcoming.isEmpty()) {
            text.append("\n\n개봉 예정");
            for (var movie : upcoming) {
                text.append("\n• ").append(movie.title()).append(" (").append(movie.releaseDate())
                        .append(") · TMDB ").append(movie.sourceUrl());
            }
        }
        text.append("\n\n").append(note).append("\nTMDB 출처: ").append(choice.sourceUrl());
        var display = new RecommendationDisplay(summary, cards, note, true,
                upcoming.stream().map(RecommendationDisplay.UpcomingWork::from).toList());
        var context = new FranchiseContext(List.of(),
                selected.stream().map(TmdbHttpClient.CollectionPart::reference).toList(), upcoming);
        return new ChatResponse(text.toString(), budget.usage(), false, List.of(), null, List.of(), display, context);
    }

    private static ChatResponse choices(List<Choice> offered, String prefix, TurnBudget budget) {
        var text = new StringBuilder(prefix).append("어느 시리즈를 찾으시나요? 번호나 시리즈 이름으로 골라 주세요.");
        int position = 0;
        for (var option : offered) {
            text.append("\n").append(++position).append(". ").append(label(option));
            if (offered.stream().filter(other -> label(other).equals(label(option))).count() > 1)
                text.append(" (TMDB 컬렉션 ").append(option.id()).append(")");
        }
        return new ChatResponse(text.toString(), budget.usage(), false, List.of(), null, List.of(), null,
                new FranchiseContext(offered, List.of()));
    }

    private static ChatResponse unavailable(TmdbHttpClient.Status status, TurnBudget budget) {
        return reply(status == TmdbHttpClient.Status.NOT_FOUND
                ? "TMDB에서 일치하는 영화 시리즈를 찾지 못했어요. 시리즈의 정확한 이름을 알려 주세요."
                : "지금은 TMDB에서 시리즈 소속 작품을 확인하기 어려워요. 잠시 후 다시 요청해 주세요.", budget);
    }

    private static ChatResponse reply(String text, TurnBudget budget) {
        return new ChatResponse(text, budget.usage(), false);
    }

    private static int ordinal(String word) {
        return word.matches("[0-9]+") ? Integer.parseInt(word) : KOREAN_ORDINALS.indexOf(word) + 1;
    }

    private static String label(Choice choice) { return SPIDER_MAN_LABELS.getOrDefault(choice.id(), choice.name()); }

    private static String key(String name) {
        return Normalizer.normalize(name, Normalizer.Form.NFKC).strip().toLowerCase(Locale.ROOT)
                .replaceFirst("^the\\s+", "").replaceAll("[^\\p{L}\\p{N}]", "")
                .replaceFirst("(?:filmseries|collection|프랜차이즈|컬렉션|시리즈)$", "");
    }
}
