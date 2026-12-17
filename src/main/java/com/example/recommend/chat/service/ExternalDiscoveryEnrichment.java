package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.domain.RecommendationDisplay;
import com.example.recommend.chat.domain.RecommendationProvenance;
import com.example.recommend.chat.tmdb.*;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.*;
import java.time.Duration;
import java.text.BreakIterator;
import java.util.*;
import java.util.regex.Pattern;

/** A catalog miss may offer separately labeled external exploration, never fabricated registered recommendations. */
@Service
public class ExternalDiscoveryEnrichment {
    private final TmdbCatalogTool tool;
    private final FranchiseDiscovery franchises;
    private final ObjectProvider<OttDetailEnrichment> ott;
    private final ObjectProvider<WebResearchDetailEnrichment> research;
    @Autowired
    public ExternalDiscoveryEnrichment(TmdbCatalogTool tool,ObjectProvider<OttDetailEnrichment> ott,ObjectProvider<WebResearchDetailEnrichment> research){
        this.tool=tool;this.franchises=new FranchiseDiscovery(tool);this.ott=ott;this.research=research;
    }
    public ExternalDiscoveryEnrichment(TmdbCatalogTool tool,ObjectProvider<OttDetailEnrichment> ott){this(tool,ott,null);}
    public ExternalDiscoveryEnrichment(TmdbCatalogTool tool){this(tool,null);}

    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public ChatResponse collection(String title, TurnBudget budget) {
        return franchises.search(title, budget);
    }

    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public ChatResponse chooseCollection(com.example.recommend.chat.domain.FranchiseContext context, String current, TurnBudget budget) {
        return franchises.choose(context, current, budget);
    }

    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public ChatResponse byStudio(RecommendationCriteria criteria, String question, TurnBudget budget) {
        var studioConditions = criteria.constraints().stream().filter(c -> c.kind() == RecommendationConstraint.Kind.STUDIO).toList();
        if (studioConditions.size() != 1)
            return new ChatResponse("제작사 추천은 한 곳씩 확인할 수 있어요. 어느 제작사의 작품을 먼저 찾을까요?", budget.usage(), false);
        var supported = EnumSet.of(RecommendationConstraint.Kind.STUDIO, RecommendationConstraint.Kind.MEDIA,
                RecommendationConstraint.Kind.GENRE_ALL, RecommendationConstraint.Kind.GENRE_ANY, RecommendationConstraint.Kind.GENRE_EXCLUDE,
                RecommendationConstraint.Kind.YEAR_MIN, RecommendationConstraint.Kind.YEAR_MAX, RecommendationConstraint.Kind.MINUTES_MIN,
                RecommendationConstraint.Kind.MINUTES_MAX, RecommendationConstraint.Kind.EPISODE_MINUTES_MIN,
                RecommendationConstraint.Kind.EPISODE_MINUTES_MAX, RecommendationConstraint.Kind.TITLE_EXCLUDE);
        if (criteria.constraints().stream().anyMatch(c -> !supported.contains(c.kind()))
                || !criteria.onlyIds().isEmpty() || !criteria.excludedIds().isEmpty())
            return new ChatResponse("제작사와 함께 유형·장르·연도·러닝타임을 대조할 수 있어요. 이번 요청의 다른 조건도 함께 확인하기는 어려워요.",
                    budget.usage(), false);

        var studioCondition = studioConditions.get(0);
        var fixedStudio = ProductionStudio.fixedStudio(studioCondition.source());
        boolean episodic = criteria.constraints().stream().anyMatch(c -> c.kind().name().startsWith("EPISODE_MINUTES_"));
        var media = criteria.constraints().stream().filter(c -> c.kind() == RecommendationConstraint.Kind.MEDIA)
                .map(c -> TmdbMetadata.Media.valueOf(c.value())).findFirst().orElse(
                        episodic ? TmdbMetadata.Media.TV : TmdbMetadata.Media.MOVIE);
        boolean animation = criteria.constraints().stream().anyMatch(c -> c.kind() == RecommendationConstraint.Kind.GENRE_ALL && c.value().equals("animation"));
        var reserve = Duration.ofSeconds(5);
        TmdbCatalogTool.StudioSearch result;
        String studioLabel;
        if (fixedStudio.isPresent()) {
            var studio = fixedStudio.get();
            var titles = tool.discoverStudio(studio, media, animation, budget, reserve);
            result = new TmdbCatalogTool.StudioSearch(titles.status(), studio.companyNames(), titles.candidates());
            studioLabel = studio.label();
        } else {
            result = tool.discoverNamedStudio(studioCondition.value(), media, animation, budget, reserve);
            studioLabel = result.companies().values().stream().findFirst().orElse(studioCondition.value());
        }
        var otherCriteria = new RecommendationCriteria(criteria.constraints().stream()
                .filter(c -> c.kind() != RecommendationConstraint.Kind.STUDIO).toList(), Set.of(), Set.of(), false);
        var presentation = budget.presentation();
        var references = new ArrayList<ExternalWorkReference>();
        var entries = new ArrayList<String>();
        var cards = new ArrayList<RecommendationDisplay.Work>();
        for (var data : result.candidates()) {
            if (references.size() >= Math.min(2, presentation.count())) break;
            var credits = data.productionCompanyIds().stream().filter(result.companies()::containsKey)
                    .sorted().map(result.companies()::get).toList();
            if (credits.isEmpty() || data.media() != media || !otherCriteria.matches(candidateFacts(data))) continue;
            ExternalWorkReference reference;
            try { reference = ExternalWorkReference.from(data); }
            catch (ChatException ignored) { continue; }
            references.add(reference);
            cards.add(externalCard(data, reference, "TMDB 제작사 · " + String.join(", ", credits), presentation));
            var entry = new StringBuilder().append(references.size()).append(". ").append(reference.title()).append(" (")
                    .append(reference.releaseDate().getYear()).append(")\nTMDB 제작사: ").append(String.join(", ", credits));
            if (presentation.focus() != ResponsePresentation.Focus.PLOT && !data.genres().isEmpty())
                entry.append("\nTMDB 장르: ").append(safeTrend(String.join(", ", data.genres()), 160));
            if (presentation.focus() != ResponsePresentation.Focus.REASONS && !data.overview().isBlank())
                entry.append("\nTMDB 줄거리: ").append(safeTrend(presentation.plot(data.overview()), presentation.brief() ? 180 : 400));
            entries.add(entry.append("\nTMDB 출처: ").append(reference.sourceUrl()).toString());
        }
        var state = criteria.planned() ? RecommendationProvenance.conditionState(question, criteria.constraints()) : null;
        String scope = studioLabel + " 제작 크레딧을 기준으로 " + (media == TmdbMetadata.Media.TV ? "TV 시리즈" : "영화") + "를 확인했어요.";
        String text = references.isEmpty() ? switch (result.status()) {
            case FOUND -> "TMDB 검색 범위에서 요청 조건을 모두 확인할 수 있는 " + studioLabel + " 제작 작품을 찾지 못했어요.";
            case NOT_FOUND -> "TMDB에서 ‘" + studioLabel + "’와 일치하는 제작사를 확인하지 못했어요. 제작사의 공식 이름을 알려 주세요.";
            case AMBIGUOUS -> "TMDB에서 ‘" + studioLabel + "’에 해당하는 제작사가 여러 곳이에요. 제작 부문을 포함한 공식 이름을 알려 주세요.";
            default -> "지금은 TMDB에서 " + studioLabel + " 제작 정보를 확인하기 어려워요. 잠시 후 다시 요청해 주세요.";
        } : scope + "\n" + criteria.summary() + "\n\n" + String.join("\n\n", entries)
                + "\n\nTMDB 외부 검색 결과예요. 현재 시청 가능 여부는 확인하지 않았어요.";
        var display = cards.isEmpty() ? null : new RecommendationDisplay(studioLabel + " 제작 작품 "
                + cards.size() + "편을 확인했어요.", cards, externalNote(criteria, presentation,
                "TMDB 외부 검색 결과예요. 현재 시청 가능 여부는 확인하지 않았어요."));
        return new ChatResponse(text, budget.usage(), false, List.of(), state, references, display);
    }

