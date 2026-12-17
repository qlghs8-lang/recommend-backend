package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.domain.InteractionType;
import com.example.recommend.chat.domain.RecommendationProvenance;
import com.example.recommend.chat.domain.ExternalWorkReference;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import java.util.*;
import java.util.regex.Pattern;

@Service
public class ChatRouter {
    private final AiClient client;
    private final CatalogRecommendations recommendations;
    private final ChatInteractionReader interactions;
    private final CatalogDetails details;
    private final AiProperties properties;
    private final ObjectProvider<CatalogDetailEnrichment> detailEnrichment;
    private final ObjectProvider<OttDetailEnrichment> ottEnrichment;
    private final ObjectProvider<WebResearchDetailEnrichment> researchEnrichment;
    private final ObjectProvider<ExternalDiscoveryEnrichment> externalDiscovery;

    @Autowired
    public ChatRouter(AiClient client, CatalogRecommendations recommendations, ChatInteractionReader interactions,
            CatalogDetails details, AiProperties properties, ObjectProvider<CatalogDetailEnrichment> detailEnrichment,
            ObjectProvider<OttDetailEnrichment> ottEnrichment,ObjectProvider<WebResearchDetailEnrichment> researchEnrichment,
            ObjectProvider<ExternalDiscoveryEnrichment> externalDiscovery) {
        this.client = client; this.recommendations = recommendations; this.interactions = interactions;
        this.details = details; this.properties = properties; this.detailEnrichment = detailEnrichment;
        this.ottEnrichment=ottEnrichment;
        this.researchEnrichment=researchEnrichment;
        this.externalDiscovery=externalDiscovery;
    }
    public ChatRouter(AiClient client,CatalogRecommendations recommendations,ChatInteractionReader interactions,CatalogDetails details,
            AiProperties properties,ObjectProvider<CatalogDetailEnrichment> detailEnrichment,ObjectProvider<OttDetailEnrichment> ottEnrichment,
            ObjectProvider<WebResearchDetailEnrichment> researchEnrichment){
        this(client,recommendations,interactions,details,properties,detailEnrichment,ottEnrichment,researchEnrichment,null);
    }
    public ChatRouter(AiClient client,CatalogRecommendations recommendations,ChatInteractionReader interactions,CatalogDetails details,
            AiProperties properties,ObjectProvider<CatalogDetailEnrichment> detailEnrichment,ObjectProvider<OttDetailEnrichment> ottEnrichment){
        this(client,recommendations,interactions,details,properties,detailEnrichment,ottEnrichment,null);
    }
    public ChatRouter(AiClient client, CatalogRecommendations recommendations, ChatInteractionReader interactions,
            CatalogDetails details, AiProperties properties, ObjectProvider<CatalogDetailEnrichment> detailEnrichment) {
        this(client,recommendations,interactions,details,properties,detailEnrichment,null);
    }
    public ChatRouter(AiClient client, CatalogRecommendations recommendations, ChatInteractionReader interactions,
            CatalogDetails details, AiProperties properties) {
        this(client, recommendations, interactions, details, properties, null, null);
    }
    private static final String CLARIFY = "어떤 도움이 필요하신가요? 작품 추천·상세 정보·본인 반응 목록 중 원하는 일을 알려 주세요.";
    private static final String WORK_TARGET = "어떤 작품을 말씀하시나요? 제목이나 카탈로그 ID, 또는 최근 답변의 작품 순서를 알려 주세요. "
            + "비공개 반응 목록의 작품은 제목이나 ID를 직접 지정해 주세요.";
    private static final java.util.regex.Pattern SIMPLE_STUDIO_RECOMMENDATION = java.util.regex.Pattern.compile(
            "^(.{3,100}?)\\s*(애니메이션(?:\\s+영화|\\s+시리즈)?|영화|시리즈)\\s*추천(?:해\\s*줘|해\\s*주세요)?[.!?\\s]*$");
    private static final Pattern BRAND_SERIES = Pattern.compile(
            "(.{2,60}?)\\s*시리즈\\s*추천(?:해\\s*(?:줘|주세요))?[.!?]*");
    private static final Pattern REPEATED_CATALOG_ID_COMPARISON = Pattern.compile(
            "(?:카탈로그\\s+)?(?<targets>ID\\s*[:#]?\\s*(?<id>[1-9][0-9]{0,18})\\s*(?:와|과|및|,)\\s*"
            + "(?:카탈로그\\s+)?ID\\s*[:#]?\\s*\\k<id>)(?:\\s*작품)?\\s*(?:을|를)?\\s*비교"
            + "(?:\\s*해(?:\\s*(?:줘|주세요))?)?[.!?]*", Pattern.CASE_INSENSITIVE);

    public ChatResponse reply(long userId, List<AiMessage> context) {
        return reply(userId, context, Map.of());
    }

    public ChatResponse reply(long userId, List<AiMessage> context, Map<Integer, RecommendationProvenance> provenance) {
        return ChatDiagnostics.turn(() -> replyObserved(userId, context, provenance));
    }

