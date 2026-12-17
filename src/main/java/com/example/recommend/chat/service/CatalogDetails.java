package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.client.ChatIntent.ReleaseOrder;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.domain.Content;
import jakarta.persistence.EntityManager;
import jakarta.persistence.criteria.Predicate;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.time.LocalDate;
import java.util.*;
import java.util.regex.Pattern;

/** Exact, bounded public lookup. Catalog text is rendered as data and never sent for generation. */
@Service
@RequiredArgsConstructor
public class CatalogDetails {
    private final EntityManager em;
    static final String CATALOG_LIMITS = "출연진·감독·결말 해설·시청 가능 서비스는 이 카탈로그 정보만으로 확인할 수 없어요.";

    private static Predicate mediaFilter(jakarta.persistence.criteria.CriteriaBuilder cb,
            jakarta.persistence.criteria.Root<Content> c, ChatIntent intent) {
        return cb.equal(cb.upper(c.get("type")), intent.media().name());
    }

    private static Predicate yearFilter(jakarta.persistence.criteria.CriteriaBuilder cb,
            jakarta.persistence.criteria.Root<Content> c, int year) {
        return cb.and(cb.greaterThanOrEqualTo(c.get("releaseDate"), LocalDate.of(year, 1, 1)),
                cb.lessThan(c.get("releaseDate"), LocalDate.of(year + 1, 1, 1)));
    }

    // Only a filtered title miss needs a second read. Return aggregate flags, never alternative works.
    private void diagnoseTitleMiss(ChatIntent intent, TurnBudget budget) {
        if (intent.media() == ChatIntent.Media.ANY && intent.releaseYear() == null) {
            ChatDiagnostics.reason(ChatDiagnostics.Reason.DETAIL_TITLE_MISSING);
            return;
        }
        var cb = em.getCriteriaBuilder();
        var query = cb.createTupleQuery();
        var c = query.from(Content.class);
        var media = intent.media() == ChatIntent.Media.ANY ? cb.conjunction() : mediaFilter(cb, c, intent);
        var year = intent.releaseYear() == null ? cb.conjunction() : yearFilter(cb, c, intent.releaseYear());
        query.select(cb.tuple(cb.count(c), cb.max(cb.<Integer>selectCase().when(media, 1).otherwise(0)),
                cb.max(cb.<Integer>selectCase().when(year, 1).otherwise(0))))
                .where(cb.equal(cb.lower(c.get("title")), intent.title().toLowerCase(Locale.ROOT)));
        var flags = em.createQuery(query).setHint("jakarta.persistence.query.timeout", 2000).getSingleResult();
        budget.remainingTime();
        if (flags.get(0, Long.class) == 0) {
            ChatDiagnostics.reason(ChatDiagnostics.Reason.DETAIL_TITLE_MISSING);
            return;
        }
        boolean mediaFound = flags.get(1, Integer.class) == 1;
        boolean yearFound = flags.get(2, Integer.class) == 1;
        if (!mediaFound) ChatDiagnostics.reason(ChatDiagnostics.Reason.DETAIL_MEDIA_MISMATCH);
        if (!yearFound) ChatDiagnostics.reason(ChatDiagnostics.Reason.DETAIL_YEAR_MISMATCH);
        if (mediaFound && yearFound) ChatDiagnostics.reason(ChatDiagnostics.Reason.DETAIL_FILTER_CONFLICT);
    }

    private static final Pattern ATTRIBUTE = Pattern.compile(
            "^\\s+(?:개봉|공개|방영|줄거리|감독|출연|러닝타임|결말|장르|평점)");

