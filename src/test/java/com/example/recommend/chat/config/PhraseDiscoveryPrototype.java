package com.example.recommend.chat.config;

import com.example.recommend.chat.client.CatalogCandidate;
import com.example.recommend.chat.client.RecommendationConstraint;
import com.example.recommend.chat.service.RecommendationCriteria;
import java.text.Normalizer;
import java.util.*;
import java.util.regex.Pattern;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;

/** Test-source-only discovery experiment. No bean, endpoint, model or database access. */
final class PhraseDiscoveryPrototype {
    static final int MAX_POOL=5000,MAX_RESULTS=12,MAX_GROUPS=8,MAX_PHRASES=4,MAX_PHRASE_TOKENS=8,MAX_TOKENS=32;
    enum Strategy { NORMALIZED_LITERAL, TOKEN_ANY, TOKEN_ALL }
    private static final Pattern WORD=Pattern.compile("[\\p{L}\\p{N}]+",Pattern.UNICODE_CHARACTER_CLASS);
    private static final List<String> PARTICLES=List.of("으로서","에게서","에서","에게","으로","처럼","부터","까지","보다","하고","이랑","로서","은","는","을","를","이","가","의","과","와","도","에","로");
    record Phrase(String normalized,List<String> tokens) { }
    record Group(String kind,String originalSource,List<Phrase> alternatives) { }
    record Query(String state,List<Group> groups,List<String> tokens) { }
    record Work(CatalogCandidate candidate,double rating,long views) {
        Work {
            Objects.requireNonNull(candidate);
            if(candidate.id()<=0||!Double.isFinite(rating)||views<0
                    ||candidate.title().codePointCount(0,candidate.title().length())>200
                    ||candidate.overview().codePointCount(0,candidate.overview().length())>400)
                throw new IllegalArgumentException("Bounded public snapshots required");
        }
    }
    record Signal(String field,String normalizedToken,String originalQuote) { }
    record Proposal(long id,boolean originalVisibleLiteralGateMatches,int phraseMatches,long idfScore,
                    int weightedTokenMatches,List<Signal> signals) { }
    record Result(String state,int structuralPool,int structuralRejected,int matchingBeforeCap,
                  boolean applicationEligible,String semanticQuality,List<Proposal> proposals) { }
    private record Indexed(Work work,String title,String overview) { }
    private record Ranked(Work work,Proposal proposal) { }