    private ChatResponse replyObserved(long userId, List<AiMessage> context, Map<Integer, RecommendationProvenance> provenance) {
        var budget = new TurnBudget(properties);
        String current = context.get(context.size() - 1).text();
        ChatPlan comparison = null;
        CatalogDetails.ChoicePair pendingPair = null;
        if (context.size() >= 2) {
            var previous = context.get(context.size() - 2);
            if (CatalogDetails.offersChoices(previous)) {
                var pair = CatalogDetails.comparison(current);
                if (pair == null) pendingPair = CatalogDetails.menuPair(current);
                var positions = pair != null ? pair : pendingPair;
                var narrowed = positions == null ? details.narrow(previous, current, budget)
                        : details.comparisonRetry(previous, positions);
                if (narrowed != null) return withUsage(withCarriedConditions(narrowed, context, current), budget);
                if (pair != null) comparison = pair.plan(current);
            }
            var franchise = context.get(context.size() - 2).franchise();
            if (franchise != null) {
                var discovery = externalDiscovery == null ? null : externalDiscovery.getIfAvailable();
                if (discovery != null) {
                    ChatResponse response = null;
                    if (!franchise.choices().isEmpty()) {
                        response = discovery.chooseCollection(franchise, current, budget);
                    } else {
                        var position = FranchiseDiscovery.plotPosition(current);
                        if (position.isPresent()) {
                            int number = position.getAsInt();
                            if (number < 1 || number > franchise.works().size()) response = workTarget(franchise.works().size(), number, true);
                            else {
                                budget.presentation(new ResponsePresentation(1, ResponsePresentation.Focus.PLOT, false, false, "줄거리"));
                                response = discovery.detail(franchise.works().get(number - 1), current, budget);
                            }
                        }
                    }
                    if (response != null) return withUsage(withCarriedConditions(response, context, current), budget);
                }
            }
        }
        ChatDiagnostics.phase(ChatDiagnostics.Stage.CLASSIFY);
        var series = BRAND_SERIES.matcher(current.strip());
        if (series.matches()) {
            for (var studio : ProductionStudio.values()) {
                if (!studio.matchesBrand(series.group(1))) continue;
                ChatDiagnostics.reason(ChatDiagnostics.Reason.CONDITION_CLARIFICATION);
                var prompt = answer("TV 시리즈를 찾으시나요, 영화 연작을 찾으시나요? 제작사 기준이라면 ‘"
                        + studio.label() + "에서 만든 TV 시리즈 추천해줘’처럼, 영화 연작이라면 ‘스파이더맨 시리즈 개봉순으로 보여줘’처럼 알려 주세요.");
                return withUsage(withCarriedConditions(prompt, context, current), budget);
            }
        }
        var classified = comparison != null ? comparison : client.classify(context, budget);
        if (classified == null) throw ChatException.invalidResponse();
        ChatDiagnostics.phase(ChatDiagnostics.Stage.PLAN_VALIDATION);
        budget.remainingTime();
        validateSpans(classified, current);
        if (pendingPair != null && classified.clarification() == null && !pendingPair.matches(classified)) {
            var retry = details.retryPosition(context.get(context.size() - 2));
            return withUsage(withCarriedConditions(retry, context, current), budget);
        }
        var plan = recoverDuplicateCatalogComparison(classified, current);
        if(plan.presentation()!=null)plan.presentation().validate(current);
        budget.presentation(plan.presentation());
        ChatDiagnostics.plan(plan);
        var selection = plan.requests().get(0);
        if (selection.releaseOrder() != null) {
            if (context.size() < 2 || plan.requests().size() != 1) throw ChatException.invalidResponse();
            var result = details.selectRelease(context.get(context.size() - 2), selection, budget);
            return withUsage(withCarriedConditions(result, context, current), budget);
        }
        if (plan.requests().get(0).route() == ChatIntent.Route.COLLECTION) {
            var intent = plan.requests().get(0);
            if (!FranchiseDiscovery.permitsRequest(current, intent.title())) throw ChatException.invalidResponse();
            var discovery = externalDiscovery == null ? null : externalDiscovery.getIfAvailable();
            if (discovery == null) return withUsage(answer("지금은 영화 시리즈를 조회할 수 없어요."), budget);
            return withUsage(withCarriedConditions(discovery.collection(intent.title(), budget), context, current), budget);
        }
        if(plan.trending()!=null){
            plan.trending().validate(current);
            var criteria=RecommendationCriteria.from(plan.constraints(),context,current,plan.recommendationMode());
            if(criteria.clarification()!=null){ChatDiagnostics.reason(ChatDiagnostics.Reason.CONDITION_CLARIFICATION);return withUsage(answer(criteria.clarification()),budget);}
            var discovery=externalDiscovery==null?null:externalDiscovery.getIfAvailable();
            if(discovery==null)return withUsage(answer("TMDB 최신 탐색을 현재 사용할 수 없어요. 최신 유행 조건을 뺀 카탈로그 추천을 요청할 수 있으며 동의 전 대체 추천은 실행하지 않아요."),budget);
            return withUsage(discovery.trending(plan.trending(),criteria,budget.presentation(),budget,current),budget);
        }
        if (plan.dialogue() != null) {
            plan.dialogue().validate(current);
            return withUsage(withCarriedConditions(answer(plan.dialogue().render()), context, current), budget);
        }
        if (plan.clarification() != null) {
            ChatDiagnostics.clarification(plan.clarification().reason());
            var response=answer(switch (plan.clarification().reason()) {
                case TV_DURATION_UNIT -> "회당 길이가 짧은 시리즈를 찾으시나요, 전체 시청 시간이 짧은 시리즈를 찾으시나요? "
                        + "카탈로그에서는 대표 회당 길이를 확인할 수 있지만, 전체 시청 시간은 확인할 수 없어요.";
                case TITLE_BOUNDARY -> TitleBoundary.QUESTION;
                case QUALITATIVE_COMPARISON -> "연출·연기·작품성의 우열을 판단할 검증된 평가 자료가 없어 어느 작품이 더 뛰어나다고 답할 수 없어요. "
                        + "카탈로그에 저장된 장르·유형·공개일·줄거리를 나란히 비교하거나, 작품을 특정하지 않는 일반적인 연출 평가 기준을 설명할 수 있어요.";
                case LATEST_DISCOVERY -> "요청한 지역·서비스 기준의 정확한 순위나 전체 실시간 순위를 확인할 수 없어 그 조건을 충족하는 추천이라고 안내할 수 없어요. "
                        + "범위를 바꾸면 TMDB 일간·주간 트렌드 탐색이나 최신 동향을 보장하지 않는 카탈로그 추천을 요청할 수 있어요. "
                        + "최신 유행 조건을 빼고 나머지 조건으로 찾아볼까요? 동의 전에는 조건을 바꾸거나 대체 추천을 실행하지 않아요.";
                case WORK_TARGET -> WORK_TARGET;
                case REQUEST_LIMIT -> "한 번에 최대 두 가지 요청을 처리할 수 있어요. 먼저 처리할 한두 가지를 골라 주세요.";
                case REQUEST_GOAL -> CLARIFY;
            });
            if(plan.clarification().reason()==Clarification.Reason.WORK_TARGET)response=withCarriedConditions(response,context,current);
            return withUsage(response, budget);
        }
        // Validate every span and resolve every reference before starting any operation.
        boolean compound = plan.requests().size() > 1;
        ChatDiagnostics.phase(ChatDiagnostics.Stage.REFERENCES);
        var resolved = new ArrayList<ChatIntent>();
        var rationaleTargets = new HashMap<Integer, Reference>();
        var externalTargets=new HashMap<Integer,ExternalWorkReference>();
        var referencedDetails=new HashSet<Integer>();
        for (var intent : plan.requests()) {
            String question = intent.question() == null ? current : intent.question();
            if (!current.contains(question)) throw ChatException.invalidResponse();
            if (intent.referenceTurn() != null) {
                var citedTurn = referencedAssistant(context, intent.referenceTurn());
                if (intent.referencePosition() > 5 && (citedTurn == null || citedTurn.franchise() == null
                        || citedTurn.franchise().works().isEmpty())) throw ChatException.invalidResponse();
                var external = citedTurn == null ? List.<ExternalWorkReference>of() : citedTurn.workReferences();
                if(!external.isEmpty()){
                    if(intent.route()!=ChatIntent.Route.DETAIL)
                        return finishRecovery(answer("TMDB 외부 검색 후보의 카탈로그 추천 이유·개인 반응은 조회하지 않아요. 작품의 줄거리·출연진 같은 상세 정보를 요청해 주세요."),
                                context, current, budget, compound);
                    int index=intent.referencePosition()==0?external.size()==1?0:-1:intent.referencePosition()-1;
                    if(index<0||index>=external.size()) {
                        var response=workTarget(external.size(),intent.referencePosition(),true);
                        return finishRecovery(response, context, current, budget, true);
                    }
                    externalTargets.put(resolved.size(),external.get(index));resolved.add(intent);continue;
                }
                var target = referencedWork(context, provenance, intent.referenceTurn(), intent.referencePosition(),
                        intent.route() == ChatIntent.Route.RATIONALE);
                if (target == null) {
                    var response=workTarget(context,intent.referenceTurn(),intent.referencePosition());
                    return finishRecovery(response, context, current, budget, true);
                }
                if (intent.route() == ChatIntent.Route.RATIONALE) {
                    if (target.request() == null)
                        return finishRecovery(answer("앞선 추천 당시의 요청을 확인할 수 없어 추천 이유를 연결하기 어려워요. 어떤 조건과의 연결이 궁금하신가요?"),
                                context, current, budget, compound);
                    rationaleTargets.put(resolved.size(), target);
                    resolved.add(new ChatIntent(intent.route(), intent.media(), null, null, null,
                            intent.referenceTurn(), intent.referencePosition(), question));
                    continue;
                }
                // Owner-checked server metadata, never an ID extracted from model/user answer text.
                referencedDetails.add(resolved.size());
                resolved.add(new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, null, target.ids().get(0), null,
                        null, null, "ID " + target.ids().get(0)));
            } else resolved.add(new ChatIntent(intent.route(), intent.media(), intent.title(), intent.contentId(),
                    intent.releaseYear(), null, null, question));
        }
        if(!externalTargets.isEmpty()){
            if(compound)
                return finishRecovery(answer("TMDB 외부 작품의 상세는 한 번에 한 작품씩 요청해 주세요."), context, current, budget, true);
            var discovery=externalDiscovery==null?null:externalDiscovery.getIfAvailable();
            if(discovery==null)return withUsage(answer("TMDB 외부 작품 상세를 현재 조회할 수 없어요."),budget);
            var target=externalTargets.get(0);
            var response=discovery.detail(target,current,budget);
            if(response.provenance()==null&&!response.catalogGrounded()&&response.contentIds().isEmpty()
                    &&response.externalReferences().equals(List.of(target))){
                // Active filters are independent of the older work being inspected. Never restore target-turn filters.
                response=withCarriedConditions(response,context,current);
            }
            return withUsage(response,budget);
        }
        // Validate all semantic criteria before any branch can read private data or start work.
        var criteria = RecommendationCriteria.NONE;
        for (var intent : resolved) if (intent.route() == ChatIntent.Route.RECOMMEND || intent.route() == ChatIntent.Route.PERSONALIZED) {
            var constraints = intent.route() == ChatIntent.Route.RECOMMEND
                    ? explicitStudioConstraints(plan.constraints(), intent.question()) : plan.constraints();
            criteria = RecommendationCriteria.from(constraints, context, intent.question(), plan.recommendationMode());
            if (constraints.stream().anyMatch(c -> c.kind() == RecommendationConstraint.Kind.STUDIO)) {
                var discovery = externalDiscovery == null ? null : externalDiscovery.getIfAvailable();
                if (compound || intent.route() != ChatIntent.Route.RECOMMEND)
                    return finishRecovery(answer("제작사를 조건으로 찾을 때는 일반 작품 추천을 따로 요청해 주세요."),
                            context, current, budget, compound);
                if (criteria.clarification() == null && discovery != null)
                    return withUsage(discovery.byStudio(criteria, intent.question(), budget), budget);
                if (criteria.clarification() == null)
                    return withUsage(answer("지금은 외부 작품의 제작사 정보를 조회할 수 없어요."), budget);
            }
            String clarification = criteria.clarification();
            if (clarification != null) {
                ChatDiagnostics.reason(ChatDiagnostics.Reason.CONDITION_CLARIFICATION);
                return finishRecovery(answer(clarification), context, current, budget, compound);
            }
        }
        // Resolve details first; do not proceed with other requests against an absent/ambiguous work.
        var detailAnswers = new HashMap<Integer, ChatResponse>();
        for (int i = 0; i < resolved.size(); i++) {
            var intent = resolved.get(i);
            if (intent.route() != ChatIntent.Route.DETAIL) continue;
            var result = details.reply(intent, intent.question(), budget);
            if(referencedDetails.contains(i)&&unreferencedRecovery(result))
                result=new ChatResponse("앞서 선택한 작품을 현재 카탈로그에서 찾지 못했어요. 새 추천을 받거나 다른 작품을 골라 주세요.",result.usage(),false);
            if(resolved.size()==1&&!result.catalogGrounded()&&intent.title()!=null&&externalDiscovery!=null){
                var external=externalDiscovery.getIfAvailable();
                if(external!=null) {
                    var response=external.lookupTitle(result,intent,intent.question(),budget);
                    if(response.provenance()==null&&!response.catalogGrounded()&&response.contentIds().isEmpty())
                        response=withCarriedConditions(response,context,current);
                    return withUsage(response,budget);
                }
            }
            detailAnswers.put(i, result);
            if (compound && result.contentIds().size() != 1)
                return finishRecovery(new ChatResponse(result.message() + "\n\n작품을 먼저 확정한 뒤 나머지 요청을 다시 말씀해 주세요.",
                        result.usage(), result.catalogGrounded(), result.contentIds()), context, current, budget, true);
        }
        if (plan.comparison() && detailAnswers.get(0).contentIds().equals(detailAnswers.get(1).contentIds()))
            return finishRecovery(answer("같은 작품을 두 번 지정했어요. 비교할 서로 다른 두 작품의 제목이나 ID를 알려 주세요."),
                    context, current, budget, true);

