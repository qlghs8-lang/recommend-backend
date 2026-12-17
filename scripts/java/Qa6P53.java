package com.example.recommend.chat.service;

import com.example.recommend.chat.domain.*;
import com.example.recommend.chat.repository.ChatRoomRepository;
import com.example.recommend.chat.tmdb.TmdbMetadata;
import jakarta.persistence.EntityManager;
import java.nio.file.*;
import java.util.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.transaction.annotation.Transactional;
import tools.jackson.databind.json.JsonMapper;
import static org.junit.jupiter.api.Assertions.*;

/** Evaluation only. Replay immutable Python choices, verify the history available before each choice. */
public class Qa6P53 extends Qa6P4 {
    @Autowired EntityManager em;
    @Autowired ChatRoomRepository rooms;
    record Step(String query, Map<String,Integer> weights, List<Long> cards,
                List<Map<Long,List<String>>> expected) {}
    record Input(Map<Long,String> genres, Map<String,List<Step>> traces) {}
    static class Cost {
        public long owners, sql, rows, bytes, decoded, bases, excluded, failures;
        public long maxRows, maxBytes;
    }
    final Map<String,Object> results = new TreeMap<>();
    long statements(){return stats().getPrepareStatementCount();}

    List<Map<Long,List<String>>> read(long owner,long id,String kind,Cost cost){
        long before=statements();
        var owned=rooms.findByIdAndUserId(id,owner);
        cost.owners+=statements()-before;
        if(owned.isEmpty() || owned.get().getMessageCount()>=200) throw ChatException.notFound();
        boolean raw=kind.equals("public"), valid=kind.equals("valid");
        String fields=raw ? "m.contentReferences, m.id" :
            "m.contentReferences, m.recommendationProvenance, "+
            "case when substring(cast(m.text as String),1,:n)=:prefix or m.externalReferences is not null "+
            "or m.franchiseContext is not null then true else false end";
        String hql="select "+fields+" from ChatMessage m where m.room.id=:id and m.room.user.id=:owner "+
            "and m.role=:role "+(valid?"and m.recommendationProvenance is not null ":"")+"order by m.id desc";
        var q=em.createQuery(hql,Object[].class).setParameter("id",id).setParameter("owner",owner)
            .setParameter("role",ChatMessage.Role.ASSISTANT).setMaxResults(kind.equals("full")?99:30)
            .setHint("jakarta.persistence.query.timeout",2000);
        if(!raw) q.setParameter("n",ChatInteractionReader.LIST_PREFIX.length())
                   .setParameter("prefix",ChatInteractionReader.LIST_PREFIX);
        before=statements();
        List<Object[]> rows;
        try {
            if(kind.equals("fail")) em.createNativeQuery("select 1 / 0").getResultList();
            rows=q.getResultList();
        } catch(jakarta.persistence.PersistenceException failure){
            cost.failures++;
            return List.of(); // caller disables supplementation
        } finally {cost.sql+=statements()-before;}
        cost.rows+=rows.size();
        cost.maxRows=Math.max(cost.maxRows,rows.size());
        long bytes=0;
        var out=new ArrayList<Map<Long,List<String>>>();
        for(var row:rows){
            String refs=(String)row[0], encoded=raw?null:(String)row[1];
            if(refs!=null) bytes+=refs.getBytes(java.nio.charset.StandardCharsets.UTF_8).length;
            if(encoded!=null) bytes+=encoded.getBytes(java.nio.charset.StandardCharsets.UTF_8).length;
            Map<Long,List<String>> entry=new LinkedHashMap<>();
            if(raw){
                if(refs!=null) for(String token:refs.split(",")) entry.put(Long.valueOf(token),List.of());
            } else if(encoded!=null && Boolean.FALSE.equals(row[2])){
                cost.decoded++;
                try {
                    var p=RecommendationProvenance.decode(encoded);
                    cost.bases+=p.works().size();
                    if(Boolean.TRUE.equals(p.positiveHistory()) && !p.conditionOnly() &&
                        String.join(",",p.ids().stream().map(String::valueOf).toList()).equals(refs))
                        for(var b:p.works()) entry.put(b.contentId(),b.positiveGenres());
                } catch(ChatException invalid){ /* Unusable evidence. Never reconstruct it. */ }
            }
            if(!raw && entry.isEmpty()) cost.excluded++;
            if(!valid || !entry.isEmpty()) out.add(entry);
        }
        cost.bytes+=bytes;
        cost.maxBytes=Math.max(cost.maxBytes,bytes);
        return out;
    }

