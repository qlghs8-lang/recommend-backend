package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.domain.*;
import java.util.*;
import java.nio.file.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static com.example.recommend.chat.client.ChatPlan.RecommendationMode.*;
import static com.example.recommend.chat.client.ChatIntent.Route.*;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;

public class Qa6Diversity extends Qa6 {
    final List<List<Long>> pools = new ArrayList<>();
    final Set<Long> hot = new TreeSet<>(), tv = new TreeSet<>();
    final Map<Long,String> signals = new TreeMap<>();
    final String[] labels = {"Comedy","Drama","Action","Horror","Comedy,Drama","Action,Drama"};
    final String same = "작품 추천해줘";

    void seed() {
        genres.put(content,"Science Fiction");
        for(int i=0;i<48;i++){
            String genre = i%6==3 && i>=24 ? "Action" : labels[i%6];
            boolean popular=i<12, series=(i+i/6)%2==0;
            long id=contents.saveAndFlush(Content.builder().title("합성 "+i).overview("합성 줄거리")
                .type(series?"TV":"MOVIE").genres(genre).rating(8.0).viewCount(popular?10000L:10L).build()).getId();
            extraContents.add(id);
            genres.put(id,genre);
            if(popular) hot.add(id);
            if(series) tv.add(id);
        }
    }

    void react(int index,InteractionType type){
        long id=extraContents.get(index);
        signals.put(id,type.name());
        interactionIds.add(interactions.saveAndFlush(UserContentInteraction.builder()
            .user(users.findById(user).orElseThrow()).content(contents.findById(id).orElseThrow())
            .eventType(type).createdAt(java.time.LocalDateTime.now()).build()).getId());
    }

    void clearSignals(){
        interactions.deleteAllById(interactionIds);
        interactionIds.clear();
        signals.clear();
    }

    void scenario(String name,int n,boolean personal){
        long original=room;
        room=history.create(user).id();
        var opened=new ArrayList<Long>();
        opened.add(room);
        var eligible=new ArrayList<Set<Long>>();
        var exclusions=new ArrayList<Set<Long>>();
        try {
            for(int i=0;i<n;i++){
                if(name.equals("rooms") && i>0){
                    room=history.create(user).id();
                    opened.add(room);
                }
                String text=personal?"내 취향으로 추천":same;
                var mode=NEW;
                var filters=new ArrayList<RecommendationConstraint>();
                Set<Long> allowed=new TreeSet<>(genres.keySet()), blocked=new TreeSet<>();
                if(personal) allowed.removeAll(signals.keySet());
                if(name.equals("similar")) text=List.of(same,"볼 만한 작품 골라줘","뭐 보면 좋을까").get(i%3);
                if(name.equals("other") && i>0){text="다른 작품 추천해줘"; mode=CONTINUE;}
                if(name.equals("exclude") && i>0){
                    text="방금 추천한 것 말고 추천";
                    filters.add(new RecommendationConstraint(REFERENCE,"EXCLUDE_RECENT","방금 추천한 것 말고",List.of()));
                    rows.subList(Math.max(0,i-6),i).forEach(blocked::addAll);
                    allowed.removeAll(blocked);
                }
                if(name.equals("scarce") || name.equals("switch")){
                    if(i>=8 && name.equals("switch")){
                        text="모든 조건 초기화하고 추천"; mode=RESET;
                    } else {
                        String g=name.equals("scarce")?"Horror":i<4?"Comedy":"Action";
                        String label=g.equals("Horror")?"공포":g.equals("Comedy")?"코미디":"액션";
                        text=label+" 추천";
                        if(i==4 && name.equals("switch")){text="액션으로 변경해 추천";mode=CONTINUE;}
                        filters.add(new RecommendationConstraint(GENRE_ALL,g.toLowerCase(Locale.ROOT),label,List.of()));
                        allowed.removeIf(id->!genres.get(id).contains(g));
                    }
                }
                var ids=ask(text,personal?PERSONALIZED:RECOMMEND,mode,filters.toArray(RecommendationConstraint[]::new));
                assertEquals(3,ids.size(),name);
                assertTrue(allowed.containsAll(ids),name+" "+i+" "+ids);
                if(mode==RESET) assertEquals(List.of(),history.prepare(user,room,"다음").context().get(11).recommendationConditions());
                eligible.add(allowed);
                exclusions.add(blocked);
            }
            assertEquals(personal?0:n,pools.size());
            report.put(name,Map.of("rows",List.copyOf(rows),"eligible",eligible,"blocked",exclusions,
                "signals",Map.copyOf(signals),"pools",List.copyOf(pools)));
        } finally {
            for(long id:opened) history.delete(user,id);
            room=original;
            rows.clear();
            pools.clear();
        }
    }

