package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import java.text.Normalizer;
import java.util.*;
import java.util.regex.Pattern;

/** Bounded local MMR within equal SQL relevance/taste bands. No external facts, vectors or provider calls. */
final class CatalogReranker {
    private CatalogReranker(){}
    record Ranked(CatalogCandidate work,int relevance,int preference){}
    private record Features(Set<String> title,Set<String> genres,Set<String> plot){}
    private static final double LAMBDA=.75, RECENT_PENALTY=.25, RANK_STEP=.02;
    private static final Pattern WORD=Pattern.compile("[\\p{L}\\p{N}]+",Pattern.UNICODE_CHARACTER_CLASS);

    static List<CatalogCandidate> rerank(List<Ranked> input,List<AiMessage> context,RecommendationCriteria criteria){
        if(input.size()>CatalogRetriever.MAX_CANDIDATES||input.stream().anyMatch(r->r==null||r.work()==null||r.work().id()<1)
                ||input.stream().map(r->r.work().id()).distinct().count()!=input.size())throw ChatException.invalidResponse();
        var rows=input.stream().filter(r->criteria.matches(r.work())).toList();
        if(!criteria.onlyIds().isEmpty()||criteria.constraints().stream().anyMatch(c->c.kind()==RecommendationConstraint.Kind.ORDER))
            return rows.stream().map(Ranked::work).toList();
        var recent=new LinkedHashSet<Long>();
        var lastThree=new HashSet<Long>();
        var previous=new HashSet<Long>();
        // Only bounded, owner-loaded public slots; never IDs parsed from text, private lists or external references.
        for(int i=context.size()-2, turns=0;i>=0&&turns<6;i--){
            var message=context.get(i);if(message.role()!=AiMessage.Role.ASSISTANT)continue;turns++;
            message.contentIds().stream().limit(5).forEach(recent::add);
            if(turns==1)previous.addAll(recent);
            if(turns<=3)lastThree.addAll(recent);
        }
        var features=new HashMap<Long,Features>();
        rows.forEach(r->features.put(r.work().id(),new Features(tokens(r.work().title(),true,20),ChatTaste.genres(r.work().genres()),tokens(r.work().overview(),false,64))));
        var result=new ArrayList<CatalogCandidate>();
        for(int start=0;start<rows.size();){
            int end=start+1;var first=rows.get(start);
            while(end<rows.size()&&rows.get(end).relevance()==first.relevance()&&rows.get(end).preference()==first.preference())end++;
            var pending=new ArrayList<>(rows.subList(start,end));
            var rank=new HashMap<Long,Integer>();for(int i=0;i<pending.size();i++)rank.put(pending.get(i).work().id(),i);
            // Greedy MMR: lambda * relevance - (1-lambda) * maximum similarity to selected items.
            while(!pending.isEmpty()){
                // Defer repeats only inside this band. Both passes share the original ranks and MMR slate.
                boolean hasAlternative=pending.stream().anyMatch(r->!previous.contains(r.work().id()));
                Ranked best=null;double bestScore=Double.NEGATIVE_INFINITY;
                for(var row:pending){
                    if(hasAlternative&&previous.contains(row.work().id()))continue;
                    var work=row.work();
                    // Keep older exposures eligible for rotation when the six-turn window is saturated.
                    double penalty=recent.contains(work.id())?RECENT_PENALTY:0;
                    if(lastThree.contains(work.id()))penalty+=RECENT_PENALTY;
                    double relevance=1-RANK_STEP*rank.get(work.id())-penalty;
                    double redundancy=result.stream().mapToDouble(chosen->similarity(features.get(work.id()),features.get(chosen.id()))).max().orElse(0);
                    double score=LAMBDA*relevance-(1-LAMBDA)*redundancy;
                    // Stable original SQL order breaks exact ties. Never shuffle or create a new candidate.
                    if(score>bestScore){best=row;bestScore=score;}
                }
                result.add(best.work());pending.remove(best);
            }
            start=end;
        }
        return List.copyOf(result);
    }
    private static Set<String> tokens(String text,boolean title,int max){
        String normalized=Normalizer.normalize(text,Normalizer.Form.NFKC).toLowerCase(Locale.ROOT);
        var matcher=WORD.matcher(normalized);var tokens=new LinkedHashSet<String>();int scanned=0;
        while(matcher.find()&&scanned++<64&&tokens.size()<max){
            String word=matcher.group();
            if(title)word=word.replaceFirst("(?<=\\p{L})[0-9]+$","");
            if(word.length()>=2&&!word.matches("[0-9]+")&&!Set.of("the","and","of","to","이야기","작품").contains(word))tokens.add(word);
        }
        return Set.copyOf(tokens);
    }
    private static double similarity(Features a,Features b){
        // Missing descriptive metadata is not evidence of novelty.
        if(a.title().isEmpty()||b.title().isEmpty()||a.genres().isEmpty()&&a.plot().isEmpty()||b.genres().isEmpty()&&b.plot().isEmpty())return 1;
        return .6*jaccard(a.title(),b.title())+.2*jaccard(a.genres(),b.genres())+.2*jaccard(a.plot(),b.plot());
    }
    private static double jaccard(Set<String> a,Set<String> b){
        if(a.isEmpty()||b.isEmpty())return 0;var union=new HashSet<>(a);union.addAll(b);
        return (double)a.stream().filter(b::contains).count()/union.size();
    }
}