    void save(ChatRoom r,String question,ChatMessage answer){
        em.persist(new ChatMessage(r,ChatMessage.Role.USER,question));
        em.persist(answer);
        r.recordTurn(question);
        em.flush();
    }
    void replay(String key,List<Step> steps,Input input){
        var r=new ChatRoom(users.getReferenceById(user));
        em.persist(r);
        Cost cost=new Cost();
        int turn=0;
        for(var s:steps){
            if(!s.query.equals("skip")){
                var actual=read(user,r.getId(),s.query,cost);
                assertEquals(s.expected.size(),actual.size(),key);
                for(int j=0;j<actual.size();j++){
                    var expected=s.expected.get(j);
                    var row=actual.get(j);
                    assertEquals(new ArrayList<>(expected.keySet()),new ArrayList<>(row.keySet()),key);
                    if(!s.query.equals("public")) expected.forEach((i,gs)->assertEquals(
                        new TreeSet<>(gs.stream().map(CatalogRetriever::canonicalGenre).toList()),
                        new TreeSet<>(row.get(i)),key));
                }
            }
            var weights=new HashMap<String,Integer>();
            s.weights.forEach((g,w)->weights.put(CatalogRetriever.canonicalGenre(g),w));
            var taste=new ChatTaste(weights);
            var p=s.cards.isEmpty()?null:new RecommendationProvenance("추천",true,
                s.cards.stream().map(i->taste.basis(i,input.genres.get(i))).toList(),List.of());
            save(r,"추천",new ChatMessage(r,"답변",s.cards,p));
            if(Set.of(20,50,100).contains(++turn))
                results.put(key+"/"+turn,new long[]{cost.sql,cost.rows,cost.bytes,cost.bases,cost.excluded,cost.owners});
        }
        assertEquals(0,cost.failures);
        assertEquals(cost.sql,cost.owners);
        results.put(key,cost);
        em.clear();
    }

    void boundaries(){
        var r=rooms.findByIdAndUserId(room,user).orElseThrow();
        Cost denied=new Cost(), mixed=new Cost();
        assertThrows(ChatException.class,()->read(user+1,room,"valid",denied));
        assertThrows(ChatException.class,()->read(user,Long.MAX_VALUE,"valid",denied));
        assertEquals(0,denied.sql);
        assertTrue(read(user,room,"valid",mixed).isEmpty());
        var ids=List.of(content);
        var p=new RecommendationProvenance("q",true,List.of(new RecommendationProvenance.Basis(content,2,List.of("액션"))));
        save(r,"q",new ChatMessage(r,"legacy",ids));
        save(r,"q",new ChatMessage(r,"detail",ids,RecommendationProvenance.publicConditionState("q",List.of())));
        var control=new Cost();
        assertEquals(2,read(user,room,"public",control).stream().filter(m->m.containsKey(content)).count());
        results.put("publicOnly",control);
        save(r,"q",new ChatMessage(r,"conditions",List.of(),RecommendationProvenance.conditionState("q",List.of())));
        save(r,"q",new ChatMessage(r,ChatInteractionReader.LIST_PREFIX+"private",ids,p));
        save(r,"q",new ChatMessage(r,"external",List.of(),null,List.of(new ExternalWorkReference(
            TmdbMetadata.Media.MOVIE,10,"외부",java.time.LocalDate.of(2020,1,1)))));
        save(r,"q",new ChatMessage(r,"no taste",ids,new RecommendationProvenance("q",false,
            List.of(new RecommendationProvenance.Basis(content,0,List.of())))));
        save(r,"q",new ChatMessage(r,"general",ids,new RecommendationProvenance("q",null,
            List.of(new RecommendationProvenance.Basis(content,null,List.of())))));
        var bad=new ChatMessage(r,"bad",ids,p);
        save(r,"q",bad);
        em.createQuery("update ChatMessage m set m.contentReferences='99999' where m.id=:id")
            .setParameter("id",bad.getId()).executeUpdate();
        var broken=new ChatMessage(r,"broken",ids,p);
        save(r,"q",broken);
        em.createQuery("update ChatMessage m set m.recommendationProvenance='{' where m.id=:id")
            .setParameter("id",broken.getId()).executeUpdate();
        assertTrue(read(user,room,"valid",mixed).isEmpty());
        assertTrue(read(user,room,"full",mixed).stream().allMatch(Map::isEmpty));
        assertEquals(0,mixed.failures);
        // Four complete pairs fit in the real context budget.
        String question="q".repeat(2500);
        for(int i=0;i<6;i++) save(r,question,new ChatMessage(r,"answer",ids,
            new RecommendationProvenance(question,true,p.works())));
        var snapshot=history.prepare(user,room,"q");
        assertEquals(9,snapshot.context().size());
        assertEquals(4,snapshot.provenance().size());
        while(r.getMessageCount()<198) save(r,"q",new ChatMessage(r,"answer",List.of()));
        assertEquals(198,history.prepare(user,room,"q").messageCount());
        var full=new Cost();
        assertEquals(99,read(user,room,"full",full).size());
        save(r,"q",new ChatMessage(r,"answer",List.of()));
        assertThrows(ChatException.class,()->history.prepare(user,room,"q"));
        assertThrows(ChatException.class,()->read(user,room,"valid",denied));
        assertEquals(0,denied.sql);
        results.put("denied",denied);
        results.put("mixed",mixed);
        results.put("limit",full);
    }