    private static RecommendationDisplay.Work externalCard(TmdbMetadata data, ExternalWorkReference reference,
            String reason, ResponsePresentation presentation) {
        String overview = presentation.spoilerFree() || presentation.focus() == ResponsePresentation.Focus.REASONS
                || data.overview().isBlank() ? null : safeTrend(presentation.plot(data.overview()), presentation.brief() ? 180 : 400);
        String poster = data.posterPath() == null ? null : "https://image.tmdb.org/t/p/w185" + data.posterPath();
        return new RecommendationDisplay.Work(null, reference.title(), reference.releaseDate().getYear(),
                reason, overview, poster, reference.sourceUrl());
    }

    private static String externalNote(RecommendationCriteria criteria, ResponsePresentation presentation, String note) {
        var notes = new ArrayList<String>();
        if (criteria.active() && !presentation.brief()) notes.add(criteria.summary());
        if (presentation.spoilerFree() && presentation.focus() != ResponsePresentation.Focus.REASONS)
            notes.add(presentation.plot(""));
        notes.add(note);
        return String.join(" ", notes);
    }

    private static CatalogCandidate candidateFacts(TmdbMetadata data) {
        Integer episode = data.episodeRuntimeMinutes().stream().max(Integer::compareTo).orElse(null);
        return new CatalogCandidate(0, data.title(), data.media().name(), String.join(",", data.genres()),
                data.releaseDate().toString(), data.overview(), data.runtimeMinutes(), episode);
    }
    /** Bounded TMDB trends, distinct from catalog popularity, national box office and availability. */
    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public ChatResponse trending(TrendingDiscovery request,RecommendationCriteria criteria,ResponsePresentation presentation,TurnBudget budget){
        return trending(request,criteria,presentation,budget,null);
    }
    /** Only the router's source-validated current request may create a condition checkpoint. */
    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public ChatResponse trending(TrendingDiscovery request,RecommendationCriteria criteria,ResponsePresentation presentation,TurnBudget budget,String currentQuestion){
        if(currentQuestion!=null){
            request.validate(currentQuestion);
            if(!criteria.planned()||criteria.clarification()!=null)throw ChatException.invalidResponse();
        }
        var supported=Set.of(RecommendationConstraint.Kind.MEDIA,RecommendationConstraint.Kind.GENRE_ALL,RecommendationConstraint.Kind.GENRE_ANY,
                RecommendationConstraint.Kind.GENRE_EXCLUDE,RecommendationConstraint.Kind.YEAR_MIN,RecommendationConstraint.Kind.YEAR_MAX,
                RecommendationConstraint.Kind.MINUTES_MIN,RecommendationConstraint.Kind.MINUTES_MAX,
                RecommendationConstraint.Kind.EPISODE_MINUTES_MIN,RecommendationConstraint.Kind.EPISODE_MINUTES_MAX);
        if(criteria.constraints().stream().anyMatch(c->!supported.contains(c.kind()))||!criteria.onlyIds().isEmpty()||!criteria.excludedIds().isEmpty())
            return trendAnswer("TMDB 트렌드 탐색에서는 유형·장르·공개 연도·길이 조건을 대조할 수 있어요. 요청한 추가 조건은 이 탐색에서 확인할 수 없어 조건을 바꾸거나 조회를 실행하지 않았어요. 확인 가능한 조건으로 탐색할지 알려 주세요.",budget);
        var state=currentQuestion==null?null:RecommendationProvenance.conditionState(currentQuestion,criteria.constraints());
        var media=criteria.constraints().stream().filter(c->c.kind()==RecommendationConstraint.Kind.MEDIA).map(c->ChatIntent.Media.valueOf(c.value())).findFirst().orElse(ChatIntent.Media.ANY);
        var result=tool.trending(media,request.window(),budget,Duration.ofSeconds(5));
        String period=request.window()==TrendingDiscovery.Window.DAY?"day(일간)":"week(주간)";
        String basis="TMDB 트렌드 "+period+" · "+(media==ChatIntent.Media.ANY?"영화·TV":media==ChatIntent.Media.MOVIE?"영화":"TV")+" · 표시 언어 ko-KR";
        if(result.fetchedAt()==null)return trendAnswer(basis+"\n"+(result.status()==TmdbHttpClient.Status.DISABLED?"TMDB 최신 탐색이 비활성 상태예요.":"TMDB 최신 탐색을 지금 완료하지 못했어요.")
                +" 실시간 순위나 한국 흥행 순위로 대신 안내하지 않아요. 나중에 다시 요청하거나 최신 유행 조건을 뺀 카탈로그 추천을 요청할 수 있어요. 동의 전 대체 추천은 실행하지 않아요.",budget,state);
        var eligible=result.candidates().stream().filter(d->{
            Integer episode=d.episodeRuntimeMinutes().stream().max(Integer::compareTo).orElse(null);
            return criteria.matches(new CatalogCandidate(0,d.title(),d.media().name(),String.join(",",d.genres()),d.releaseDate().toString(),d.overview(),d.runtimeMinutes(),episode));
        }).limit(Math.min(2,presentation.count())).toList();
        var text=new StringBuilder(basis).append("\n트렌드 수집: ").append(trendTime(result.fetchedAt())).append(result.cacheHit()?" · 캐시":" · 새 조회");
        if(criteria.active())text.append("\n").append(criteria.summary());
        if(result.status()!=TmdbHttpClient.Status.FOUND)text.append("\n일부 상세 확인을 완료하지 못한 제한된 결과예요.");
        if(eligible.isEmpty())text.append("\n확인한 상위 후보 중 요청 조건을 모두 대조할 수 있는 작품이 없어요. 전체 트렌드에 작품이 없다는 뜻은 아니며 조건을 자동 완화하지 않았어요.");
        int position=0;
        for(var data:eligible){
            var reference=ExternalWorkReference.from(data);var registered=tool.registered(data,budget);
            text.append("\n\n").append(++position).append(". ").append(reference.title()).append(" (").append(data.releaseDate().getYear()).append(", ")
                    .append(data.media()==TmdbMetadata.Media.MOVIE?"영화":"TV").append(")\n")
                    .append(registered.isPresent()?"카탈로그 등록 연결 확인 · Content ID "+registered.get().contentId():"TMDB 외부 후보 · 카탈로그 ID 연결 미확인");
            if(presentation.focus()!=ResponsePresentation.Focus.PLOT)text.append("\nTMDB 장르: ").append(safeTrend(String.join(", ",data.genres()),160));
            if(presentation.focus()!=ResponsePresentation.Focus.REASONS)text.append("\nTMDB 줄거리: ").append(safeTrend(presentation.plot(data.overview()),presentation.brief()?180:400));
            text.append("\n상세 자료 수집: ").append(trendTime(data.fetchedAt())).append("\nTMDB 출처: ").append(reference.sourceUrl());
        }
        text.append("\n\nTMDB 이용 관심에 따른 상위 후보 일부로, 카탈로그 평점·한국 흥행·플랫폼 순위가 아니에요. ko-KR는 표시 언어이며 현재 시청 가능 여부·작품 적합성은 보장하지 않아요. 최대 두 작품의 외부 출처 탐색이며 앱 추천 카드·반응 저장과는 분리돼요.");
        return new ChatResponse(text.toString(),budget.usage(),false,List.of(),state,eligible.stream().map(ExternalWorkReference::from).toList());
    }
    private static ChatResponse trendAnswer(String text,TurnBudget budget){return new ChatResponse(text,budget.usage(),false);}
    private static ChatResponse trendAnswer(String text,TurnBudget budget,RecommendationProvenance state){return new ChatResponse(text,budget.usage(),false,List.of(),state);}
    private static String trendTime(java.time.Instant time){return time.atZone(java.time.ZoneId.of("Asia/Seoul")).format(java.time.format.DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm:ss 'KST'"));}
    private static String safeTrend(String value,int max){
        if(value.matches("(?is).*(?:https?://|www\\.|[<>\\[\\]{}]).*"))return "안전하게 표시할 자료가 없어 생략했어요.";
        return safe(value,max);
    }
    /** A false catalog result is a miss only after its separate title-boundary rejection is excluded. */
    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public ChatResponse lookupTitle(ChatResponse original,ChatIntent intent,String question,TurnBudget budget){
        if(original.catalogGrounded()||!original.contentIds().isEmpty()||!original.externalReferences().isEmpty()
                ||intent.route()!=ChatIntent.Route.DETAIL||intent.contentId()!=null||intent.referenceTurn()!=null
                ||!TmdbTitleQuery.permits(intent.title())||!TitleBoundary.permits(question,intent.title()))return original;
        var search=tool.findTitle(intent.title(),budget,Duration.ofSeconds(5));
        if(search.status()==TmdbHttpClient.Status.DISABLED||search.status()==TmdbHttpClient.Status.NOT_ALLOWED)return original;
        var eligible=new LinkedHashMap<String,TmdbMetadata>();
        for(var data:search.candidates()){
            if(!TmdbTitleQuery.matches(intent.title(),data)
                    ||(intent.media()!=ChatIntent.Media.ANY&&!intent.media().name().equals(data.media().name()))
                    ||data.releaseDate()==null||data.fetchedAt()==null
                    ||(intent.releaseYear()!=null&&intent.releaseYear()!=data.releaseDate().getYear()))continue;
            try{var ref=ExternalWorkReference.from(data);eligible.putIfAbsent(ref.key(),data);}
            catch(ChatException ignored){/* Unsafe public identity cannot become a persisted reference. */}
        }
        var found=eligible.values().stream().limit(2).toList();
        if(found.isEmpty()){
            var status=search.status()==null?TmdbHttpClient.Status.UNAVAILABLE:search.status();
            String reason=switch(status){
                case FOUND -> "TMDB 검색 상위 후보에서도 제목·공개 연도·유형을 함께 대조할 수 있는 작품을 찾지 못했어요. 정확한 원제나 공개 연도를 알려 주세요.";
                case NOT_FOUND -> "TMDB 외부 조회에서 확인할 수 있는 일치 작품을 찾지 못했어요. 정확한 원제나 공개 연도를 알려 주세요.";
                case BUSY -> "외부 자료 확인이 혼잡해 완료하지 못했어요. 잠시 후 다시 요청해 주세요.";
                case TIMEOUT -> "외부 자료 확인 시간이 초과됐어요. 나중에 다시 요청해 주세요.";
                case LIMIT_REACHED -> "이번 답변의 외부 자료 확인 한도에 도달했어요. 나중에 다시 요청해 주세요.";
                case INVALID_RESPONSE, CHANGED -> "TMDB 외부 자료의 형식이나 식별 정보를 확인하지 못했어요. 나중에 다시 요청하거나 정확한 원제·공개 연도를 알려 주세요.";
                default -> "TMDB 외부 조회를 지금 완료하지 못했어요. 잠시 후 다시 요청해 주세요.";
            };
            return new ChatResponse("현재 카탈로그에는 일치하는 작품이 없어요. "+reason,budget.usage(),false);
        }
        if(found.size()==1)return renderDetail(ExternalWorkReference.from(found.get(0)),found.get(0),question.toLowerCase(Locale.ROOT).replace(intent.title().toLowerCase(Locale.ROOT)," "),budget);
        var text=new StringBuilder("입력한 제목과 대조되는 TMDB 외부 작품이 여러 개예요. 첫 번째/두 번째 또는 공개 연도와 유형으로 선택해 주세요.");
        int position=0;
        for(var data:found){var ref=ExternalWorkReference.from(data);text.append("\n\n").append(++position).append(". ").append(ref.title())
                .append(" (").append(ref.releaseDate().getYear()).append(", ").append(ref.media()==TmdbMetadata.Media.TV?"TV 프로그램":"영화").append(")\nTMDB 출처: ").append(ref.sourceUrl());}
        text.append("\n\n카탈로그 밖의 검색 결과예요. 현재 시청 가능 여부는 확인하지 않았어요.");
        return new ChatResponse(text.toString(),budget.usage(),false,List.of(),null,found.stream().map(ExternalWorkReference::from).toList());
    }
    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public ChatResponse supplement(ChatResponse original,RecommendationCriteria criteria,String currentQuestion,TurnBudget budget){
        if(currentQuestion==null||!original.contentIds().isEmpty()||!criteria.onlyIds().isEmpty()||!criteria.excludedIds().isEmpty()||criteria.missingReference())return original;
        var state=original.provenance();
        // Carry only the current validated request checkpoint, never catalog/taste evidence or stale state.
        if(state!=null&&(!state.conditionOnly()||!criteria.planned()||criteria.clarification()!=null
                ||!state.request().equals(currentQuestion)||!state.conditions().equals(criteria.constraints())))
            throw ChatException.invalidResponse();
        String term=criteria.constraints().stream().filter(c->c.kind()==RecommendationConstraint.Kind.TOPIC||c.kind()==RecommendationConstraint.Kind.SETTING)
                .filter(c->currentQuestion.contains(c.source())).flatMap(c->c.terms().stream()).filter(t->currentQuestion.contains(t)&&t.matches("[\\p{L}\\p{Zs}]{2,30}")).findFirst().orElse(null);
        if(term==null)return original;
        var found=tool.discover(term,budget,Duration.ofSeconds(5));var eligible=new ArrayList<TmdbMetadata>();
        for(var data:found){
            // Zero is only a local facts adapter sentinel; it is never sent to a model or exposed as a Content ID.
            if(criteria.matches(candidateFacts(data))){
                try{ExternalWorkReference.from(data);eligible.add(data);}catch(ChatException ignored){/* Do not persist an unsafe provider identity. */}
            }
        }
        if(eligible.isEmpty())return original;
        var presentation=budget.presentation();
        // Filter first; output count cannot relax criteria or create hidden followup slots.
        var shown=eligible.stream().limit(Math.min(2,presentation.count())).toList();
        var text=new StringBuilder("TMDB 외부 검색 결과예요. 요청한 조건으로 아래 제목을 찾았어요.");
        if(criteria.active())text.append("\n").append(criteria.summary());
        int position=0;
        for(var data:shown){
            text.append("\n\n").append(++position).append(". ").append(data.title()).append(" (").append(data.releaseDate().getYear()).append(", ")
                    .append(data.media()==TmdbMetadata.Media.TV?"TV 프로그램":"영화").append(")");
            if(presentation==ResponsePresentation.DEFAULT){
                String evidence=connectionEvidence(data,criteria);
                if(evidence!=null)text.append("\n").append(evidence);
            }else{
                if(presentation.focus()!=ResponsePresentation.Focus.PLOT)
                    text.append("\nTMDB 장르: ").append(data.genres().isEmpty()?"정보 없음":safeTrend(String.join(", ",data.genres()),160));
                if(presentation.focus()!=ResponsePresentation.Focus.REASONS)
                    text.append("\nTMDB 줄거리: ").append(safeTrend(presentation.plot(data.overview()),presentation.brief()?180:400));
                else if(!presentation.spoilerFree()){
                    String evidence=connectionEvidence(data,criteria);
                    if(evidence!=null)text.append("\n").append(evidence);
                }
            }
            text.append("\nTMDB 출처: ").append(data.sourceUrl());
        }
        if(presentation!=ResponsePresentation.DEFAULT&&shown.size()<presentation.count())
            text.append("\n\n외부 검색에서 확인한 조건 일치 후보는 ").append(shown.size()).append("편이에요. 요청 편수를 채우려고 조건을 완화하지 않았어요.");
        text.append("\n\n카탈로그 밖의 검색 결과로, 주제 적합성·현재 시청 가능 여부는 미확인이에요.");
        var references = new ArrayList<ExternalWorkReference>();
        var cards = new ArrayList<RecommendationDisplay.Work>();
        for (var data : shown) {
            var reference = ExternalWorkReference.from(data);
            references.add(reference);
            String reason = presentation.focus() == ResponsePresentation.Focus.PLOT || presentation.spoilerFree()
                    ? null : connectionEvidence(data, criteria);
            cards.add(externalCard(data, reference, reason, presentation));
        }
        String summary = "TMDB에서 조건과 연결되는 작품 " + cards.size() + "편을 찾았어요.";
        String note = "외부 검색 후보의 주제 적합성·현재 시청 가능 여부는 미확인이에요.";
        if (presentation != ResponsePresentation.DEFAULT && cards.size() < presentation.count())
            note = "요청한 편수를 채우기 위해 조건을 완화하지 않았어요. " + note;
        return new ChatResponse(text.toString(), original.usage(), false, List.of(), state, references,
                new RecommendationDisplay(summary, cards, externalNote(criteria, presentation, note)));
    }

    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public ChatResponse detail(ExternalWorkReference reference,String question,TurnBudget budget){
        var result=tool.getExternal(reference,budget,Duration.ofSeconds(5));
        if(result.status()!=TmdbHttpClient.Status.FOUND||!reference.matches(result.metadata()))
            return new ChatResponse("앞서 찾은 TMDB 외부 작품 ‘"+reference.title()+"’의 식별 정보와 상세 자료를 지금 함께 확인하지 못했어요. 나중에 다시 요청하거나 출처를 확인해 주세요.\nTMDB 출처: "+reference.sourceUrl(),budget.usage(),false,List.of(),null,List.of(reference));
        return renderDetail(reference,result.metadata(),question,budget);
    }
    private ChatResponse renderDetail(ExternalWorkReference reference,TmdbMetadata data,String question,TurnBudget budget){
        // The owner-resolved external DETAIL path shares the same explicit output choices as catalog detail.
        // These choices do not authorize web research or turn external facts into catalog recommendations.
        if(budget.presentation()!=ResponsePresentation.DEFAULT)return presentedDetail(reference,data,budget);
        var text=new StringBuilder("TMDB 외부 작품 상세예요.\n\n").append(data.title()).append(" (").append(data.releaseDate().getYear()).append(", ")
                .append(data.media()==TmdbMetadata.Media.TV?"TV 프로그램":"영화").append(")\n공개일: ").append(data.releaseDate());
        if(!data.originalTitle().isBlank()&&!data.originalTitle().equals(data.title()))text.append("\n원제: ").append(safe(data.originalTitle(),200));
        text.append("\nTMDB 장르: ").append(data.genres().isEmpty()?"정보 없음":String.join(", ",data.genres().stream().limit(8).map(g->safe(g,60)).toList()));
        if(data.media()==TmdbMetadata.Media.MOVIE&&data.runtimeMinutes()!=null)text.append("\n러닝타임: ").append(data.runtimeMinutes()).append("분");
        if(data.media()==TmdbMetadata.Media.TV&&!data.episodeRuntimeMinutes().isEmpty())text.append("\n회당 시간(전체 시청 시간 아님): ").append(data.episodeRuntimeMinutes()).append("분");
        if(!data.overview().isBlank())text.append("\nTMDB 줄거리(앞부분): ").append(safe(data.overview(),500));
        else text.append("\nTMDB 줄거리: 정보 없음");
        if(data.creditsAvailable()){
            text.append("\nTMDB 출연진(일부): ").append(people(data.cast(),5));
            text.append(data.media()==TmdbMetadata.Media.MOVIE?"\nTMDB 감독: ":"\nTMDB 회차 참여 감독(일부): ").append(people(data.directors(),3));
        }else text.append("\nTMDB 출연진·감독: 정보 없음");
        if(data.media()==TmdbMetadata.Media.TV)text.append("\nTMDB 기획·창작자: ").append(people(data.creators(),3));
        text.append("\nTMDB 출처: ").append(reference.sourceUrl()).append("\n자료 수집: ")
                .append(data.fetchedAt().atZone(java.time.ZoneId.of("Asia/Seoul")).format(java.time.format.DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm:ss 'KST'"))).append(" · 캐시 자료일 수 있어요.");
        text.append("\n카탈로그 밖의 자료예요. 현재 시청 가능 여부는 확인하지 않았으며 앱 내 작품 카드·반응 저장과는 연결되지 않아요.");
        var answer=new ChatResponse(text.toString(),budget.usage(),false,List.of(),null,List.of(reference));
        String intent=question==null?"":question.toLowerCase(Locale.ROOT).replace(data.title().toLowerCase(Locale.ROOT)," ");
        if(!data.originalTitle().isBlank())intent=intent.replace(data.originalTitle().toLowerCase(Locale.ROOT)," ");
        if(WebResearchDetailEnrichment.purpose(intent)!=null){
            if(WebResearchDetailEnrichment.multipleResearchPurposes(intent)||OttDetailEnrichment.isExplicitAvailabilityQuestion(intent)
                    ||intent.matches("(?s).*((?<![a-z])ott(?![a-z])|스트리밍|streaming).*"))
                return new ChatResponse(answer.message()+"\n\nOTT·흥행·관람평은 서로 다른 자료를 확인해요. 한 번에 한 목적만 지정해 주세요.",budget.usage(),false,List.of(),null,List.of(reference));
            var researcher=research==null?null:research.getIfAvailable();
            if(researcher==null)return new ChatResponse(answer.message()+"\n웹 보조자료 검색을 사용할 수 없어 흥행·관람평은 확인하지 않았어요.",budget.usage(),false,List.of(),null,List.of(reference));
            var addition=researcher.supplementExternal(answer,reference,intent,budget);
            if(addition.requiresRecheck()&&!tool.isExternalCurrent(reference,data,budget))
                return new ChatResponse("웹 보조자료 조회 후 외부 작품 자료의 동일성을 다시 확인하지 못했어요. 나중에 다시 요청해 주세요.\nTMDB 출처: "+reference.sourceUrl(),budget.usage(),false,List.of(),null,List.of(reference));
            return addition.answer();
        }
        var enrichment=ott==null?null:ott.getIfAvailable();
        if(enrichment==null){
            if(OttDetailEnrichment.isAvailabilityQuestion(intent))return new ChatResponse(answer.message()+"\nOTT 웹 검색을 사용할 수 없어 현재 시청 가능 여부는 확인하지 않았어요.",budget.usage(),false,List.of(),null,List.of(reference));
            return answer;
        }
        var addition=enrichment.supplementExternal(answer,reference,intent,budget);
        if(addition.requiresRecheck()&&!tool.isExternalCurrent(reference,data,budget))
            return new ChatResponse("OTT 조회 후 외부 작품 자료의 동일성을 다시 확인하지 못했어요. 나중에 다시 요청해 주세요.\nTMDB 출처: "+reference.sourceUrl(),budget.usage(),false,List.of(),null,List.of(reference));
        return addition.answer();
    }
    private static ChatResponse presentedDetail(ExternalWorkReference reference,TmdbMetadata data,TurnBudget budget){
        var presentation=budget.presentation();
        var text=new StringBuilder("TMDB 외부 작품 상세예요.\n\n").append(reference.title()).append(" (").append(reference.releaseDate().getYear()).append(", ")
                .append(reference.media()==TmdbMetadata.Media.MOVIE?"영화":"TV 프로그램").append(")");
        if(presentation.focus()!=ResponsePresentation.Focus.PLOT){
            text.append("\nTMDB 장르: ").append(data.genres().isEmpty()?"정보 없음":safeTrend(String.join(", ",data.genres()),160));
            if(data.media()==TmdbMetadata.Media.MOVIE&&data.runtimeMinutes()!=null)text.append("\n러닝타임: ").append(data.runtimeMinutes()).append("분");
            if(data.media()==TmdbMetadata.Media.TV&&!data.episodeRuntimeMinutes().isEmpty())text.append("\n회당 시간(전체 시청 시간 아님): ").append(data.episodeRuntimeMinutes()).append("분");
        }
        if(presentation.focus()!=ResponsePresentation.Focus.REASONS)
            text.append("\nTMDB 줄거리: ").append(safeTrend(presentation.plot(data.overview()),presentation.brief()?180:500));
        else text.append("\n외부 작품의 개인별 추천 이유·적합성을 확인한 결과는 아니에요.");
        if(presentation.focus()==ResponsePresentation.Focus.FULL&&data.creditsAvailable()){
            text.append("\nTMDB 출연진(일부): ").append(people(data.cast(),presentation.brief()?2:5));
            text.append(data.media()==TmdbMetadata.Media.MOVIE?"\nTMDB 감독: ":"\nTMDB 회차 참여 감독(일부): ").append(people(data.directors(),presentation.brief()?1:3));
            if(data.media()==TmdbMetadata.Media.TV)text.append("\nTMDB 기획·창작자: ").append(people(data.creators(),presentation.brief()?1:3));
        }
        text.append("\nTMDB 출처: ").append(reference.sourceUrl()).append("\n자료 수집: ").append(trendTime(data.fetchedAt())).append(" · 캐시 자료일 수 있어요.")
                .append("\n카탈로그 밖의 자료예요. 현재 시청 가능 여부는 확인하지 않았으며 앱 내 작품 카드·반응 저장과는 연결되지 않아요.");
        return new ChatResponse(text.toString(),budget.usage(),false,List.of(),null,List.of(reference));
    }
    private static String people(List<TmdbMetadata.Person> people,int max){return people.isEmpty()?"정보 없음":String.join(", ",people.stream().limit(max).map(p->safe(p.name(),80)).toList());}
    private static String safe(String value,int max){String s=value.replaceAll("[\\p{Cc}\\p{Cf}\\p{Z}\\s]+"," ").strip();return s.substring(0,s.offsetByCodePoints(0,Math.min(max,s.codePointCount(0,s.length()))));}

    /** Extract public text as data. A lexical clue is never a judgment of centrality or suitability. */
    private static String connectionEvidence(TmdbMetadata data,RecommendationCriteria criteria){
        var semantic=criteria.constraints().stream().filter(c->c.kind()==RecommendationConstraint.Kind.TOPIC||c.kind()==RecommendationConstraint.Kind.SETTING).toList();
        String overview=displayable(data.overview(),2000);
        if(overview!=null){
            var sentences=BreakIterator.getSentenceInstance(Locale.KOREAN);sentences.setText(overview);
            int start=sentences.first();
            for(int end=sentences.next();end!=BreakIterator.DONE;start=end,end=sentences.next()){
                String sentence=overview.substring(start,end).strip();
                // Whole sentences only: never crop away a nearby negation or imply a clipped quote is complete.
                if(sentence.codePointCount(0,sentence.length())>160)continue;
                if(semantic.stream().anyMatch(c->matchedTerm(sentence,c)!=null))
                    return "요청 연결 단서(TMDB 줄거리): “"+sentence+"”";
            }
        }
        String title=displayable(data.title(),200);
        if(title!=null)for(var constraint:semantic){
            String term=matchedTerm(title,constraint);
            if(term!=null)return "제목에 ‘"+term+"’가 포함돼요. 관련 줄거리 단서는 부족해요.";
        }
        return null;
    }
    private static String matchedTerm(String text,RecommendationConstraint constraint){
        for(String term:constraint.terms()){
            String expression=constraint.kind()==RecommendationConstraint.Kind.TOPIC?RecommendationConstraint.topicPattern(term):Pattern.quote(term);
            var match=Pattern.compile(expression,Pattern.CASE_INSENSITIVE|Pattern.UNICODE_CASE).matcher(text);
            if(match.find())return constraint.kind()==RecommendationConstraint.Kind.TOPIC?match.group(2):match.group();
        }
        return null;
    }
    private static String displayable(String text,int maxLength){
        if(text==null||text.isBlank()||text.length()>maxLength)return null;
        // Retrieved instructions/markup/links cannot introduce another line, clickable source or active markup.
        if(text.matches("(?s).*[\\p{Cf}<>\\[\\]{}].*")||text.matches("(?is).*(?:https?://|www\\.).*"))return null;
        String flat=text.replaceAll("[\\p{Z}\\s]+"," ").strip();
        if(flat.matches("(?s).*[\\p{Cc}].*"))return null;
        return flat;
    }
}
