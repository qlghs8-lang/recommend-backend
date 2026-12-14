package com.example.recommend.chat.service;

import com.example.recommend.chat.client.RecommendationConstraint;
import java.text.Normalizer;
import java.util.*;

/** Retrieval hints only. Never replaces conditions, quoted evidence, original questions or public IDs. */
record CatalogSearchQuery(List<List<String>> groups) {
    // The existing eight conditions x four terms bound, not an additional query/model-call budget.
    static final int MAX_TERMS=32;
    CatalogSearchQuery {
        groups=groups.stream().map(List::copyOf).toList();
        if(groups.size()>MAX_TERMS||groups.stream().anyMatch(List::isEmpty)
                ||groups.stream().flatMap(Collection::stream).distinct().count()>MAX_TERMS)throw new IllegalArgumentException("Unbounded catalog query");
    }
    static CatalogSearchQuery literal(Collection<String> terms){return new CatalogSearchQuery(terms.stream().map(List::of).toList());}

    static CatalogSearchQuery from(RecommendationCriteria criteria){
        var semantic=criteria.constraints().stream().filter(c->switch(c.kind()){
            case MOOD,SITUATION,SETTING,TOPIC->true;default->false;
        }).filter(c->!c.terms().isEmpty()).toList();
        var groups=new ArrayList<LinkedHashSet<String>>();var all=new LinkedHashSet<String>();
        // Retain every original hint before spending any space on optional alternatives.
        for(var c:semantic){var terms=new LinkedHashSet<>(c.terms());groups.add(terms);all.addAll(terms);}
        for(int i=0;i<semantic.size();i++){
            var constraint=semantic.get(i);
            // Required setting/topic terms and their evidence remain literal and unchanged.
            if(constraint.kind()!=RecommendationConstraint.Kind.MOOD&&constraint.kind()!=RecommendationConstraint.Kind.SITUATION)continue;
            for(String term:constraint.terms()){
                String normalized=Normalizer.normalize(term,Normalizer.Form.NFKC).toLowerCase(Locale.ROOT).strip().replaceAll("\\s+"," ");
                var alternatives=new LinkedHashSet<String>();alternatives.add(normalized);
                alternatives.addAll(CatalogRetriever.genreAliases(normalized));
                // Reuse the existing bounded Korean-particle/genre tokenizer only for single-word hints.
                // Splitting phrases could discard negation or turn a specific phrase into unrelated words.
                if(normalized.matches("[\\p{L}\\p{N}]+"))alternatives.addAll(CatalogRetriever.terms(normalized));
                for(String alternative:alternatives)if(alternative.length()>=2&&alternative.length()<=30
                        &&(all.contains(alternative)||all.size()<MAX_TERMS)){
                    groups.get(i).add(alternative);all.add(alternative);
                }
            }
        }
        // Synonyms are alternatives for one search need, not additional score votes.
        for(int i=0;i<groups.size();i++)for(int j=i+1;j<groups.size();){
            if(!Collections.disjoint(groups.get(i),groups.get(j))){groups.get(i).addAll(groups.remove(j));j=i+1;}else j++;
        }
        return new CatalogSearchQuery(groups.stream().map(g->List.copyOf(g)).toList());
    }
    List<String> terms(){return groups.stream().flatMap(Collection::stream).distinct().toList();}
    String text(){return String.join(" ",terms());}
}
