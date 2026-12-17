package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.service.CatalogReranker.Ranked;
import com.example.recommend.domain.InteractionType;
import java.nio.file.*;
import java.util.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;
import static com.example.recommend.domain.InteractionType.*;

/** Offline only. Reuse P3 fixtures and observe actual H2 tuples before MMR. */
public class Qa6P4 extends Qa6Diversity {
    final boolean p5=Boolean.getBoolean("qa6.p5");
    @Autowired CatalogRetriever retriever;
    @Autowired jakarta.persistence.EntityManagerFactory factory;
    final Map<String,Object> experiments = new LinkedHashMap<>();
    final AiMessage question = new AiMessage(AiMessage.Role.USER,"내 취향으로 추천");
    final org.hibernate.stat.Statistics stats(){
        return factory.unwrap(org.hibernate.SessionFactory.class).getStatistics();
    }
    RecommendationConstraint genre(RecommendationConstraint.Kind kind,String g){
        return new RecommendationConstraint(kind,g.toLowerCase(Locale.ROOT),g,List.of());
    }
    List<Ranked> fetch(ChatTaste taste,List<RecommendationConstraint> filters,Set<Long> blocked){
        var criteria=new RecommendationCriteria(filters,Set.of(),blocked,false,ChatPlan.RecommendationMode.NEW);
        if(criteria.clarification()!=null) return List.of();
        var captured=new ArrayList<Ranked>();
        try(var probe=mockStatic(CatalogReranker.class,call->{
            if(!call.getMethod().getName().equals("rerank")) return call.callRealMethod();
            List<Ranked> input=call.getArgument(0);
            captured.addAll(input);
            return call.callRealMethod();
        })){
            retriever.retrievePersonalized(user,List.of(question),taste,criteria);
        }
        assertTrue(captured.stream().allMatch(r->r.relevance()==0 && criteria.matches(r.work())
            && !signals.containsKey(r.work().id())));
        return captured;
    }
    int score(Ranked r,ChatTaste taste){
        return ChatTaste.genres(r.work().genres()).stream().mapToInt(g->taste.weights().getOrDefault(g,0)).sum();
    }
    List<Long> ids(List<Ranked> items){return items.stream().map(r->r.work().id()).toList();}
    void compare(String name,List<RecommendationConstraint> filters,Set<Long> blocked){
        var taste=reader.taste(user);
        var weights=new TreeMap<String,Integer>();
        for(String g:List.of("Comedy","Action","Drama","Horror"))
            weights.put(g,taste.weights().getOrDefault(CatalogRetriever.canonicalGenre(g),0));
        var positive=weights.keySet().stream().filter(g->weights.get(g)>0).toList();
        int total=positive.stream().mapToInt(weights::get).sum();
        var order=Comparator.<Ranked>comparingInt(r->-score(r,taste))
            .thenComparing(r->!hot.contains(r.work().id())).thenComparing(r->r.work().id());
        var variants=new TreeMap<String,Object>();
        for(String policy:p5?List.of("A","B","C","D","D2"):List.of("A","B","C","D")){
            long start=stats().getPrepareStatementCount();
            var base=fetch(taste,filters,blocked);
            int read=base.size();
            var keep=new LinkedHashSet<Ranked>();
            var quotas=new TreeMap<String,Integer>();
            for(String g:positive) quotas.put(g,12*weights.get(g)/total);
            int spare=12-quotas.values().stream().mapToInt(Integer::intValue).sum();
            positive.stream().sorted(Comparator.comparingInt(g->-(12*weights.get(g)%total)))
                .limit(spare).forEach(g->quotas.merge(g,1,Integer::sum));
            if(!policy.equals("A") && positive.size()>1){
                // D protects existing representatives before replacing any tail items.
                if(policy.startsWith("D")) for(String g:positive)
                    base.stream().filter(r->genres.get(r.work().id()).contains(g)).findFirst().ifPresent(keep::add);
                for(String g:positive){
                    boolean patch=policy.startsWith("D");
                    if(patch && keep.stream().anyMatch(r->genres.get(r.work().id()).contains(g))) continue;
                    var extra=new ArrayList<>(filters);
                    extra.add(genre(GENRE_ALL,g));
                    if(!patch) for(String other:positive) if(!other.equals(g)) extra.add(genre(GENRE_EXCLUDE,other));
                    var pool=fetch(taste,extra,blocked);
                    read+=pool.size();
                    pool.stream().filter(r->score(r,taste)>0).limit(policy.equals("D2")?2:patch?1:policy.equals("B")?2:quotas.get(g))
                        .forEach(keep::add);
                }
            }
            long queries=stats().getPrepareStatementCount()-start;
            assertTrue(queries>=1 && queries<=1+positive.size());
            for(var r:base) if(keep.size()<12) keep.add(r);
            var input=keep.stream().sorted(order).toList();
            if(policy.equals("A")) assertEquals(ids(base),ids(input));
            assertEquals(base.size(),input.size());
            assertEquals(input.size(),new HashSet<>(ids(input)).size());
            var context=new ArrayList<AiMessage>();
            var shown=new ArrayList<List<Long>>();
            var criteria=new RecommendationCriteria(filters,Set.of(),blocked,false);
            for(int t=0;t<(p5?100:20);t++){
                context.add(question);
                var cards=CatalogReranker.rerank(input,context,criteria).stream().limit(3).map(CatalogCandidate::id).toList();
                assertEquals(name.equals("none") && p5 ? 0 : 3,cards.size());
                shown.add(cards);
                context.add(new AiMessage(AiMessage.Role.ASSISTANT,"추천",cards));
            }
            variants.put(policy,Map.of("sql",ids(input),"rows",shown,"queries",queries,"read",read,
                "bands",input.stream().map(Ranked::preference).toList()));
        }
        experiments.put(name,Map.of("weights",weights,"signals",Map.copyOf(signals),"blocked",blocked,"variants",variants));
        clearSignals();
    }
    @Override void exposure(String name,int a,int b,InteractionType first,InteractionType second){
        super.exposure(name,a,b,first,second);
        react(a,first);
        if(b>=0) react(b,second);
        react(3,DISLIKE);
        compare(name,List.of(),Set.of());
    }
    @Test void experiment() throws Exception {
        stats().setStatisticsEnabled(true);
        super.diversity();
        react(0,LIKE); react(1,BOOKMARK); react(2,LIKE); react(3,DISLIKE);
        compare("three",List.of(),Set.of());
        react(0,LIKE); react(3,BOOKMARK); react(2,DISLIKE);
        compare("few",List.of(),Set.of());
        react(0,LIKE); react(2,BOOKMARK); react(1,DISLIKE);
        compare("negative",List.of(),Set.of());
        react(0,LIKE); react(2,BOOKMARK); react(3,DISLIKE);
        compare("explicit",List.of(genre(GENRE_ALL,"Drama"),genre(GENRE_EXCLUDE,"Action")),Set.of(extraContents.get(4)));
        if(p5){
            react(0,LIKE); react(6,LIKE); react(12,LIKE); react(2,BOOKMARK); react(3,DISLIKE);
            compare("gap",List.of(),Set.of());
            // Comedy +6, Drama -3, Action +2. Mixed-sign Comedy/Drama remains eligible.
            react(0,LIKE); react(6,LIKE); react(1,DISLIKE); react(2,BOOKMARK);
            compare("signed",List.of(),Set.of());
            react(0,LIKE); react(2,BOOKMARK);
            compare("none",List.of(genre(GENRE_ALL,"Horror"),genre(GENRE_ALL,"Comedy")),Set.of());
        }
        Files.writeString(Path.of(p5?"p5-input.json":"p4.json"),tools.jackson.databind.json.JsonMapper.builder().build().writeValueAsString(experiments));
    }

    public static void main(String[] args){
        var listener=new org.junit.platform.launcher.listeners.SummaryGeneratingListener();
        var request=org.junit.platform.launcher.core.LauncherDiscoveryRequestBuilder.request()
            .selectors(org.junit.platform.engine.discovery.DiscoverySelectors.selectMethod(Qa6P4.class,"experiment")).build();
        org.junit.platform.launcher.core.LauncherFactory.create().execute(request,listener);
        listener.getSummary().printFailuresTo(new java.io.PrintWriter(System.out,true));
        if(listener.getSummary().getTestsSucceededCount()!=1 || listener.getSummary().getTotalFailureCount()!=0) System.exit(1);
    }
}
