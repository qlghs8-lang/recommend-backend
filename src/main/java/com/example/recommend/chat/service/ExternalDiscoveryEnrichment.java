package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.domain.ExternalWorkReference;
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
    private final ObjectProvider<OttDetailEnrichment> ott;
    private final ObjectProvider<WebResearchDetailEnrichment> research;
    @Autowired
    public ExternalDiscoveryEnrichment(TmdbCatalogTool tool,ObjectProvider<OttDetailEnrichment> ott,ObjectProvider<WebResearchDetailEnrichment> research){this.tool=tool;this.ott=ott;this.research=research;}
    public ExternalDiscoveryEnrichment(TmdbCatalogTool tool,ObjectProvider<OttDetailEnrichment> ott){this(tool,ott,null);}
    public ExternalDiscoveryEnrichment(TmdbCatalogTool tool){this(tool,null);}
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
            String reason=search.status()==TmdbHttpClient.Status.FOUND
                    ?"TMDB 검색 상위 후보에서도 제목·공개 연도·유형을 함께 대조할 수 있는 작품을 찾지 못했어요. 정확한 원제나 공개 연도를 알려 주세요."
                    :"TMDB 외부 조회를 지금 완료하지 못했어요. 잠시 후 다시 요청해 주세요.";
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
        String term=criteria.constraints().stream().filter(c->c.kind()==RecommendationConstraint.Kind.TOPIC||c.kind()==RecommendationConstraint.Kind.SETTING)
                .filter(c->currentQuestion.contains(c.source())).flatMap(c->c.terms().stream()).filter(t->currentQuestion.contains(t)&&t.matches("[\\p{L}\\p{Zs}]{2,30}")).findFirst().orElse(null);
        if(term==null)return original;
        var found=tool.discover(term,budget,Duration.ofSeconds(5));var eligible=new ArrayList<TmdbMetadata>();
        for(var data:found){
            Integer episode=data.episodeRuntimeMinutes().stream().max(Integer::compareTo).orElse(null);
            // Zero is only a local facts adapter sentinel; it is never sent to a model or exposed as a Content ID.
            var facts=new CatalogCandidate(0,data.title(),data.media().name(),String.join(",",data.genres()),data.releaseDate().toString(),data.overview(),data.runtimeMinutes(),episode);
            if(criteria.matches(facts)){
                try{ExternalWorkReference.from(data);eligible.add(data);}catch(ChatException ignored){/* Do not persist an unsafe provider identity. */}
            }
        }
        if(eligible.isEmpty())return original;
        var text=new StringBuilder("TMDB 외부 검색 결과예요. 요청한 조건으로 아래 제목을 찾았어요.");
        if(criteria.active())text.append("\n").append(criteria.summary());
        int position=0;
        for(var data:eligible){
            text.append("\n\n").append(++position).append(". ").append(data.title()).append(" (").append(data.releaseDate().getYear()).append(", ")
                    .append(data.media()==TmdbMetadata.Media.TV?"TV 프로그램":"영화").append(")");
            String evidence=connectionEvidence(data,criteria);
            if(evidence!=null)text.append("\n").append(evidence);
            text.append("\nTMDB 출처: ").append(data.sourceUrl());
        }
        text.append("\n\n카탈로그 밖의 검색 결과로, 주제 적합성·현재 시청 가능 여부는 미확인이에요.");
        return new ChatResponse(text.toString(),original.usage(),false,List.of(),null,eligible.stream().map(ExternalWorkReference::from).toList());
    }

    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public ChatResponse detail(ExternalWorkReference reference,String question,TurnBudget budget){
        var result=tool.getExternal(reference,budget,Duration.ofSeconds(5));
        if(result.status()!=TmdbHttpClient.Status.FOUND||!reference.matches(result.metadata()))
            return new ChatResponse("앞서 찾은 TMDB 외부 작품 ‘"+reference.title()+"’의 식별 정보와 상세 자료를 지금 함께 확인하지 못했어요. 나중에 다시 요청하거나 출처를 확인해 주세요.\nTMDB 출처: "+reference.sourceUrl(),budget.usage(),false,List.of(),null,List.of(reference));
        return renderDetail(reference,result.metadata(),question,budget);
    }
    private ChatResponse renderDetail(ExternalWorkReference reference,TmdbMetadata data,String question,TurnBudget budget){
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
