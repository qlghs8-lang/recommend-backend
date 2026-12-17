package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.domain.*;
import java.util.*;
import java.nio.file.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static com.example.recommend.chat.client.ChatPlan.RecommendationMode.*;
import static com.example.recommend.chat.client.ChatIntent.Route.*;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;

/** Only the named probe runs. Inherit the isolated H2 fixture and its cleanup. */
public class Qa6 extends GroundedConversationTest {
    @Autowired ChatRouter router;
    @Autowired AiProperties properties;
    @Autowired ChatInteractionReader reader;
    final Map<Long,String> genres = new LinkedHashMap<>();
    final Map<String,Object> report = new LinkedHashMap<>();
    final List<List<Long>> rows = new ArrayList<>();
    long tick;

    long work(String genre) {
        long id = contents.saveAndFlush(Content.builder().title("합성 "+extraContents.size())
                .type("MOVIE").genres(genre).runtimeMinutes(90).overview("합성 줄거리").build()).getId();
        extraContents.add(id);
        genres.put(id,genre);
        return id;
    }

    List<Long> ask(String text, ChatIntent.Route route, ChatPlan.RecommendationMode mode,
                   RecommendationConstraint... filters) {
        var plan = new ChatPlan(List.of(new ChatIntent(route,ChatIntent.Media.ANY)),false,List.of(filters),null,mode);
        doReturn(plan).when(client).classify(anyList(),any());
        var turn = service.reply(user,room,text);
        var ids = turn.messages().get(1).contents().stream().map(c -> c.id()).toList();
        assertFalse(ids.isEmpty(),text);
        assertEquals(ids.size(),new HashSet<>(ids).size());
        rows.add(ids);
        return ids;
    }

    void metrics(String key) {
        Set<Long> seen = new HashSet<>();
        int repeat=0,total=0,previous=0,positive=0,negative=0;
        List<Long> last=List.of();
        Set<String> distinct=new TreeSet<>();
        for(var row:rows) {
            for(long id:row) {
                total++;
                if(!seen.add(id)) repeat++;
                if(last.contains(id)) previous++;
                String g=genres.get(id);
                distinct.add(g);
                if(g.equals("Comedy") || g.equals("Drama")) positive++;
                if(g.equals("Horror")) negative++;
            }
            last=row;
        }
        report.put(key,Map.of("cards",total,"repeat",repeat,"previous",previous,"unique",seen.size(),
                "genres",distinct,"comedyOrDrama",positive,"horror",negative,"ids",List.copyOf(rows)));
        rows.clear();
    }