    void saturation(){
        var r=new ChatRoom(users.getReferenceById(user));
        em.persist(r);
        long removed=work("Action");
        var past=new ChatTaste(Map.of(CatalogRetriever.canonicalGenre("Action"),2));
        var p=new RecommendationProvenance("q",true,List.of(past.basis(removed,"Action")));
        save(r,"q",new ChatMessage(r,"answer",List.of(removed),p));
        contents.deleteById(removed);
        em.flush();
        assertTrue(contents.findById(removed).isEmpty());
        var cost=new Cost();
        assertEquals(p.works().get(0).positiveGenres(),read(user,r.getId(),"valid",cost).get(0).get(removed));
        for(int i=0;i<30;i++) save(r,"q",new ChatMessage(r,"conditions",List.of(),
            RecommendationProvenance.conditionState("q",List.of())));
        assertTrue(read(user,r.getId(),"valid",cost).isEmpty());
        assertTrue(read(user,r.getId(),"full",cost).get(30).containsKey(removed));
        assertEquals(0,cost.failures);
        results.put("saturation",cost);
    }
    @Test @Transactional void probe() throws Exception {
        stats().setStatisticsEnabled(true);
        var json=JsonMapper.builder().build();
        var input=json.readValue(Files.readString(Path.of("trace.json")),Input.class);
        seed();
        assertEquals(input.genres,genres);
        input.traces.forEach((key,steps)->replay(key,steps,input));
        saturation();
        boundaries();
        var spare=new ChatRoom(users.getReferenceById(user));
        em.persist(spare);
        var failure=new Cost();
        assertTrue(read(user,spare.getId(),"fail",failure).isEmpty());
        assertEquals(1,failure.failures);
        results.put("failure",failure);
        Files.writeString(Path.of("history.json"),json.writeValueAsString(results));
    }

    public static void main(String[] args){
        var listener=new org.junit.platform.launcher.listeners.SummaryGeneratingListener();
        var request=org.junit.platform.launcher.core.LauncherDiscoveryRequestBuilder.request()
            .selectors(org.junit.platform.engine.discovery.DiscoverySelectors.selectMethod(Qa6P53.class,"probe")).build();
        org.junit.platform.launcher.core.LauncherFactory.create().execute(request,listener);
        listener.getSummary().printFailuresTo(new java.io.PrintWriter(System.out,true));
        if(listener.getSummary().getTestsSucceededCount()!=1 || listener.getSummary().getTotalFailureCount()!=0) System.exit(1);
    }
}