    static String normalized(String text) {
        String result=Normalizer.normalize(text,Normalizer.Form.NFKC).toLowerCase(Locale.ROOT).replaceAll("\\s+"," ").strip();
        if(result.codePointCount(0,result.length())>4096)throw new IllegalArgumentException("Normalized input bound exceeded");
        return result;
    }
    static List<String> tokens(String phrase) {
        var result=new LinkedHashSet<String>();var matcher=WORD.matcher(normalized(phrase));
        while(matcher.find()) {
            String token=matcher.group();
            // One grammatical suffix only; no dictionary, synonym or verb stemming.
            if(token.matches("[가-힣]+"))for(var suffix:PARTICLES) {
                if(token.endsWith(suffix)&&token.codePointCount(0,token.length()-suffix.length())>=2) {
                    token=token.substring(0,token.length()-suffix.length());break;
                }
            }
            if(token.codePointCount(0,token.length())>=2)result.add(token);
        }
        return List.copyOf(result);
    }
    static Query query(RecommendationCriteria original) {
        if(original.constraints().size()>MAX_GROUPS)return new Query("LIMIT_EXCEEDED",List.of(),List.of());
        var groups=new ArrayList<Group>();var all=new LinkedHashSet<String>();
        for(var c:original.constraints())if(c.kind()==TOPIC||c.kind()==SETTING) {
            var phrases=new ArrayList<Phrase>();
            if(c.terms().size()>MAX_PHRASES)return new Query("LIMIT_EXCEEDED",List.of(),List.of());
            for(var phrase:c.terms()) {
                var ts=tokens(phrase);
                if(ts.size()>MAX_PHRASE_TOKENS)return new Query("LIMIT_EXCEEDED",List.of(),List.of());
                all.addAll(ts);phrases.add(new Phrase(normalized(phrase),ts));
            }
            // Never silently drop an unsearchable required group.
            if(phrases.isEmpty()||phrases.stream().allMatch(p->p.tokens().isEmpty()))
                return new Query("NO_SEARCHABLE_TOKENS",List.of(),List.of());
            groups.add(new Group(c.kind().name(),c.source(),List.copyOf(phrases)));
        }
        if(all.size()>MAX_TOKENS)return new Query("LIMIT_EXCEEDED",List.of(),List.of());
        return new Query(groups.isEmpty()?"NO_REQUIRED_SEMANTIC_GROUPS":"READY",List.copyOf(groups),List.copyOf(all));
    }
    static RecommendationCriteria structural(RecommendationCriteria original) {
        return new RecommendationCriteria(original.constraints().stream().filter(c->c.kind()!=TOPIC&&c.kind()!=SETTING).toList(),
                original.onlyIds(),original.excludedIds(),original.missingReference());
    }
    static boolean startsAtWord(String text,String term) {
        for(int at=text.indexOf(term);at>=0;at=text.indexOf(term,at+1)) {
            if(at==0)return true;
            int preceding=text.codePointBefore(at);
            if(!Character.isLetterOrDigit(preceding)&&preceding!='_')return true;
        }
        return false;
    }
    private static boolean hit(Indexed work,String term) {return startsAtWord(work.title(),term)||startsAtWord(work.overview(),term);}
    private static Result empty(String state,int pool,int rejected) {
        return new Result(state,pool,rejected,0,false,"UNJUDGED",List.of());
    }
    static Result search(RecommendationCriteria original,List<Work> input,Strategy strategy) {
        Objects.requireNonNull(strategy);
        if(input.size()>MAX_POOL||input.stream().map(w->w.candidate().id()).distinct().count()!=input.size())
            throw new IllegalArgumentException("Pool bound or duplicate ID");
        var structural=structural(original);
        if(structural.clarification()!=null)return empty("STRUCTURAL_CLARIFICATION",0,input.size());
        var pool=input.stream().filter(w->structural.matches(w.candidate()))
                .map(w->new Indexed(w,normalized(w.candidate().title()),normalized(w.candidate().overview()))).toList();
        int rejected=input.size()-pool.size();var query=query(original);
        if(!query.state().equals("READY"))return empty(query.state(),pool.size(),rejected);
        var idf=new LinkedHashMap<String,Long>();
        for(var token:query.tokens()) {
            long df=pool.stream().filter(w->hit(w,token)).count();
            idf.put(token,Math.round((1+StrictMath.log((pool.size()+1.0)/(df+1.0)))*1_000_000));
        }
        var ranked=new ArrayList<Ranked>();
        for(var work:pool) {
            boolean matches=query.groups().stream().allMatch(g->g.alternatives().stream().anyMatch(p->switch(strategy) {
                case NORMALIZED_LITERAL -> hit(work,p.normalized());
                case TOKEN_ANY -> p.tokens().stream().anyMatch(t->hit(work,t));
                case TOKEN_ALL -> !p.tokens().isEmpty()&&p.tokens().stream().allMatch(t->hit(work,t));
            }));
            if(!matches)continue;
            int phrases=(int)query.groups().stream().flatMap(g->g.alternatives().stream()).filter(p->hit(work,p.normalized())).count();
            long score=0;int weighted=0;var signals=new ArrayList<Signal>();
            for(var token:query.tokens()) {
                boolean title=startsAtWord(work.title(),token),overview=startsAtWord(work.overview(),token);
                int weight=title?6:overview?1:0;weighted+=weight;score+=weight*idf.get(token);
                if(title)signals.add(new Signal("TITLE",token,work.work().candidate().title()));
                if(overview)signals.add(new Signal("OVERVIEW",token,work.work().candidate().overview()));
            }
            ranked.add(new Ranked(work.work(),new Proposal(work.work().candidate().id(),original.matches(work.work().candidate()),
                    phrases,score,weighted,List.copyOf(signals))));
        }
        Comparator<Ranked> order=(a,b)->0;
        for(var c:original.constraints())if(c.kind()==ORDER) {
            Comparator<Ranked> next=switch(c.value()) {
                case "NEWER" -> Comparator.comparing(r->r.work().candidate().releaseDate(),Comparator.reverseOrder());
                case "SHORTER_MOVIE" -> Comparator.comparing(r->r.work().candidate().runtimeMinutes(),Comparator.nullsLast(Comparator.naturalOrder()));
                case "SHORTER_EPISODE" -> Comparator.comparing(r->r.work().candidate().episodeRuntimeMinutes(),Comparator.nullsLast(Comparator.naturalOrder()));
                default -> throw new IllegalArgumentException("Unknown ordering");
            };
            order=order.thenComparing(next);
        }
        order=order.thenComparing(Comparator.comparingInt((Ranked r)->r.proposal().phraseMatches()).reversed())
                .thenComparing(Comparator.comparingLong((Ranked r)->r.proposal().idfScore()).reversed())
                .thenComparing(Comparator.comparingInt((Ranked r)->r.proposal().weightedTokenMatches()).reversed())
                .thenComparing(Comparator.comparingDouble((Ranked r)->r.work().rating()).reversed())
                .thenComparing(Comparator.comparingLong((Ranked r)->r.work().views()).reversed())
                .thenComparingLong(r->r.work().candidate().id());
        return new Result("DIAGNOSTIC_PROPOSALS_ONLY",pool.size(),rejected,ranked.size(),false,"UNJUDGED",
                ranked.stream().sorted(order).limit(MAX_RESULTS).map(Ranked::proposal).toList());
    }
}