    @Test void probe() throws Exception {
        // Advance only the limiter's test clock between requests.
        service=new ConversationService(history,router,properties,new ChatRequestLimiter(properties,()->tick+=61000000000L));
        genres.put(content,"Science Fiction");
        for(int i=0;i<6;i++) for(String genre:List.of("Horror","Action","Drama","Comedy")) work(genre);
        when(client.recommendWithTools(anyList(),any(),any())).thenAnswer(call -> {
            CatalogTools tools=call.getArgument(1);
            var ids=tools.candidates().stream().limit(3).map(CatalogCandidate::id).toList();
            var reasons=new HashMap<Long,CatalogRationale>();
            ids.forEach(id->reasons.put(id,new CatalogRationale(List.of(),"근거가 부족해요.")));
            return new CatalogSelection(ids,usage,reasons);
        });
        for(int i=0;i<24;i++) {
            boolean change=i==12;
            String g=i<12?"Comedy":"Drama", label=i<12?"코미디":"드라마";
            var filter=new RecommendationConstraint(GENRE_ALL,g.toLowerCase(Locale.ROOT),label,List.of());
            var ids=ask(i==0?"코미디 추천":change?"드라마로 변경해 추천":"같은 조건으로 더 추천",
                    RECOMMEND,i==0?NEW:CONTINUE,filter);
            assertTrue(ids.stream().allMatch(id->g.equals(genres.get(id))));
        }
        metrics("filtered");
        var ctx=history.prepare(user,room,"다음").context();
        assertEquals(13,ctx.size());
        assertFalse(ctx.stream().anyMatch(m->m.text().equals("드라마로 변경해 추천")));
        assertTrue(ctx.get(11).recommendationConditions().stream().anyMatch(c->c.kind()==GENRE_ALL));
        var reset=ask("모든 조건 초기화하고 추천",RECOMMEND,RESET);
        assertEquals(List.of(),history.prepare(user,room,"다음").context().get(11).recommendationConditions());
        var excluded=ask("방금 추천한 것 말고 추천",RECOMMEND,NEW,
                new RecommendationConstraint(REFERENCE,"EXCLUDE_RECENT","방금 추천한 것 말고",List.of()));
        assertTrue(Collections.disjoint(reset,excluded));
        metrics("resetAndExclude");
        for(int i=0;i<6;i++) {
            String q="질".repeat(2000);
            history.complete(user,room,history.prepare(user,room,q),q,
                    new ChatResponse("답".repeat(2001),usage,true,List.of(content)));
        }
        var cut=history.prepare(user,room,"두".repeat(2000)).context();
        report.put("retainedPairs",(cut.size()-1)/2);
        assertEquals(9,cut.size());
        for(int i=1;i<8;i+=2) assertEquals(ChatHistoryStore.OMITTED_ANSWER,cut.get(i).text());
        doReturn(ChatPlan.single(new ChatIntent(DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null)))
                .when(client).classify(anyList(),any());
        assertEquals(content,service.reply(user,room,"첫 번째 작품 줄거리").messages().get(1).contents().get(0).id());
        assertEquals(2001,history.history(user,room,null).messages().get(37).text().length());
        long like=work("Comedy"), bookmark=work("Drama"), dislike=work("Horror");
        for(int i=0;i<4;i++) ask("내 취향으로 추천",PERSONALIZED,NEW);
        metrics("cold");
        Set<Long> reacted=new HashSet<>();
        for(var type:List.of(InteractionType.LIKE,InteractionType.BOOKMARK,InteractionType.DISLIKE)) {
            long id=type==InteractionType.LIKE?like:type==InteractionType.BOOKMARK?bookmark:dislike;
            reacted.add(id);
            interactionIds.add(interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow())
                .content(contents.findById(id).orElseThrow()).eventType(type).createdAt(java.time.LocalDateTime.now()).build()).getId());
        }
        report.put("weights",reader.taste(user).weights());
        assertEquals(Set.of(3,2,-3),new HashSet<>(reader.taste(user).weights().values()));
        for(int i=0;i<12;i++) {
            var ids=ask("내 취향으로 추천",PERSONALIZED,NEW);
            assertEquals(3,ids.size());
            assertTrue(Collections.disjoint(reacted,ids));
        }
        metrics("personal");
        // Compare isolated signals with equal room history and the same catalog.
        interactions.deleteAllById(interactionIds);
        interactionIds.clear();
        long original=room;
        for(var profile:List.of("NONE","LIKE","BOOKMARK","DISLIKE")) {
            room=history.create(user).id();
            try {
                long id=switch(profile) { case "LIKE" -> like; case "BOOKMARK" -> bookmark; default -> dislike; };
                if(!profile.equals("NONE")) {
                    interactionIds.add(interactions.saveAndFlush(UserContentInteraction.builder().user(users.findById(user).orElseThrow())
                        .content(contents.findById(id).orElseThrow()).eventType(InteractionType.valueOf(profile))
                        .createdAt(java.time.LocalDateTime.now()).build()).getId());
                }
                for(int i=0;i<4;i++) {
                    var ids=ask("내 취향으로 추천",PERSONALIZED,NEW);
                    assertEquals(3,ids.size());
                    if(!profile.equals("NONE")) assertFalse(ids.contains(id));
                }
                metrics(profile);
            } finally {
                history.delete(user,room);
                room=original;
                interactions.deleteAllById(interactionIds);
                interactionIds.clear();
            }
        }
        report.put("catalog",genres);
        Files.writeString(Path.of("qa6.json"),tools.jackson.databind.json.JsonMapper.builder().build().writeValueAsString(report));
    }

    public static void main(String[] args) {
        var listener=new org.junit.platform.launcher.listeners.SummaryGeneratingListener();
        var request=org.junit.platform.launcher.core.LauncherDiscoveryRequestBuilder.request()
            .selectors(org.junit.platform.engine.discovery.DiscoverySelectors.selectMethod(Qa6.class,"probe")).build();
        org.junit.platform.launcher.core.LauncherFactory.create().execute(request,listener);
        listener.getSummary().printFailuresTo(new java.io.PrintWriter(System.out,true));
        if(listener.getSummary().getTestsSucceededCount()!=1 || listener.getSummary().getTotalFailureCount()!=0) System.exit(1);
    }
}