    // Resolve a possible possessive before applying filters. An existing full title always wins,
    // even if it fails the requested year or medium. Never send a guessed spelling to external tools.
    private ChatIntent resolvePossessive(ChatIntent intent, String question, TurnBudget budget) {
        String title = intent.title();
        if (title == null || title.length() < 2 || !title.endsWith("의")) return intent;
        int start = question.indexOf(title);
        if (start < 0 || start != question.lastIndexOf(title)
                || (start > 0 && !Character.isWhitespace(question.charAt(start - 1)))
                || !ATTRIBUTE.matcher(question.substring(start + title.length())).find()) return intent;
        String stem = title.substring(0, title.length() - 1);
        if (!stem.equals(stem.strip()) || !TitleBoundary.permits(question, stem)) return intent;
        var cb = em.getCriteriaBuilder();
        var query = cb.createQuery(String.class);
        var work = query.from(Content.class);
        var name = cb.lower(work.get("title"));
        var names = em.createQuery(query.select(name).distinct(true)
                .where(name.in(title.toLowerCase(Locale.ROOT), stem.toLowerCase(Locale.ROOT))))
                .setMaxResults(2).setHint("jakarta.persistence.query.timeout", 2000).getResultList();
        budget.remainingTime();
        if (names.size() != 1 || !stem.equalsIgnoreCase(names.get(0))) return intent;
        return new ChatIntent(intent.route(), intent.media(), stem, null, intent.releaseYear(), null, null, intent.question());
    }

    private static final String CHOICES = "같은 제목의 작품이 여러 개예요. 아래 1~";
    // Consume the whole utterance. Unknown qualifiers, titles and other goals belong to the classifier.
    private static final List<String> ORDINALS = List.of("첫", "두", "세", "네", "다섯");
    private static final String NUMBER = "(첫|두|세|네|다섯|여섯|일곱|여덟|아홉|열|[0-9]+)\\s*번(?:째)?";
    private static final Pattern POSITION = Pattern.compile(
            NUMBER + "\\s*(?:작품|거|것|걸)?\\s*(?:으로|로|을|를)?\\s*");
    private static final String COMPARED_WORK = NUMBER + "\\s*(?:작품|거|것)?";
    private static final String FIELD = "(?:장르|유형|공개일|개봉일|줄거리)";
    private static final String DIFFERENCE =
            "(?:에(?:서|는|서는)?|이|가|은|는)?\\s*(?:(?:구체적으로\\s*)?(?:어떤|무슨|어떠한)\\s*)?"
            + "차이점?(?:(?:이|가)?\\s*(?:있어|있나요|있는지\\s*알려\\s*(?:줘|주세요))"
            + "|(?:을|를)?\\s*(?:알려|설명해)\\s*(?:줘|주세요|줄래)?|(?:이|가|은|는)?\\s*(?:뭐야|뭔가|뭐예요|무엇인가))?"
            + "|(?:이|가|은|는)?\\s*(?:어떻게|뭐가|무엇이|어떤\\s*점(?:이|에서))\\s*(?:달라|다른가|다른지\\s*(?:(?:알려|설명해)\\s*(?:줘|주세요(?!요))|설명해\\s*줄래))";
    private static final String PAIR_PREFIX =
            "(?:그\\s*중(?:에서)?\\s*)?" + COMPARED_WORK + "\\s*(?:와|과|이?랑|하고|,)\\s*"
            + COMPARED_WORK;
    private static final Pattern MENU_PAIR = Pattern.compile(PAIR_PREFIX);
    private static final Pattern COMPARISON = Pattern.compile(
            PAIR_PREFIX + "\\s*(?:(?:의|은|는)?\\s*(?:두\\s*작품의\\s*)?" + FIELD + "(?:\\s*(?:측)?면에서(?:는)?)?\\s*)?"
            + "(?:(?:을|를)?\\s*비교(?:해\\s*(?:줘|주세요|줄래)?)?|" + DIFFERENCE + ")요?[.!?]*");

    record ChoicePair(int first, int second) {
        private ChatIntent reference(int index, String question) {
            return new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, null, null, null, 1, index + 1, question);
        }

        boolean matches(ChatPlan plan) {
            if (!plan.comparison()) return false;
            var left = plan.requests().get(0);
            var right = plan.requests().get(1);
            return left.equals(reference(first, left.question())) && right.equals(reference(second, right.question()));
        }