        var answers = new ArrayList<ChatResponse>();
        boolean privateList = false;
        for (int i = 0; i < resolved.size(); i++) {
            var intent = resolved.get(i);
            privateList |= intent.route().name().startsWith("LIST_");
            var operationContext = new ArrayList<>(context);
            operationContext.set(context.size() - 1, new AiMessage(AiMessage.Role.USER, intent.question()));
            if (intent.route() == ChatIntent.Route.RATIONALE) {
                var target = rationaleTargets.get(i);
                var savedConditions = target.provenance() == null ? null : target.provenance().conditions();
                var originalCriteria = savedConditions == null ? RecommendationCriteria.NONE
                        : new RecommendationCriteria(savedConditions, Set.of(), Set.of(), false);
                ChatResponse response;
                if (CatalogExcerpt.enabled(originalCriteria)) response = target.ids().size() == 1
                        ? recommendations.explainRecommendation(target.ids().get(0), target.request(), intent.question(), budget, originalCriteria)
                        : recommendations.explainRecommendations(target.ids(), target.request(), intent.question(), budget, originalCriteria);
                else response = target.ids().size() == 1
                        ? recommendations.explainRecommendation(target.ids().get(0), target.request(), intent.question(), budget)
                        : recommendations.explainRecommendations(target.ids(), target.request(), intent.question(), budget);
                answers.add(withProvenance(response, target.provenance(),budget.presentation().focus()!=ResponsePresentation.Focus.PLOT));
            } else answers.add(intent.route() == ChatIntent.Route.DETAIL ? detailAnswers.get(i)
                    : dispatch(userId, intent, List.copyOf(operationContext), budget, criteria));
            budget.remainingTime();
        }
        // Details are resolved before generation in compound requests. Recheck their
        // rendered public facts after that generation, before the whole turn is saved.
        if (!detailAnswers.isEmpty() && resolved.stream().anyMatch(intent -> switch (intent.route()) {
            case RECOMMEND, PERSONALIZED, EXPLAIN, RATIONALE -> true;
            default -> false;
        })) {
            for (var entry : detailAnswers.entrySet()) {
                var intent = resolved.get(entry.getKey());
                var currentDetail = details.reply(intent, intent.question(), budget);
                var originalDetail = entry.getValue();
                if (!currentDetail.message().equals(originalDetail.message())
                        || currentDetail.catalogGrounded() != originalDetail.catalogGrounded()
                        || !currentDetail.contentIds().equals(originalDetail.contentIds())) throw ChatException.invalidResponse();
            }
        }
        // External supplementation runs outside CatalogDetails' DB transaction and after any generation.
        // Never rerun the remote lookup during final validation.
        var discovery=resolved.size()!=1||resolved.get(0).route()!=ChatIntent.Route.RECOMMEND||externalDiscovery==null?null:externalDiscovery.getIfAvailable();
        if(discovery!=null)for(int i=0;i<resolved.size();i++)if(resolved.get(i).route()==ChatIntent.Route.RECOMMEND)
            answers.set(i,discovery.supplement(answers.get(i),criteria,resolved.get(i).question(),budget));
        boolean supplemented = false;
        boolean externalLinks = false, requiresRecheck = false;
        var enrich = plan.presentation()!=null || detailAnswers.isEmpty() || detailEnrichment == null ? null : detailEnrichment.getIfAvailable();
        var supplements = new LinkedHashMap<Integer, CatalogDetailEnrichment.Supplement>();
        if (enrich != null && enrich.enabled()) {
            for (int i = 0; i < resolved.size(); i++) if (detailAnswers.containsKey(i)) {
                var originalIntent = plan.requests().get(i);
                var addition = enrich.supplement(detailAnswers.get(i), originalIntent.question() == null ? current : originalIntent.question(), budget);
                supplements.put(i, addition); supplemented |= addition.metadata() != null;
                requiresRecheck |= addition.requiresRecheck();
                answers.set(i, addition.answer());
            }
        }
        var ott=plan.presentation()!=null || detailAnswers.isEmpty() || ottEnrichment==null ? null : ottEnrichment.getIfAvailable();
        if(ott!=null && ott.enabled()) {
            var session=ott.session();
            for(int i=0;i<resolved.size();i++)if(detailAnswers.containsKey(i)) {
                var originalIntent=plan.requests().get(i);
                var addition=ott.supplement(detailAnswers.get(i),answers.get(i),originalIntent.question()==null?current:originalIntent.question(),budget,session);
                requiresRecheck|=addition.requiresRecheck();externalLinks|=addition.hasSources();answers.set(i,addition.answer());
            }
        }
        var research=plan.presentation()!=null||detailAnswers.isEmpty()||researchEnrichment==null?null:researchEnrichment.getIfAvailable();
        if(research!=null && research.enabled()){
            var session=research.session();
            for(int i=0;i<resolved.size();i++)if(detailAnswers.containsKey(i)){
                var intent=plan.requests().get(i);
                var addition=research.supplement(detailAnswers.get(i),answers.get(i),intent.question()==null?current:intent.question(),budget,session);
                requiresRecheck|=addition.requiresRecheck();externalLinks|=addition.hasSources();answers.set(i,addition.answer());
            }
        }
        ChatDiagnostics.phase(ChatDiagnostics.Stage.FINAL_VALIDATION);
        if(requiresRecheck) {
            // Recheck every earlier TMDB proof after web/model work; never fetch again.
            for(var addition:supplements.values())enrich.verify(addition,budget);
            for(var entry:detailAnswers.entrySet()) {
                var intent=resolved.get(entry.getKey());var currentDetail=details.reply(intent,intent.question(),budget);
                var originalDetail=entry.getValue();
                if(!currentDetail.message().equals(originalDetail.message()) || currentDetail.catalogGrounded()!=originalDetail.catalogGrounded()
                        || !currentDetail.contentIds().equals(originalDetail.contentIds()))throw ChatException.invalidResponse();
            }
        }
        if (answers.size() == 1) {
            var response=answers.get(0);
            if(resolved.get(0).route()==ChatIntent.Route.EXPLAIN
                    ||resolved.get(0).route()==ChatIntent.Route.DETAIL&&(unreferencedRecovery(response)
                    ||detailAnswers.get(0).catalogGrounded()&&!detailAnswers.get(0).contentIds().isEmpty()&&response.provenance()==null
                    &&response.contentIds().equals(detailAnswers.get(0).contentIds())&&response.externalReferences().isEmpty()))
                response=withCarriedConditions(response,context,current);
            return withUsage(response, budget);
        }
        ChatDiagnostics.phase(ChatDiagnostics.Stage.RENDER);
        String prefix = privateList ? ChatInteractionReader.LIST_PREFIX + "복합 요청\n\n" : "";
        if (plan.comparison()) prefix += externalLinks
                ? "두 작품의 카탈로그 정보와 확인용 외부 출처를 안내해요. 시청 가능 여부와 작품성의 우열은 확정하지 않아요.\n\n"
                : supplemented
                ? "두 작품의 카탈로그 정보와 확인된 TMDB 보강 정보를 나란히 안내해요. 작품성의 우열은 판단하지 않아요.\n\n"
                : "두 작품의 카탈로그 정보를 나란히 비교해 드릴게요. 저장된 정보만 사용하며 해석이나 우열은 판단하지 않아요.\n\n";
        String text = prefix + "[1] " + answers.get(0).message() + "\n\n[2] " + answers.get(1).message();
        var ids = privateList ? List.<Long>of() : answers.stream().flatMap(a -> a.contentIds().stream()).distinct().limit(5).toList();
        RecommendationProvenance state = null;
        if (criteria.planned()) for (int i = 0; i < resolved.size(); i++) {
            if (resolved.get(i).route() != ChatIntent.Route.RECOMMEND && resolved.get(i).route() != ChatIntent.Route.PERSONALIZED) continue;
            var saved = answers.get(i).provenance();
            if (saved == null) continue; // Legacy/unconfirmed branches never acquire an invented checkpoint.
            if (saved.independentReferences() || !saved.request().equals(resolved.get(i).question())
                    || !Objects.equals(saved.conditions(), criteria.constraints()))
                throw ChatException.invalidResponse();
            // A new selection/reset is an authoritative boundary, not a carry of the previous state.
            // Combined public slots can include a detail work outside the recommendation basis.
            // Keep conditions only; private compounds still expose no slots or work/taste evidence.
            state = privateList ? RecommendationProvenance.conditionState(current, criteria.constraints())
                    : RecommendationProvenance.publicConditionState(current, criteria.constraints());
        }
        var response=new ChatResponse(text, budget.usage(), answers.stream().allMatch(ChatResponse::catalogGrounded), ids, state);
        if(state==null&&resolved.stream().allMatch(intent->switch(intent.route()) {
            case DETAIL, EXPLAIN, LIST_LIKE, LIST_DISLIKE, LIST_BOOKMARK -> true;
            default -> false;
        }))response=withCarriedConditions(response,context,current);
        return withUsage(response, budget);
    }

    private ChatResponse dispatch(long userId, ChatIntent intent, List<AiMessage> context, TurnBudget budget, RecommendationCriteria criteria) {
        switch (intent.route()) {
            case CLARIFY -> ChatDiagnostics.reason(ChatDiagnostics.Reason.REQUEST_GOAL);
            case DENIED -> ChatDiagnostics.reason(ChatDiagnostics.Reason.DENIED);
            case UNSUPPORTED -> ChatDiagnostics.reason(ChatDiagnostics.Reason.UNSUPPORTED);
            case OUT_OF_SCOPE -> ChatDiagnostics.reason(ChatDiagnostics.Reason.OUT_OF_SCOPE);
            default -> { }
        }
        return switch (intent.route()) {
            case RECOMMEND, PERSONALIZED -> recommendations.reply(userId, context,
                    intent.route() == ChatIntent.Route.PERSONALIZED, budget, criteria);
            case LIST_LIKE, LIST_DISLIKE, LIST_BOOKMARK -> new ChatResponse(
                    interactions.list(userId, InteractionType.valueOf(intent.route().name().substring(5)), intent.media()),
                    budget.usage(), true);
            case EXPLAIN -> new ChatResponse("영화·시리즈 일반 설명이에요. 카탈로그 정보나 최신 사실을 확인한 답변은 아니에요.\n\n"
                    + (context.size() > 1 ? client.explainWithContext(context, budget) : client.explain(intent.question(), budget)).message(), budget.usage(), false);
            case DENIED -> answer("다른 사용자의 반응 기록은 조회할 수 없어요. 로그인한 본인의 좋아요·싫어요·찜 목록만 확인할 수 있어요.");
            case CLARIFY -> answer(CLARIFY);
            case UNSUPPORTED -> answer(properties.isWebSearchEnabled()
                    ?"요청한 기능은 현재 지원하지 않아요. 반응 변경·삭제, 현재 재생 보장·전체 실시간 순위·요금 확정은 처리하지 않아요. "
                        + "대신 카탈로그 추천·본인 반응 목록·감상 대화나, 확정된 한 작품의 설정된 범위 내 웹 보조자료 확인을 요청할 수 있어요."
                    :"반응 변경·삭제나 실시간 뉴스·순위·시청 가능 서비스 조회는 지원하지 않아요. "
                        + "대신 카탈로그 추천·본인 반응 목록·카탈로그 상세·영화·시리즈 일반 설명·감상 대화 중 원하는 도움을 요청해 주세요.");
            case OUT_OF_SCOPE -> answer("저는 영화·시리즈와 사용자 취향을 돕는 도우미예요. 작품 추천, 본인 반응 목록, 작품 상세나 영화·시리즈 용어를 물어봐 주세요.");
            case GREETING -> answer("안녕하세요! 영화·시리즈 추천, 본인 반응 목록, 카탈로그 작품 상세와 영화·시리즈 일반 설명을 도와드릴게요.");
            case DETAIL, RATIONALE, DISCUSS, TRENDING, COLLECTION -> throw ChatException.invalidResponse();
        };
    }

    private record Reference(List<Long> ids, String request, RecommendationProvenance provenance) { }
    private static AiMessage referencedAssistant(List<AiMessage> context, int turn) {
        int seen=0;
        for(int i=context.size()-2;i>=0;i--){var m=context.get(i);if(m.role()==AiMessage.Role.ASSISTANT&&++seen==turn)return m;}
        return null;
    }

    private static Reference referencedWork(List<AiMessage> context, Map<Integer, RecommendationProvenance> provenance,
            int turn, int position, boolean allowGroup) {
        int seen = 0;
        for (int i = context.size() - 2; i >= 0; i--) {
            var message = context.get(i);
            if (message.role() != AiMessage.Role.ASSISTANT || ++seen != turn) continue;
            var ids = message.contentIds();
            if (ids.isEmpty() || (position == 0 && ids.size() != 1 && !allowGroup)) return null;
            int index = position == 0 ? 0 : position - 1;
            if (index >= ids.size()) return null;
            String request = i > 0 && context.get(i - 1).role() == AiMessage.Role.USER ? context.get(i - 1).text() : null;
            var selected = position == 0 && allowGroup ? List.copyOf(ids) : List.of(ids.get(index));
            var saved = provenance.get(i);
            if (saved != null) {
                if (!saved.permitsPublicReferences(ids)) throw ChatException.invalidResponse();
                if(saved.conditionOnly()) {
                    // Public slots remain usable, but condition checkpoints are never a recommendation basis.
                    saved=null;request=null;
                } else { saved = saved.select(selected); request = saved.request(); }
            }
            return new Reference(selected, request, saved);
        }
        return null;
    }

    private static ChatPlan recoverDuplicateCatalogComparison(ChatPlan plan, String question) {
        var clarification = plan.clarification();
        if (clarification == null) return plan;
        clarification.validate(question);
        if (clarification.reason() != Clarification.Reason.TITLE_BOUNDARY) return plan;

        // Match the whole request so quoted titles and additional operations retain their original route.
        var comparison = REPEATED_CATALOG_ID_COMPARISON.matcher(question.strip());
        if (!comparison.matches() || !clarification.source().contains(comparison.group("targets"))) return plan;
        long id;
        try {
            id = Long.parseLong(comparison.group("id"));
        } catch (NumberFormatException ignored) {
            return plan;
        }
        var detail = new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.ANY, null, id, null);
        return new ChatPlan(List.of(detail, detail), true);
    }

    private static void validateSpans(ChatPlan plan, String current) {
        if (plan.requests().size() == 1) {
            var question = plan.requests().get(0).question();
            if (question != null && !question.equals(current)) throw ChatException.invalidResponse();
            return;
        }
        // No non-whitespace characters may disappear. Comparisons use the complete question for both locators.
        if (plan.comparison()) {
            if (plan.requests().stream().anyMatch(r -> r.question() != null && !r.question().equals(current)))
                throw ChatException.invalidResponse();
            return;
        }
        int end = 0;
        for (var request : plan.requests()) {
            if (request.question() == null) throw ChatException.invalidResponse();
            int start = current.indexOf(request.question(), end);
            if (start < 0 || !current.substring(end, start).isBlank())
                throw ChatException.invalidResponse();
            end = start + request.question().length();
        }
        if (!current.substring(end).isBlank()) throw ChatException.invalidResponse();
    }

    private static List<RecommendationConstraint> explicitStudioConstraints(List<RecommendationConstraint> constraints, String question) {
        // Recover the common unambiguous phrasing even when the classifier omitted the studio or treated it as a topic.
        String questionStart = question.stripLeading();
        var request = SIMPLE_STUDIO_RECOMMENDATION.matcher(questionStart);
        if (!request.matches()) return constraints;
        String source = request.group(1).stripTrailing();
        var name = ProductionStudio.nameInClause(source).orElse(null);
        if (name == null) return constraints;
        var fixedStudio = ProductionStudio.fixedStudio(source);
        String value = fixedStudio.map(Enum::name).orElse(name);
        boolean recognized = fixedStudio.isPresent() || !ProductionStudio.searchName(name).equals(name)
                || constraints.stream().anyMatch(c -> c.kind() == RecommendationConstraint.Kind.STUDIO && c.source().equals(source));
        if (!recognized) return constraints;

        String format = request.group(2);
        String productionAndFormat = questionStart.substring(0, request.end(2));
        var result = new ArrayList<>(constraints.stream().filter(c -> c.kind() != RecommendationConstraint.Kind.STUDIO
                && !(Set.of(RecommendationConstraint.Kind.TOPIC, RecommendationConstraint.Kind.UNVERIFIABLE).contains(c.kind())
                        && productionAndFormat.contains(c.source()))).toList());
        result.add(new RecommendationConstraint(RecommendationConstraint.Kind.STUDIO, value, source, List.of()));
        if (format.startsWith("애니메이션") && result.stream().noneMatch(c -> c.kind() == RecommendationConstraint.Kind.GENRE_ALL && c.value().equals("animation")))
            result.add(new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL, "animation", "애니메이션", List.of()));
        if ((format.endsWith("영화") || format.endsWith("시리즈")) && result.stream().noneMatch(c -> c.kind() == RecommendationConstraint.Kind.MEDIA)) {
            boolean movie = format.endsWith("영화");
            result.add(new RecommendationConstraint(RecommendationConstraint.Kind.MEDIA, movie ? "MOVIE" : "TV", movie ? "영화" : "시리즈", List.of()));
        }
        return result;
    }

    private static boolean unreferencedRecovery(ChatResponse response) {
        return !response.catalogGrounded()&&response.contentIds().isEmpty()
                &&response.externalReferences().isEmpty()&&response.provenance()==null;
    }

    private static ChatResponse withCarriedConditions(ChatResponse response, List<AiMessage> context, String current) {
        for(int i=context.size()-2;i>=0;i--) {
            var message=context.get(i);
            if(message.role()==AiMessage.Role.ASSISTANT&&message.recommendationConditions()!=null) {
                // Carrying filters never changes them or creates work/rationale authority.
                var state=RecommendationProvenance.carryConditions(current,message.recommendationConditions());
                return new ChatResponse(response.message(), response.usage(), response.catalogGrounded(), response.contentIds(),
                        state, response.externalReferences(), response.recommendation(), response.franchise());
            }
        }
        return response;
    }

    private static ChatResponse withUsage(ChatResponse response, TurnBudget budget) {
        budget.remainingTime();
        ChatDiagnostics.phase(ChatDiagnostics.Stage.RENDER);
        return new ChatResponse(response.message(), budget.usage(), response.catalogGrounded(), response.contentIds(),
                response.provenance(), response.externalReferences(), response.recommendation(), response.franchise());
    }
    private static ChatResponse finishRecovery(ChatResponse response, List<AiMessage> context, String current,
            TurnBudget budget, boolean carryConditions) {
        // Preflight did not execute the recommendation, so its planned conditions are not a new selection or reset.
        if (carryConditions) response = withCarriedConditions(response, context, current);
        return withUsage(response, budget);
    }

    private static ChatResponse withProvenance(ChatResponse response, RecommendationProvenance saved,boolean includeTaste) {
        if (saved == null || !response.contentIds().equals(saved.ids())) return response;
        String text = response.message();
        if (includeTaste && saved.positiveHistory() != null) {
            var local = new StringBuilder(text).append("\n\n아래 개인화 기준은 최초 추천 당시 기록이며, 현재 반응과 다를 수 있어요.\n")
                    .append(ChatTaste.summary(saved.positiveHistory()));
            for (var work : saved.works()) local.append("\n\n당시 선정 기준 · ID: ").append(work.contentId())
                    .append("\n").append(ChatTaste.reason(work.score(), work.positiveGenres()));
            text = local.toString();
        }
        // Rationale describes an older recommendation; it must not replace the active condition state.
        return new ChatResponse(text, response.usage(), response.catalogGrounded(), response.contentIds(),
                new RecommendationProvenance(saved.request(), saved.positiveHistory(), saved.works()));
    }
    private static ChatResponse workTarget() { ChatDiagnostics.reason(ChatDiagnostics.Reason.WORK_TARGET); return answer(WORK_TARGET); }
    private static ChatResponse workTarget(List<AiMessage> context,int turn,int position) {
        int seen=0;
        for(int i=context.size()-2;i>=0;i--){
            var message=context.get(i);
            if(message.role()==AiMessage.Role.ASSISTANT&&++seen==turn)
                return workTarget(message.contentIds().size(),position,false);
        }
        return workTarget();
    }
    private static ChatResponse workTarget(int count,int position,boolean external) {
        if(count==0)return workTarget();
        ChatDiagnostics.reason(ChatDiagnostics.Reason.WORK_TARGET);
        String text="지정한 앞선 답변에는 "+(external?"TMDB 외부 작품":"공개 작품")+"이 "+count+"개 있어요.";
        if(position>count)text+=" "+position+"번째 작품은 없어요.";
        text+=count==1?" 그 답변의 1번째 작품을 지정해 다시 요청해 주세요.":" 그 답변의 1~"+count+"번째 중 하나를 골라 다시 요청해 주세요.";
        // Counts describe the requested historical answer only. A clarification grants no new work slots.
        return answer(text);
    }
    private static ChatResponse answer(String text) { return new ChatResponse(text, new ChatResponse.Usage(0, 0, 0), false); }
}
