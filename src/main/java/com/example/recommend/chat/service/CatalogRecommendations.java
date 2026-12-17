package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.domain.RecommendationDisplay;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.repository.CatalogSnapshotRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import java.util.*;
import java.util.function.Function;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class CatalogRecommendations {
    private final CatalogRetriever retriever;
    private final AiClient client;
    private final CatalogSnapshotRepository contents;
    private final CatalogToolService tools;
    private final ChatInteractionReader interactions;
    private static final String NO_MATCH = "현재 검색한 카탈로그 후보에서 추천할 작품을 찾지 못했어요. "
            + "원하는 장르나 영화·시리즈 범위를 바꿔서 다시 찾아볼까요? 조건은 자동으로 변경하지 않아요.";

    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public ChatResponse explainRecommendations(List<Long> ids, String originalRequest, String question, TurnBudget budget) {
        return explainRecommendations(ids, originalRequest, question, budget, RecommendationCriteria.NONE);
    }

    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public ChatResponse explainRecommendations(List<Long> ids, String originalRequest, String question, TurnBudget budget, RecommendationCriteria originalCriteria) {
        if (ids == null || ids.isEmpty() || ids.size() > 5 || new HashSet<>(ids).size() != ids.size()
                || ids.stream().anyMatch(id -> id == null || id <= 0)) throw ChatException.invalidResponse();
        ChatDiagnostics.phase(ChatDiagnostics.Stage.RETRIEVAL);
        var works = new ArrayList<CatalogCandidate>();
        for (long id : ids) {
            budget.remainingTime();
            var work = rationaleWork(id, originalCriteria).orElse(null);
            if (work == null) return new ChatResponse("앞서 안내한 작품 중 현재 카탈로그에서 찾을 수 없는 작품이 있어요. 새 추천을 받아 주세요.",
                    budget.usage(), false);
            works.add(work);
        }
        var informative = works.stream().filter(w -> !w.genres().isBlank() || !w.overview().isBlank()).toList();
        ChatDiagnostics.phase(ChatDiagnostics.Stage.SELECTION);
        Map<Long, CatalogRationale> explanations = informative.isEmpty() ? Map.of()
                : client.justifyMany(originalRequest, question, informative, budget);
        ChatDiagnostics.phase(ChatDiagnostics.Stage.GROUNDING);
        var expected = informative.stream().map(CatalogCandidate::id).collect(Collectors.toSet());
        if (explanations == null || !explanations.keySet().equals(expected)) throw ChatException.invalidResponse();
        for (var work : works) {
            budget.remainingTime();
            if (!rationaleWork(work.id(), originalCriteria).filter(work::equals).isPresent()) throw ChatException.invalidResponse();
            if (explanations.containsKey(work.id())) {
                var rationale = explanations.get(work.id());
                if (rationale == null) throw ChatException.invalidResponse();
                rationale.validate(work);
            }
        }
        if(budget.presentation()!=ResponsePresentation.DEFAULT) {
            var out=new StringBuilder(budget.presentation().focus()==ResponsePresentation.Focus.PLOT
                    ?"앞서 추천한 작품의 카탈로그 줄거리를 안내할게요.":"검증된 카탈로그 근거로 추천 이유를 설명할게요.");
            for(var work:works)out.append("\n\n").append(work.title()).append(" (ID: ").append(work.id()).append(")\n")
                .append(presentedRationale(work,explanations.get(work.id()),budget.presentation()));
            return new ChatResponse(out.toString(),budget.usage(),true,ids);
        }
        ChatDiagnostics.phase(ChatDiagnostics.Stage.RENDER);
        var text = new StringBuilder("앞서 추천한 작품들의 이유를 각각 설명할게요. 당시 요청과 현재 카탈로그 정보를 바탕으로 했어요.");
        for (int i = 0; i < works.size(); i++) {
            var work = works.get(i);
            text.append("\n\n[").append(i + 1).append("] ").append(work.title()).append(" (ID: ").append(work.id()).append(")");
            var rationale = explanations.get(work.id());
            if (rationale == null || rationale.evidence().isEmpty()) text.append("\n요청 조건에 맞는다고 설명할 카탈로그 근거가 부족해요.");
            else {
                for (var evidence : rationale.evidence()) text.append("\n카탈로그 근거: ").append(evidence.quote());
                text.append("\n추천 이유(모델의 해석): ").append(rationale.interpretation());
            }
        }
        text.append("\n\n특정 작품만 더 궁금하면 제목이나 순서를 말씀해 주세요. 계절감·분위기나 개인 취향 적합성은 확정하기 어려워요.");
        budget.remainingTime();
        return new ChatResponse(text.toString(), budget.usage(), true, ids);
    }

    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public ChatResponse explainRecommendation(long contentId, String originalRequest, String question, TurnBudget budget) {
        return explainRecommendation(contentId, originalRequest, question, budget, RecommendationCriteria.NONE);
    }

    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public ChatResponse explainRecommendation(long contentId, String originalRequest, String question, TurnBudget budget, RecommendationCriteria originalCriteria) {
        budget.remainingTime();
        var work = rationaleWork(contentId, originalCriteria).orElse(null);
        if (work == null) return new ChatResponse("앞서 안내한 작품을 현재 카탈로그에서 찾지 못했어요. 다른 작품을 골라 주세요.",
                budget.usage(), false);
        if (work.genres().isBlank() && work.overview().isBlank())
            return new ChatResponse(work.title() + " (ID: " + work.id() + ")\n"
                    +(budget.presentation().focus()==ResponsePresentation.Focus.PLOT?presentedRationale(work,null,budget.presentation()):"추천 근거를 설명할 장르·줄거리 정보가 부족해요."),
                    budget.usage(), true, List.of(work.id()));
        ChatDiagnostics.phase(ChatDiagnostics.Stage.SELECTION);
        var rationale = client.justify(originalRequest, question, work, budget);
        ChatDiagnostics.phase(ChatDiagnostics.Stage.GROUNDING);
        if (rationale == null) throw ChatException.invalidResponse();
        // Recheck public data after the network call; removed/changed works must not ground stale evidence.
        var current = rationaleWork(contentId, originalCriteria).orElseThrow(ChatException::invalidResponse);
        if (!current.equals(work)) throw ChatException.invalidResponse();
        rationale.validate(current);
        if(budget.presentation()!=ResponsePresentation.DEFAULT)return new ChatResponse(current.title()+" (ID: "+current.id()+")\n"
                +presentedRationale(current,rationale,budget.presentation()),budget.usage(),true,List.of(current.id()));
        budget.remainingTime();
        ChatDiagnostics.phase(ChatDiagnostics.Stage.RENDER);
        var text = new StringBuilder("앞서 안내한 ").append(current.title()).append(" (ID: ").append(current.id())
                .append(")에 대해, 당시 요청과 현재 카탈로그 정보를 바탕으로 설명할게요.");
        if (rationale.evidence().isEmpty()) text.append("\n\n요청 조건에 잘 맞는다고 설명할 카탈로그 근거가 부족해요.");
        else {
            text.append("\n\n카탈로그에서 확인한 근거:");
            for (var item : rationale.evidence()) text.append("\n- ")
                    .append(switch (item.field()) { case TITLE -> "제목"; case GENRES -> "장르"; case OVERVIEW -> "줄거리"; })
                    .append(": ").append(item.quote());
            text.append("\n\n요청과의 연결(모델의 해석): ").append(rationale.interpretation());
        }
        text.append("\n\n계절감·분위기나 개인 취향에 맞는지는 카탈로그 정보만으로 확정하기 어려워요.");
        return new ChatResponse(text.toString(), budget.usage(), true, List.of(current.id()));
    }

    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public ChatResponse reply(long userId, List<AiMessage> context, boolean personalized, TurnBudget budget) {
        return reply(userId, context, personalized, budget, RecommendationCriteria.NONE);
    }

    @Transactional(propagation = Propagation.NOT_SUPPORTED)
    public ChatResponse reply(long userId, List<AiMessage> context, boolean personalized, TurnBudget budget, RecommendationCriteria requestedCriteria) {
        String current = context.get(context.size() - 1).text().strip().toLowerCase(Locale.ROOT);
        if (requestedCriteria.clarification() != null) return new ChatResponse(requestedCriteria.clarification(),
                budget.usage(), false);
        // Freeze alias-based exclusions as trusted IDs for retrieval, tools and final validation.
        var resolvedCriteria = retriever.withReviewedAliasExclusions(requestedCriteria);
        final var criteria = resolvedCriteria == null ? requestedCriteria : resolvedCriteria;
        var taste = personalized ? interactions.taste(userId) : null;
        var retrieved = (taste == null ? criteria.active() || criteria.planned() ? retriever.retrieve(context, criteria) : retriever.retrieve(context)
                : criteria.active() || criteria.planned() ? retriever.retrievePersonalized(userId, context, taste, criteria) : retriever.retrievePersonalized(userId, context, taste))
                .stream().filter(criteria::matches).toList();
        var enforced = criteria.shortestKnown(retrieved);
        var candidates = retrieved.stream().filter(enforced::matches).toList();
        String noMatch = criteria.active() ? criteria.noMatch() : taste == null ? NO_MATCH
                : "이미 반응한 작품을 제외한 카탈로그에서 조건에 맞는 새 추천을 찾지 못했어요. 장르나 영화/시리즈 조건을 바꿔 주세요.";
        if (candidates.isEmpty()) { ChatDiagnostics.reason(ChatDiagnostics.Reason.NO_CANDIDATES); return recovery(noMatch, new ChatResponse.Usage(0, 0, 0), context, criteria); }
        // Local personalization keeps private taste data off the provider and prevents tool bypasses of ranking/exclusions.
        var presentation=budget.presentation();
        var session = taste == null ? (presentation==ResponsePresentation.DEFAULT?tools.session(userId,candidates,enforced):tools.session(userId,candidates,enforced,presentation)) : null;
        budget.remainingTime();
        ChatDiagnostics.phase(ChatDiagnostics.Stage.SELECTION);
        var selection = taste == null ? client.recommendWithTools(context, session, budget)
                : new CatalogSelection(candidates.stream().limit(presentation.count()).map(CatalogCandidate::id).toList(), new ChatResponse.Usage(0, 0, 0));
        ChatDiagnostics.phase(ChatDiagnostics.Stage.GROUNDING);
        var ids = selection.contentIds();
        var allowed = (session == null ? candidates : session.candidates()).stream().map(CatalogCandidate::id).collect(Collectors.toSet());
        if (ids == null || ids.size() > presentation.count() || new HashSet<>(ids).size() != ids.size()
                || ids.stream().anyMatch(id -> id == null || !allowed.contains(id))) throw ChatException.invalidResponse();
        ChatDiagnostics.selected(ids.size());
        if (ids.isEmpty()) { ChatDiagnostics.reason(ChatDiagnostics.Reason.NO_SELECTION); return recovery("카탈로그 후보는 찾았지만 현재 근거로 요청에 맞는 추천을 확정하지 못했어요.\n"
                + criteria.recoveryConditions()
                + "\n" + criteria.recoveryQuestion() + " 필수 조건은 자동으로 완화하지 않아요.", selection.usage(), context, criteria); }
        // Constructor snapshots read current DB values even when OSIV already manages the candidate entity.
        // Never render a deleted/outdated candidate or trust model-written titles.
        var verified = contents.findByIdIn(ids).stream().map(content -> CatalogExcerpt.project(content, enforced))
                .collect(Collectors.toMap(CatalogCandidate::id, Function.identity()));
        if (!verified.keySet().containsAll(ids)) throw ChatException.invalidResponse();
        if (verified.values().stream().anyMatch(work -> !enforced.matches(work))) throw ChatException.invalidResponse();
        if (enforced != criteria && ids.stream().anyMatch(id -> candidates.stream().filter(c -> c.id() == id).noneMatch(c ->
                Objects.equals(c.runtimeMinutes(), verified.get(id).runtimeMinutes())
                        && Objects.equals(c.episodeRuntimeMinutes(), verified.get(id).episodeRuntimeMinutes())))) throw ChatException.invalidResponse();
        if (taste == null) {
            if (!selection.reasons().keySet().equals(new HashSet<>(ids))) throw ChatException.invalidResponse();
            ids.forEach(id -> {
                var reason = selection.reasons().get(id);
                reason.validate(verified.get(id));
                criteria.validateTopicEvidence(reason);
            });
            if (criteria.subjective() && ids.stream().anyMatch(id -> selection.reasons().get(id).evidence().isEmpty())) throw ChatException.invalidResponse();
        }
        // Display requested states deterministically even if the model skipped the reaction tool.
        // This final local read is not sent to the provider and contains at most three verified works.
        boolean showReactions = ReactionSummary.requested(current);
        var reactions = showReactions
                ? interactions.read(userId, new LinkedHashSet<>(ids)) : null;
        if (showReactions && (reactions == null || !reactions.keySet().containsAll(ids))) throw ChatException.invalidResponse();
        ChatDiagnostics.phase(ChatDiagnostics.Stage.RENDER);
        var text = new StringBuilder("현재 카탈로그에서 찾은 추천 작품이에요.");
        if (criteria.active() && !presentation.brief()) text.append("\n").append(criteria.summary());
        if (taste != null && !presentation.brief()) text.append("\n").append(taste.summary());
        for (Long id : ids) {
            var c = verified.get(id);
            text.append("\n\n").append(c.title()).append(" (ID: ").append(c.id()).append(")");
            if(!presentation.brief()&&presentation.focus()!=ResponsePresentation.Focus.PLOT) {
            text.append("\n").append(c.type().equalsIgnoreCase("MOVIE") ? "영화" : "시리즈");
            if (!c.releaseDate().isEmpty()) text.append(" · ").append(c.releaseDate());
            if (!c.genres().isBlank()) text.append(" · ").append(c.genres());
            if (c.type().equalsIgnoreCase("MOVIE") && c.runtimeMinutes() != null) text.append("\n러닝타임: ").append(c.runtimeMinutes()).append("분");
            if (c.type().equalsIgnoreCase("TV") && c.episodeRuntimeMinutes() != null) text.append("\n회당 러닝타임(대표값): ").append(c.episodeRuntimeMinutes()).append("분 · 회차별 차이가 있을 수 있어요.");
            }
            if (reactions != null) text.append("\n").append(ReactionSummary.render(reactions.get(id)));
            if(presentation!=ResponsePresentation.DEFAULT) {
                if(presentation.focus()==ResponsePresentation.Focus.PLOT) text.append("\n줄거리: ").append(presentation.plot(c.overview()));
                else {
                    if(taste!=null)text.append("\n").append(taste.reason(c.genres()));
                    else if(!showReactions&&!session.privateDataRead())text.append("\n").append(presentation.reason(c,selection.reasons().get(id)));
                    if(presentation.focus()==ResponsePresentation.Focus.FULL&&!presentation.brief()&&!presentation.spoilerFree())
                        text.append("\n줄거리: ").append(presentation.plot(c.overview()));
                }
            } else {
            if (taste != null) text.append("\n").append(taste.reason(c.genres()));
            else {
                var reason = selection.reasons().get(id);
                if (reason.evidence().isEmpty()) text.append("\n추천 이유: 이 작품은 구체적인 카탈로그 근거가 부족해 적합성을 충분히 설명하기 어려워요.");
                else {
                    for (var evidence : reason.evidence()) text.append("\n카탈로그 근거: ").append(evidence.quote());
                    // Do not re-persist private reaction/taste claims in free-form provider text.
                    if (!showReactions && !session.privateDataRead()) text.append("\n추천 이유(모델의 해석): ").append(reason.interpretation());
                }
            }
            if (!c.overview().isBlank()) text.append("\n카탈로그 줄거리: ").append(c.overview());
            }
        }
        boolean fewerThanRequested = presentation != ResponsePresentation.DEFAULT && ids.size() < presentation.count();
        if (fewerThanRequested)
            text.append("\n\n이번에 확인한 추천은 ").append(ids.size()).append("편이에요. 편수를 채우기 위해 조건을 자동으로 완화하지 않았어요.");
        var provenance = new com.example.recommend.chat.domain.RecommendationProvenance(context.get(context.size() - 1).text(),
                taste == null ? null : taste.weights().values().stream().anyMatch(w -> w > 0),
                ids.stream().map(id -> taste == null
                        ? new com.example.recommend.chat.domain.RecommendationProvenance.Basis(id, null, List.of())
                        : taste.basis(id, verified.get(id).genres())).toList(), criteria.planned() ? criteria.constraints() : null);
        RecommendationDisplay display = null;
        // Reaction results have their own authorized layout. Keep those responses in text.
        if (!showReactions && (session == null || !session.privateDataRead())
                && verified.values().stream().allMatch(work -> !work.title().replaceAll("[\\p{Cc}\\p{Z}\\s]+", "").isEmpty())) {
            var works = ids.stream().map(id -> {
                var work = verified.get(id);
                Integer year = work.releaseDate().matches("[0-9]{4}-[0-9]{2}-[0-9]{2}")
                        ? Integer.valueOf(work.releaseDate().substring(0, 4)) : null;
                String reason = presentation.focus() == ResponsePresentation.Focus.PLOT ? null
                        : taste == null ? presentation.reason(work, selection.reasons().get(id)) : taste.reason(work.genres());
                String overview = presentation.focus() == ResponsePresentation.Focus.REASONS || presentation.spoilerFree()
                        || work.overview().isBlank() ? null : presentation.plot(work.overview());
                return new RecommendationDisplay.Work(id, work.title(), year, reason, overview, null, null);
            }).toList();
            var notes = new ArrayList<String>();
            if (criteria.active() && !presentation.brief()) notes.add(criteria.summary());
            if (taste != null && !presentation.brief()) notes.add(taste.summary());
            if (presentation.spoilerFree() && presentation.focus() != ResponsePresentation.Focus.REASONS)
                notes.add(presentation.plot(""));
            if (fewerThanRequested) notes.add("요청한 편수를 채우기 위해 조건을 완화하지 않았어요.");
            display = new RecommendationDisplay("카탈로그에서 추천 작품 " + works.size() + "편을 찾았어요.",
                    works, String.join(" ", notes));
        }
        return new ChatResponse(text.toString(), selection.usage(), true, ids, provenance, List.of(), display);
    }

    private static String presentedRationale(CatalogCandidate work,CatalogRationale reason,ResponsePresentation presentation) {
        if(presentation.focus()==ResponsePresentation.Focus.PLOT)return "카탈로그 줄거리: "+presentation.plot(work.overview());
        return reason==null?"설명할 근거가 부족해요.":presentation.reason(work,reason);
    }

    private Optional<CatalogCandidate> rationaleWork(long id, RecommendationCriteria criteria) {
        return CatalogExcerpt.enabled(criteria) ? retriever.detail(id, criteria) : retriever.detail(id);
    }

    private static ChatResponse recovery(String message, ChatResponse.Usage usage, List<AiMessage> context,
            RecommendationCriteria criteria) {
        // A valid request still updates its condition state when retrieval/selection returns no work.
        // Exceptions and unvalidated/legacy plans never acquire a checkpoint here.
        var state = criteria.planned() ? com.example.recommend.chat.domain.RecommendationProvenance.conditionState(
                context.get(context.size() - 1).text(), criteria.constraints()) : null;
        return new ChatResponse(message, usage, false, List.of(), state);
    }
}