        ChatPlan plan(String question) {
            return new ChatPlan(List.of(reference(first, question), reference(second, question)), true);
        }
    }

    // Extract locators only. The classifier decides whether the operation is a comparison.
    static ChoicePair menuPair(String question) {
        if (question.length() > 160 || question.contains("추천")) return null;
        var text = question.strip();
        var match = MENU_PAIR.matcher(text);
        if (!match.lookingAt() || text.substring(match.end()).codePoints().noneMatch(Character::isLetter)
                || UNCERTAIN.matcher(text).find() || needsReleaseCheck(text)
                || POSITION.matcher(text).find(match.end())) return null;
        return new ChoicePair(positionIndex(match.group(1)), positionIndex(match.group(2)));
    }

    ChatResponse retryPosition(AiMessage menu) {
        ChatDiagnostics.phase(ChatDiagnostics.Stage.DETAIL);
        ChatDiagnostics.reason(ChatDiagnostics.Reason.AMBIGUOUS_WORK);
        return retryChoices(menu, POSITION_RETRY);
    }

    static ChoicePair comparison(String question) {
        if (question.length() > 160) return null;
        var match = COMPARISON.matcher(question.strip());
        return match.matches() ? new ChoicePair(positionIndex(match.group(1)), positionIndex(match.group(2))) : null;
    }

    ChatResponse comparisonRetry(AiMessage menu, ChoicePair pair) {
        int size = menu.contentIds().size();
        boolean outside = pair.first < 0 || pair.second < 0 || pair.first >= size || pair.second >= size;
        if (!outside && pair.first != pair.second) return null;
        ChatDiagnostics.phase(ChatDiagnostics.Stage.DETAIL);
        ChatDiagnostics.reason(ChatDiagnostics.Reason.AMBIGUOUS_WORK);
        return retryChoices(menu, outside ? rangeRetry(menu) : PAIR_RETRY);
    }
    private static final Pattern CHOICE_ATTRIBUTE = Pattern.compile(
            "(?iu)(?:(?<year>[12]\\d{3})\\s*년(?:도)?(?:작)?|(?<medium>영화|TV(?:\\s*시리즈)?|시리즈|드라마))"
            + "\\s*(?<exclude>말고|대신|제외하고)?");
    private static final Pattern CONTEXT = Pattern.compile(
            "(?:저는|나는|이번엔|이번에는|그|이|위|여기|거기|목록|후보|중에서|중에|중|에서|에|좀|제발"
            + "|(?:개봉|방영|공개|출시)(?:된|한|됐던)|나왔던|나온|작품|버전|쪽|거|것|걸|편"
            + "|으로|로|을|를|만|의|가|은|는|도|정보|상세|줄거리|장르|공개일|개봉일|[ ,])");
    private static final Pattern ENDING = Pattern.compile(
            "(?:(?:선택|할게|볼게|부탁|궁금|보고\\s*싶어|(?:보여|알려)\\s*(?:줘|주실래|줄래|주세요))"
            + "(?:해 주세요|해줘|해요|해|합니다)?)?요?[.!?]*");

    private static final Pattern RELATIVE = Pattern.compile(
            "(?:가장|제일)?\\s*(?:(?<early>(?:먼저|일찍)(?=\\s*(?:나온|나왔던|공개|개봉|방영|출시))"
            + "|이른|오래된|초기작)|최근에?|최신작?|(?:늦게|나중에?|마지막으로)(?=\\s*(?:나온|나왔던|공개|개봉|방영|출시)))");

    private record Selection(Integer year, ChatIntent.Media media, ReleaseOrder order) {
        static Selection parse(String text) {
            ReleaseOrder order = null;
            var relative = RELATIVE.matcher(text);
            Integer year = null;
            ChatIntent.Media media = ChatIntent.Media.ANY, excluded = null;
            var attribute = CHOICE_ATTRIBUTE.matcher(text);
            var context = CONTEXT.matcher(text);
            int offset = 0;
            while (offset < text.length()) {
                if (attribute.region(offset, text.length()).lookingAt()) {
                    boolean negative = attribute.group("exclude") != null;
                    if (attribute.group("year") != null) {
                        if (year != null || negative) return null;
                        year = Integer.valueOf(attribute.group("year"));
                    } else {
                        var type = attribute.group("medium").equals("영화") ? ChatIntent.Media.MOVIE : ChatIntent.Media.TV;
                        if (negative) {
                            if (excluded != null) return null;
                            excluded = type;
                        } else {
                            if (media != ChatIntent.Media.ANY) return null;
                            media = type;
                        }
                    }
                    offset = attribute.end();
                } else if (relative.region(offset, text.length()).lookingAt()) {
                    if (order != null) return null;
                    order = relative.group("early") == null ? ReleaseOrder.LATEST : ReleaseOrder.EARLIEST;
                    offset = relative.end();
                } else if (context.region(offset, text.length()).lookingAt()) {
                    offset = context.end();
                } else {
                    if (!ENDING.matcher(text.substring(offset)).matches()) return null;
                    break;
                }
            }
            if (excluded != null && (media == excluded || media == ChatIntent.Media.ANY)) return null;
            return year == null && media == ChatIntent.Media.ANY && order == null
                    ? null : new Selection(year, media, order);
        }
    }

    private static final Pattern TIME_CUE = Pattern.compile(
            "최신|최근|오래\\s*된|오래\\s*지난|가장\\s*늦|제일\\s*늦|이른|늦은|초기작|최초|최후|옛날|예전"
            + "|(?:제일|가장|맨)\\s*(?:먼저|나중|마지막|일찍|늦게|오래|앞선|가까운)"
            + "|(?:먼저|일찍|나중에?|마지막으로|늦게)\\s*(?:나온|나왔|공개|개봉|방영|선보|출시)");
    private static final Pattern UNCERTAIN = Pattern.compile(
            "말고|아니|아닌|아냐|아님|아닐|아닙|말구|제외|빼|대신|싫|않|안\\s*(?:돼|볼|보고|원)|정정|취소|말자|말아|말라는|말라|혹은|또는|거나");
    private static final Pattern CORRECTION = Pattern.compile("말고|대신|아니라|아니[, ]+|정정[,: ]*");

    // Inspect the entire utterance before a classifier can reduce it to one quote or ordinal.
    private static boolean needsReleaseCheck(String text) {
        var cues = TIME_CUE.matcher(text);
        return cues.find() && (cues.find() || UNCERTAIN.matcher(text).find() || POSITION.matcher(text).find());
    }

    private static final Pattern REJECTED_POSITION = Pattern.compile(
            "(?:그\\s*중(?:에서)?\\s*)?" + POSITION.pattern() + "(?:은|는|이|가)?[ ,]*");

    private static boolean needsPositionCheck(String text) {
        var positions = POSITION.matcher(text);
        return positions.find() && (positions.find() || UNCERTAIN.matcher(text).find());
    }

    private static String correctedPosition(String text) {
        var separator = CORRECTION.matcher(text);
        if (!separator.find()) return null;
        var rejected = REJECTED_POSITION.matcher(text.substring(0, separator.start()));
        if (!rejected.matches()) return null;
        var replacement = text.substring(separator.end()).replaceFirst("^[, :]+", "");
        var position = POSITION.matcher(replacement);
        if (!position.lookingAt() || !ENDING.matcher(replacement.substring(position.end())).matches())
            return null;
        if (positionIndex(rejected.group(1)) == positionIndex(position.group(1))) return null;
        return replacement;
    }

    private static int positionIndex(String number) {
        if (!Character.isDigit(number.charAt(0))) return ORDINALS.indexOf(number);
        return number.length() > 2 ? -1 : Integer.parseInt(number) - 1;
    }

    private static final Pattern SCOPE_END = Pattern.compile("중(?:에서|에)?|안에서|가운데(?:서)?");

    private static Selection correctedRelease(String text) {
        var separator = CORRECTION.matcher(text);
        if (!separator.find()) return null;
        String rejected = text.substring(0, separator.start());
        String replacement = text.substring(separator.end()).replaceFirst("^[, :]+", "");
        // Never silently drop a year, medium, or another correction from the first clause.
        var cues = TIME_CUE.matcher(rejected);
        if (!cues.find()) return null;
        int cueStart = cues.start();
        if (cues.find() || POSITION.matcher(rejected).find() || UNCERTAIN.matcher(rejected).find()
                || UNCERTAIN.matcher(replacement).find()) return null;
        var choice = Selection.parse(replacement);
        if (choice == null || choice.order() == null) return null;
        var attribute = CHOICE_ATTRIBUTE.matcher(rejected);
        if (!attribute.find()) return choice;

        // Only closed groups before the rejected time cue apply to both clauses.
        var boundary = SCOPE_END.matcher(rejected).region(0, cueStart);
        int start = 0;
        while (boundary.find()) {
            if (boundary.start() < attribute.end()) continue;
            var scope = Selection.parse(rejected.substring(start, boundary.start()));
            if (scope == null || scope.order() != null) return null;
            choice = intersectScope(choice, scope);
            if (choice == null) return null;
            start = boundary.end();
        }
        if (start == 0) return null;
        var discarded = Selection.parse(rejected.substring(start));
        if (discarded == null || discarded.order() == null || discarded.year() != null
                || discarded.media() != ChatIntent.Media.ANY) return null;
        return choice;
    }

    private static Selection intersectScope(Selection choice, Selection scope) {
        if (scope.year() != null && choice.year() != null && !scope.year().equals(choice.year())) return null;
        if (scope.media() != ChatIntent.Media.ANY && choice.media() != ChatIntent.Media.ANY
                && scope.media() != choice.media()) return null;
        return new Selection(scope.year() == null ? choice.year() : scope.year(),
                scope.media() == ChatIntent.Media.ANY ? choice.media() : scope.media(), choice.order());
    }

    private static final String PAIR_RETRY = "\n비교할 서로 다른 두 번호를 알려 주세요.";
    private static final String POSITION_RETRY = "\n어느 작품을 선택할까요? 위 목록에서 원하는 번호 하나를 다시 알려 주세요.";
    private static final String RELEASE_RETRY = "\n공개 순서를 다시 확인할게요. 가장 먼저 나온 작품, 최신작 또는 목록 번호 중 하나를 알려 주세요.";
    private static final String NO_MATCH_RETRY = "\n표시한 후보 중 조건에 맞는 작품이 없어요. 위 목록에서 번호를 고르거나 조건을 바꿔 주세요.";

    private static String rangeRetry(AiMessage menu) {
        return "\n목록에 없는 번호예요. 1~" + menu.contentIds().size() + "번째 중에서 골라 주세요.";
    }

    private ChatResponse retryChoices(AiMessage menu, String hint) {
        String text = menu.text();
        for (String suffix : List.of(PAIR_RETRY, POSITION_RETRY, RELEASE_RETRY, NO_MATCH_RETRY, rangeRetry(menu))) {
            if (text.endsWith(suffix)) text = text.substring(0, text.length() - suffix.length());
        }
        return answer(text + hint, true, menu.contentIds());
    }

    public static boolean offersChoices(AiMessage previous) {
        return previous.role() == AiMessage.Role.ASSISTANT && previous.contentIds().size() >= 2
                && previous.contentIds().size() <= 5 && previous.text().startsWith(CHOICES);
    }

    @Transactional(readOnly = true)
    public ChatResponse narrow(AiMessage previous, String question, TurnBudget budget) {
        if (!offersChoices(previous)) return null;
        var text = question.strip();
        if (text.contains("비교") || text.contains("추천") || text.contains("차이")) return null;
        if (needsReleaseCheck(text)) {
            ChatDiagnostics.phase(ChatDiagnostics.Stage.DETAIL);
            var corrected = text.length() <= 160 ? correctedRelease(text) : null;
            if (corrected != null)
                return lookup(null, previous.contentIds(), previous, corrected.media(), corrected.year(), corrected.order(), budget);
            ChatDiagnostics.reason(ChatDiagnostics.Reason.AMBIGUOUS_WORK);
            return retryChoices(previous, RELEASE_RETRY);
        }
        if (needsPositionCheck(text)) {
            var corrected = text.length() <= 160 ? correctedPosition(text) : null;
            if (corrected == null) {
                return retryPosition(previous);
            }
            text = corrected;
        } else if (question.length() > 160) return null;
        var position = POSITION.matcher(text);
        if (position.lookingAt() && ENDING.matcher(text.substring(position.end())).matches()) {
            ChatDiagnostics.phase(ChatDiagnostics.Stage.DETAIL);
            int index = positionIndex(position.group(1));
            if (index < 0 || index >= previous.contentIds().size()) {
                ChatDiagnostics.reason(ChatDiagnostics.Reason.AMBIGUOUS_WORK);
                return retryChoices(previous, rangeRetry(previous));
            }
            return lookup(null, List.of(previous.contentIds().get(index)), ChatIntent.Media.ANY, null, budget);
        }
        var selection = Selection.parse(text);
        if (selection == null) return null;
        ChatDiagnostics.phase(ChatDiagnostics.Stage.DETAIL);
        return lookup(null, previous.contentIds(), previous, selection.media(), selection.year(), selection.order(), budget);
    }

    @Transactional(readOnly = true)
    public ChatResponse selectRelease(AiMessage previous, ChatIntent intent, TurnBudget budget) {
        if (!offersChoices(previous) || intent.releaseOrder() == null) throw ChatException.invalidResponse();
        ChatDiagnostics.phase(ChatDiagnostics.Stage.DETAIL);
        return lookup(null, previous.contentIds(), previous, intent.media(), intent.releaseYear(), intent.releaseOrder(), budget);
    }

    @Transactional(readOnly = true)
    public ChatResponse reply(ChatIntent intent, String question, TurnBudget budget) {
        ChatDiagnostics.phase(ChatDiagnostics.Stage.DETAIL);
        if (intent.route() != ChatIntent.Route.DETAIL || intent.referenceTurn() != null) throw ChatException.invalidResponse();
        // A well-formed model locator still needs evidence in this turn, not model memory or hidden history.
        if (intent.title() != null && !question.toLowerCase(Locale.ROOT).contains(intent.title().toLowerCase(Locale.ROOT)))
            throw ChatException.invalidResponse();
        if (intent.contentId() != null && !Pattern.compile("(?iu)\\bID\\s*[:#]?\\s*" + intent.contentId() + "(?!\\d)")
                .matcher(question).find()) throw ChatException.invalidResponse();
        if (intent.releaseYear() != null && !Pattern.compile("(?<!\\d)" + intent.releaseYear() + "(?!\\d)")
                .matcher(question).find()) throw ChatException.invalidResponse();
        budget.remainingTime();
        if (intent.title() != null && !TitleBoundary.permits(question, intent.title())) return answer(TitleBoundary.QUESTION, false);
        intent = resolvePossessive(intent, question, budget);
        return lookup(intent, List.of(), intent.media(), intent.releaseYear(), budget);
    }

    private ChatResponse lookup(ChatIntent intent, List<Long> choices,
            ChatIntent.Media media, Integer year, TurnBudget budget) {
        return lookup(intent, choices, null, media, year, null, budget);
    }

    private ChatResponse lookup(ChatIntent intent, List<Long> choices,
            AiMessage menu, ChatIntent.Media media, Integer year, ReleaseOrder order, TurnBudget budget) {
        budget.remainingTime();
        var cb = em.getCriteriaBuilder();
        var query = cb.createQuery(Content.class);
        var c = query.from(Content.class);
        var filters = new ArrayList<Predicate>();
        if (!choices.isEmpty()) filters.add(c.get("id").in(choices));
        else if (intent.contentId() != null) filters.add(cb.equal(c.get("id"), intent.contentId()));
        else filters.add(cb.equal(cb.lower(c.get("title")), intent.title().toLowerCase(Locale.ROOT)));
        if (media != ChatIntent.Media.ANY) filters.add(cb.equal(cb.upper(c.get("type")), media.name()));
        if (year != null) filters.add(yearFilter(cb, c, year));
        // Preserve full detail fields while bypassing a managed copy from an earlier
        // branch of the same OSIV request (including a compound's final recheck).
        query.select(cb.construct(Content.class, c.get("id"), c.get("type"), c.get("title"), c.get("overview"),
                c.get("genres"), c.get("releaseDate"), c.get("runtimeMinutes"), c.get("episodeRuntimeMinutes"),
                c.get("posterUrl"), c.get("backdropUrl"), c.get("rating"), c.get("ratingCount"), c.get("viewCount")))
                .where(filters.toArray(Predicate[]::new)).orderBy(cb.asc(c.get("id")));
        var matches = em.createQuery(query).setMaxResults(6).setHint("jakarta.persistence.query.timeout", 2000)
                .setHint("org.hibernate.cacheable", false).getResultList();
        ChatDiagnostics.retrieval(0, 0, matches.size());
        budget.remainingTime();
        if (matches.isEmpty()) {
            ChatDiagnostics.reason(ChatDiagnostics.Reason.DETAIL_NOT_FOUND);
            if (menu != null) {
                return retryChoices(menu, NO_MATCH_RETRY);
            }
            if (!choices.isEmpty()) return answer("표시한 후보 중 조건에 맞는 작품이 없어요. 제목과 조건을 함께 알려 주세요.", false);
            if (intent.title() != null) diagnoseTitleMiss(intent, budget);
            return answer("지정한 제목 또는 ID와 조건에 일치하는 작품을 현재 카탈로그에서 찾지 못했어요. "
                + "정확한 등록 제목이나 카탈로그 ID를 알려 주세요. 카탈로그 밖의 줄거리나 상세 정보는 확인하지 않았어요.", false); }
        String clarification = "";
        if (order != null && matches.size() > 1) {
            // An unknown date could outrank every known date. Never break ties by ID.
            if (matches.stream().anyMatch(work -> work.getReleaseDate() == null)) {
                clarification = "공개일을 모르는 작품이 있어 공개 순서를 확정할 수 없어요.";
            } else {
                var dates = matches.stream().map(Content::getReleaseDate).toList();
                var extreme = order == ReleaseOrder.EARLIEST ? Collections.min(dates) : Collections.max(dates);
                matches = matches.stream().filter(work -> extreme.equals(work.getReleaseDate())).toList();
                clarification = "공개일이 " + extreme + "로 같은 작품들이에요.";
            }
        }
        if (matches.size() > 1) {
            ChatDiagnostics.reason(ChatDiagnostics.Reason.AMBIGUOUS_WORK);
            var shown = matches.stream().limit(5).toList();
            var text = new StringBuilder(CHOICES + shown.size()
                    + "번째 중 하나를 골라 주세요. 공개 연도나 영화·시리즈 유형, 카탈로그 ID로 좁혀도 좋아요.");
            if (!clarification.isEmpty()) text.append("\n").append(clarification);
            for (int i = 0; i < shown.size(); i++) text.append("\n[").append(i + 1).append("] ").append(label(shown.get(i)));
            if (matches.size() > 5) text.append("\n후보가 더 있어요. 영화/시리즈 또는 공개 연도로 범위를 좁혀 주세요.");
            return answer(text.toString(), true, shown.stream().map(Content::getId).toList());
        }
        ChatDiagnostics.phase(ChatDiagnostics.Stage.RENDER);
        var work = matches.get(0);
        var presentation=budget.presentation();
        if(presentation!=ResponsePresentation.DEFAULT) {
            String body=switch(presentation.focus()) {
                case PLOT -> presentation.plot(work.getOverview());
                case FULL -> "장르: "+field(work.getGenres())+(presentation.spoilerFree()?"":"\n줄거리: "+presentation.plot(work.getOverview()));
                case REASONS -> "카탈로그 장르: "+field(work.getGenres())+"\n카탈로그 상세 조회만으로 개인별 추천 이유를 확인한 것은 아니에요.";
            };
            if(presentation.spoilerFree()&&presentation.focus()==ResponsePresentation.Focus.FULL)body+="\n"+presentation.plot(work.getOverview());
            return answer(label(work)+"\n"+body,true,List.of(work.getId()));
        }
        return answer("현재 카탈로그에 저장된 작품 정보예요.\n\n" + label(work)
                + "\n장르: " + field(work.getGenres())
                + "\n" + duration(work)
                + "\n카탈로그 줄거리: " + field(work.getOverview())
                + "\n\n" + CATALOG_LIMITS, true, List.of(work.getId()));
    }

    private static String label(Content work) {
        String type = "MOVIE".equalsIgnoreCase(work.getType()) ? "영화"
                : "TV".equalsIgnoreCase(work.getType()) ? "시리즈" : "유형 정보 없음";
        return work.getTitle() + " (ID: " + work.getId() + ") · " + type
                + " · 공개일: " + (work.getReleaseDate() == null ? "정보 없음" : work.getReleaseDate());
    }
    private static String field(String value) { return value == null || value.isBlank() ? "정보 없음" : value; }
    private static String duration(Content work) {
        var candidate = CatalogCandidate.from(work);
        Integer minutes = "MOVIE".equalsIgnoreCase(work.getType()) ? candidate.runtimeMinutes() : candidate.episodeRuntimeMinutes();
        return ("MOVIE".equalsIgnoreCase(work.getType()) ? "러닝타임: " : "회당 러닝타임(대표값, 회차별 차이 가능): ")
                + (minutes == null ? "정보 없음" : minutes + "분");
    }
    private static ChatResponse answer(String text, boolean grounded) {
        return new ChatResponse(text, new ChatResponse.Usage(0, 0, 0), grounded);
    }
    private static ChatResponse answer(String text, boolean grounded, List<Long> ids) {
        return new ChatResponse(text, new ChatResponse.Usage(0, 0, 0), grounded, ids);
    }
}