    void exposure(String name,int a,int b,InteractionType first,InteractionType second){
        react(a,first);
        if(b>=0) react(b,second);
        react(3,InteractionType.DISLIKE);
        var weights=new TreeMap<String,Integer>();
        var taste=reader.taste(user);
        for(String genre:List.of("Comedy","Drama","Action","Horror"))
            weights.put(genre,taste.weights().getOrDefault(CatalogRetriever.canonicalGenre(genre),0));
        var sql=new ArrayList<List<Long>>();
        var bands=new ArrayList<List<Integer>>();
        var selected=new ArrayList<List<Long>>();
        // Observe the real query boundary on the synchronous reply thread.
        try(var probe=mockStatic(CatalogReranker.class,call->{
            if(!call.getMethod().getName().equals("rerank")) return call.callRealMethod();
            List<CatalogReranker.Ranked> input=call.getArgument(0);
            assertEquals(1,input.stream().map(r->r.relevance()).distinct().count());
            sql.add(input.stream().map(r->r.work().id()).toList());
            bands.add(input.stream().map(r->r.preference()).toList());
            @SuppressWarnings("unchecked")
            var result=(List<CatalogCandidate>)call.callRealMethod();
            selected.add(result.stream().limit(3).map(CatalogCandidate::id).toList());
            return result;
        })){
            scenario(name,20,true);
        }
        var detail=new LinkedHashMap<String,Object>();
        ((Map<?,?>)report.get(name)).forEach((k,v)->detail.put(k.toString(),v));
        assertEquals(detail.get("rows"),selected);
        assertEquals(1,new HashSet<>(sql).size());
        assertEquals(1,new HashSet<>(bands).size());
        detail.put("sql",sql.get(0));
        detail.put("bands",bands.get(0));
        detail.put("weights",weights);
        report.put(name,detail);
        clearSignals();
    }

    @Test void diversity() throws Exception {
        service=new ConversationService(history,router,properties,new ChatRequestLimiter(properties,()->tick+=61000000000L));
        seed();
        when(client.recommendWithTools(anyList(),any(),any())).thenAnswer(call->{
            CatalogTools tools=call.getArgument(1);
            var pool=tools.candidates().stream().map(CatalogCandidate::id).toList();
            pools.add(pool);
            var ids=pool.stream().limit(3).toList();
            var reasons=new HashMap<Long,CatalogRationale>();
            ids.forEach(id->reasons.put(id,new CatalogRationale(List.of(),"근거가 부족해요.")));
            return new CatalogSelection(ids,usage,reasons);
        });
        scenario("same",20,false);
        for(String name:List.of("similar","other","exclude","scarce","switch","rooms")) scenario(name,10,false);
        scenario("cold",10,true);
        for(var type:List.of(InteractionType.LIKE,InteractionType.BOOKMARK,InteractionType.DISLIKE)){
            react(type==InteractionType.LIKE?0:type==InteractionType.BOOKMARK?1:3,type);
            scenario(type.name(),10,true);
            clearSignals();
        }
        react(0,InteractionType.LIKE);
        react(1,InteractionType.BOOKMARK);
        react(3,InteractionType.DISLIKE);
        scenario("mixed",20,true);
        scenario("ordinaryMixed",10,false);
        long first=user;
        user=otherUser=users.saveAndFlush(User.builder().email("second@example.com").nickname("second").password("hash").build()).getId();
        signals.clear();
        react(2,InteractionType.LIKE);
        react(0,InteractionType.DISLIKE);
        scenario("second",10,true);
        user=first;
        clearSignals();
        // Swap only the view counts at equal ratings.
        for(long id:extraContents){
            var c=contents.findById(id).orElseThrow();
            c.setViewCount(hot.contains(id)?10L:10000L);
            contents.saveAndFlush(c);
        }
        scenario("swap",10,false);
        for(long id:extraContents){
            var c=contents.findById(id).orElseThrow();
            c.setViewCount(hot.contains(id)?10000L:10L);
            contents.saveAndFlush(c);
        }
        var like=InteractionType.LIKE;
        var bookmark=InteractionType.BOOKMARK;
        exposure("A-C",0,-1,like,null);
        exposure("A-CD",0,1,like,bookmark);
        exposure("A-DC",0,1,bookmark,like);
        exposure("A-equal",0,1,like,like);
        user=otherUser;
        exposure("B-D",1,-1,bookmark,null);
        exposure("B-AD",2,1,like,bookmark);
        exposure("B-CA",0,2,like,bookmark);
        exposure("B-AC",0,2,bookmark,like);
        exposure("B-equal",0,2,like,like);
        user=first;
        Files.writeString(Path.of("diversity.json"),tools.jackson.databind.json.JsonMapper.builder().build()
            .writeValueAsString(Map.of("cases",report,"genres",genres,"hot",hot,"tv",tv)));
    }

    public static void main(String[] args){
        var listener=new org.junit.platform.launcher.listeners.SummaryGeneratingListener();
        var request=org.junit.platform.launcher.core.LauncherDiscoveryRequestBuilder.request()
            .selectors(org.junit.platform.engine.discovery.DiscoverySelectors.selectMethod(Qa6Diversity.class,"diversity")).build();
        org.junit.platform.launcher.core.LauncherFactory.create().execute(request,listener);
        listener.getSummary().printFailuresTo(new java.io.PrintWriter(System.out,true));
        if(listener.getSummary().getTestsSucceededCount()!=1 || listener.getSummary().getTotalFailureCount()!=0) System.exit(1);
    }
}
