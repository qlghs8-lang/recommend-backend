package com.example.recommend.chat.service;

import com.example.recommend.chat.domain.*;
import com.example.recommend.chat.dto.ChatResponse;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.transaction.*;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.databind.json.JsonMapper;
import static org.junit.jupiter.api.Assertions.*;

/** Isolated replay only. No application configuration or live clients. */
public class Qa6P54 extends Qa6P53 {
    @Autowired PlatformTransactionManager manager;
    record Turn(List<Long> cards,String query,Map<String,Integer> weights,List<Long> sql,List<Integer> bands){}
    record Data(Map<Long,String> genres,Map<String,List<Turn>> traces){}
    static class Meter extends Cost {
        public long early, caps, requests, maxRequest, clock, empty;
        public long pages, maxPages, action, repeatedAction, previousOverlap;
    }
    static class Cap extends RuntimeException {}
    static final class Row extends LinkedHashMap<Long,List<String>> {}
    static int size(String s){return s==null?0:s.getBytes(java.nio.charset.StandardCharsets.UTF_8).length;}
    ChatRoom guard(long uid,long id,int count,Meter m){
        long before=statements();
        var r=rooms.findOwnedForUpdate(id,uid);
        m.owners+=statements()-before;
        var owned=r.orElseThrow(ChatException::notFound);
        if(owned.getMessageCount()!=count) throw ChatException.conflict();
        if(count>=200) throw ChatException.limitReached();
        return owned;
    }

    // Offset is stable under the room lock. Clock pages preserve empty answer slots.
    List<Row> page(ChatRoom r,int offset,int limit,int u,boolean clock,Meter m){
        String filter=clock?"":"and m.recommendationProvenance is not null "+
            (u==4?"and m.contentReferences is not null ":"");
        var q=em.createQuery("select m.contentReferences,m.recommendationProvenance,"+
            "case when substring(cast(m.text as String),1,:n)=:prefix or m.externalReferences is not null "+
            "or m.franchiseContext is not null then true else false end from ChatMessage m "+
            "where m.room.id=:id and m.room.user.id=:owner and m.role=:role "+filter+"order by m.id desc",Object[].class)
            .setParameter("n",ChatInteractionReader.LIST_PREFIX.length()).setParameter("prefix",ChatInteractionReader.LIST_PREFIX)
            .setParameter("owner",user).setParameter("id",r.getId()).setParameter("role",ChatMessage.Role.ASSISTANT)
            .setFirstResult(offset).setMaxResults(limit).setHint("jakarta.persistence.query.timeout",2000);
        long before=statements();
        var rows=q.getResultList();
        m.sql+=statements()-before;
        m.pages++;
        if(clock)m.clock++;
        m.rows+=rows.size();
        m.maxRows=Math.max(m.maxRows,rows.size());
        var out=new ArrayList<Row>();
        long bytes=0;
        for(var a:rows){
            String refs=(String)a[0], json=(String)a[1];
            bytes+=size(refs)+size(json);
            var row=new Row();
            if(json!=null && Boolean.FALSE.equals(a[2])){
                m.decoded++;
                try {
                    var p=RecommendationProvenance.decode(json);
                    m.bases+=p.works().size();
                    if(Boolean.TRUE.equals(p.positiveHistory()) && !p.conditionOnly() &&
                        String.join(",",p.ids().stream().map(String::valueOf).toList()).equals(refs))
                        for(var b:p.works())row.put(b.contentId(),b.positiveGenres());
                } catch(ChatException invalid){ /* invalid optional evidence */ }
            }
            if(row.isEmpty())m.excluded++;
            out.add(row);
        }
        m.bytes+=bytes;
        m.maxBytes=Math.max(m.maxBytes,bytes);
        return out;
    }

    List<Row> rotate(ChatRoom r,int u,Set<Long> candidates,Meter m,long start){
        m.requests++;
        int width=switch(u){case 1->10; case 3->8; case 4->candidates.size()==2?9:30; default->30;};
        int limit=u==1||u==4?60:30;
        var missing=new HashSet<>(candidates);
        var prior=new ArrayList<Row>();
        long pages=m.pages;
        for(int i=0;i<limit;i+=width){
            int n=Math.min(width,limit-i);
            var batch=page(r,i,n,u,false,m);
            m.maxPages=Math.max(m.maxPages,m.pages-pages);
            m.maxRequest=Math.max(m.maxRequest,m.bytes-start);
            if(u==4 && m.bytes-start>262144){m.caps++;throw new Cap();}
            for(var row:batch)if(!row.isEmpty()){
                prior.add(row);
                missing.removeAll(row.keySet());
                if(u>=3 && missing.size()<=1){m.early++;return prior;}
                if(prior.size()==30)return prior;
            }
            if(batch.size()<n || i+n>=r.getMessageCount()/2){
                if(prior.isEmpty())m.empty++;
                return prior;
            }
        }
        m.caps++;
        if(u==4)throw new Cap();
        return prior;
    }

    Set<String> tags(long i){return Set.of(genres.get(i).split(","));}
    Set<String> hits(long i,Turn t){
        var h=new HashSet<>(tags(i));
        h.removeIf(g->t.weights.getOrDefault(g,0)<=0);
        return h;
    }
    int band(long i,Turn t){return t.bands.get(t.sql.indexOf(i));}
    double mmr(long i,Turn t,List<Long> chosen,Set<Long> recent){
        int rank=Collections.frequency(t.bands.subList(0,t.sql.indexOf(i)),band(i,t));
        double red=0;
        for(long j:chosen){
            var both=new HashSet<>(tags(i));
            both.retainAll(tags(j));
            var all=new HashSet<>(tags(i));
            all.addAll(tags(j));
            red=Math.max(red,.6+.2*((double)both.size()/all.size())+.2);
        }
        return .75*(1-.02*rank-(recent.contains(i)?.25:0))-.25*red;
    }
    record Pick(List<Long> cards,Set<Long> patch){}
    Pick pick(Turn t,List<Row> local,List<Row> clock,List<Row> prior,boolean enable){
        var chosen=new ArrayList<Long>();
        var recent=new HashSet<Long>();
        local.forEach(row->recent.addAll(row.keySet()));
        var due=new HashSet<String>();
        if(enable && clock.size()>=6){
            t.weights.forEach((g,w)->{if(w>0)due.add(g);});
            for(var row:clock)for(var gs:row.values())
                due.removeIf(g->gs.contains(CatalogRetriever.canonicalGenre(g)));
        }
        var patch=new HashSet<Long>();
        while(chosen.size()<Math.min(3,t.sql.size())){
            var pool=new ArrayList<>(t.sql);
            pool.removeAll(chosen);
            if(!local.isEmpty() && !local.get(0).keySet().containsAll(pool))pool.removeAll(local.get(0).keySet());
            if(chosen.size()==2){
                for(long i:pool)if(band(i,t)>0 && band(i,t)<Collections.max(t.bands)
                    && !Collections.disjoint(hits(i,t),due))patch.add(i);
                if(!patch.isEmpty()){
                    pool.retainAll(patch);
                    for(var row:prior){
                        if(row.keySet().containsAll(pool))break;
                        pool.removeAll(row.keySet());
                    }
                }
            }
            long best=pool.stream().max(Comparator.<Long>comparingInt(i->band(i,t))
                .thenComparingDouble(i->mmr(i,t,chosen,recent))).orElseThrow();
            chosen.add(best);
            due.removeAll(hits(best,t));
        }
        return new Pick(chosen,patch);
    }

    Row basis(Turn t,ChatRoom r){
        var weights=new HashMap<String,Integer>();
        t.weights.forEach((g,w)->weights.put(CatalogRetriever.canonicalGenre(g),w));
        var taste=new ChatTaste(weights);
        var p=t.cards.isEmpty()?null:new RecommendationProvenance("추천",true,
            t.cards.stream().map(i->taste.basis(i,genres.get(i))).toList(),List.of());
        save(r,"추천",new ChatMessage(r,"답변",t.cards,p));
        var row=new Row();
        if(p!=null)for(var b:p.works())row.put(b.contentId(),b.positiveGenres());
        return row;
    }
    ChatRoom fresh(){
        var r=new ChatRoom(users.getReferenceById(user));
        em.persist(r);
        return r;
    }
    void simulate(int u,String key,List<Turn> turns,int context,JsonMapper json){
        var r=fresh();
        var m=new Meter();
        var saved=new ArrayList<Row>();
        for(var t:turns){
            int count=saved.size();
            var local=saved.subList(0,Math.min(count,context));
            var clock=new ArrayList<>(local);
            long start=m.bytes;
            boolean restore=!t.sql.isEmpty() && local.size()<Math.min(count,6);
            boolean full=restore && (u==0||u==1||u==3);
            List<Row> restored=List.of();
            if(restore){
                guard(user,r.getId(),2*count,m);
                var rows=page(r,full?0:local.size(),full?99:Math.min(count,6)-local.size(),u,true,m);
                if(full){clock.clear();restored=rows;}
                clock.addAll(rows.subList(0,Math.min(rows.size(),6-clock.size())));
            }
            assertEquals(saved.subList(0,Math.min(6,count)),clock,key);
            // Even with no visible pairs, avoid the latest validated cards.
            var recent=local.isEmpty() && !clock.isEmpty()?clock.subList(0,1):local;
            var initial=pick(t,recent,clock,clock,true);
            boolean query=count>6 && !initial.patch.isEmpty() && !full;
            if(context==6 || key.contains("stress-short"))
                assertEquals(t.query,restore?"full":query?"valid":"skip",key);
            var chosen=initial;
            if(query && (u<3 || initial.patch.size()>1)){
                if(!restore)guard(user,r.getId(),count*2,m);
                var prior=rotate(r,u,initial.patch,m,start);
                chosen=pick(t,recent,clock,prior,true);
            } else if(full){
                chosen=pick(t,local,clock,restored.stream().filter(x->!x.isEmpty()).limit(30).toList(),true);
            }
            if(context==6 || key.contains("stress-short"))assertEquals(t.cards,chosen.cards,key+" "+count);
            else assertTrue(t.sql.containsAll(chosen.cards));
            if(key.startsWith("context/")){
                if(count>0 && !Collections.disjoint(chosen.cards,saved.get(0).keySet()))m.previousOverlap++;
                for(long i:chosen.cards)if(tags(i).contains("Action")){
                    m.action++;
                    for(var row:saved)if(row.keySet().stream().anyMatch(x->tags(x).contains("Action"))){
                        if(row.containsKey(i))m.repeatedAction++;
                        break;
                    }
                }
                assertEquals(0,m.previousOverlap);
                assertEquals(0,m.repeatedAction);
            }
            saved.add(0,basis(new Turn(chosen.cards,t.query,t.weights,t.sql,t.bands),r));
            if(Set.of(20,50,100).contains(count+1))results.put(key+"/"+(count+1),json.valueToTree(m));
        }
        assertEquals(m.sql,m.pages);
        em.clear();
    }

    void edge(List<Turn> turns){
        var ids=List.of(7L,10L);
        for(boolean refs:List.of(false,true)){
            var r=fresh();
            var p=new RecommendationProvenance("q",true,List.of(new RecommendationProvenance.Basis(10L,2,List.of("액션"))));
            save(r,"q",new ChatMessage(r,"a",List.of(10L),p));
            for(int n=0;n<=98;n++){
                if(Set.of(0,1,6,29,30,31,59,60,98).contains(n)){
                    for(int u=0;u<5;u++){
                        var m=new Meter();
                        guard(user,r.getId(),r.getMessageCount(),m);
                        String status;
                        try{
                            var rows=rotate(r,u,Set.copyOf(ids),m,0);
                            status=rows.isEmpty()?"lost":"found";
                            assertEquals(n<(u==1?60:u==4?!refs?99:60:30),!rows.isEmpty());
                        }catch(Cap limit){status="fallback";assertTrue(u==4 && refs && n>=60);}
                        var t=turns.get(6);
                        var clock=Collections.nCopies(6,new Row());
                        var row=new Row();
                        row.put(10L,List.of("액션"));
                        var cards=pick(t,List.of(),clock,status.equals("found")?List.of(row):List.of(),!status.equals("fallback")).cards;
                        results.put("sat/"+refs+"/"+n+"/"+u,Map.of("status",status,"cost",m,"cards",cards));
                    }
                }
                if(n<98)save(r,"q",new ChatMessage(r,"a",refs?List.of(7L):List.of(),
                    refs?RecommendationProvenance.publicConditionState("q",List.of()):
                    RecommendationProvenance.conditionState("q",List.of())));
            }
        }
        for(int len:List.of(2,1000,2000,2001)){
            var r=fresh();
            String q="가".repeat(Math.min(2000,len));
            var gs=new ArrayList<String>();
            if(len>2000)for(int i=0;i<16;i++)gs.add("장".repeat(195)+i);
            var p=new RecommendationProvenance(q,true,List.of(1L,2L,3L).stream()
                .map(i->new RecommendationProvenance.Basis(i,2,gs)).toList());
            for(int i=0;i<30;i++)save(r,q,new ChatMessage(r,"a",p.ids(),p));
            // Separate sensitivity run. Worst case for UTF-8 per Java UTF-16
            // unit is three bytes. Only valid, encoder-bounded rows assumed.
            var pre=new Meter();
            guard(user,r.getId(),60,pre);
            for(int offset=0;offset<30;){
                int n=(int)Math.min(30-offset,(262144-pre.bytes)/(3*(24000+128)));
                if(n==0){pre.caps++;break;}
                page(r,offset,n,4,false,pre);
                offset+=n;
            }
            assertTrue(pre.bytes<=262144);
            results.put("preflight/"+len,pre);
            for(int u=0;u<5;u++){
                var m=new Meter();
                guard(user,r.getId(),60,m);
                try{rotate(r,u,Set.of(7L,10L,16L,22L,28L),m,0);}
                catch(Cap limit){assertTrue(len>2000 && u==4);}
                results.put("size/"+len+"/"+u,m);
            }
            // Keep elapsed time outside deterministic JSON. Same session, warm H2.
            long[] micros=new long[7];
            for(int i=0;i<micros.length;i++){
                var sample=new Meter();
                long start=System.nanoTime();
                guard(user,r.getId(),60,sample);
                try{rotate(r,4,Set.of(7L,10L,16L,22L,28L),sample,0);}
                catch(Cap limit){assertEquals(2001,len);}
                micros[i]=(System.nanoTime()-start)/1000;
            }
            Arrays.sort(micros);
            System.out.println("warmMedianUs "+len+" "+micros[3]);
        }
    }

    TransactionTemplate isolated(){
        var tx=new TransactionTemplate(manager);
        tx.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
        return tx;
    }
    void transactions(List<Turn> turns) throws Exception {
        var m=new Meter();
        var id=history.create(user).id();
        var initial=history.prepare(user,id,"q");
        isolated().executeWithoutResult(s->assertTrue(rotate(guard(user,id,0,m),4,Set.of(7L,10L),m,0).isEmpty()));
        assertEquals(1,m.empty);
        var t=turns.get(6);
        var p=new RecommendationProvenance("q",true,List.of(new RecommendationProvenance.Basis(10L,2,List.of("액션"))));
        history.complete(user,id,initial,"q",new ChatResponse("a",usage,true,p.ids(),p));
        var snapshot=history.prepare(user,id,"q");
        var tx=isolated();
        var rollback=new boolean[2];
        var answer=tx.execute(outer->{
            try{
                isolated().executeWithoutResult(inner->{
                var r=guard(user,id,2,m);
                assertTrue(page(r,0,1,4,true,m).get(0).containsKey(10L));
                try{em.createNativeQuery("select 1 / 0").getResultList();}
                finally{rollback[0]=inner.isRollbackOnly();}
                });
                throw new AssertionError("expected SQL error");
            }catch(jakarta.persistence.PersistenceException failure){
                rollback[1]=outer.isRollbackOnly();
                assertTrue(rollback[0]);
                assertFalse(rollback[1]);
                var local=new Row();
                local.put(10L,List.of("액션"));
                var fallback=pick(t,List.of(local),List.of(),List.of(),false);
                assertEquals(3,fallback.cards.size());
                var response=new ChatResponse("a",usage,true,fallback.cards);
                history.complete(user,id,snapshot,"q",response);
                return response;
            }
        });
        var now=history.prepare(user,id,"q");
        assertEquals(4,now.messageCount());
        var timed=isolated();
        timed.setTimeout(1);
        assertThrows(org.springframework.transaction.TransactionTimedOutException.class,()->timed.executeWithoutResult(s->{
            guard(user,id,4,m);
            try{Thread.sleep(1150);}catch(InterruptedException ex){throw new IllegalStateException(ex);}
            org.springframework.orm.jpa.EntityManagerFactoryUtils.applyTransactionTimeout(
                em.createQuery("select m.id from ChatMessage m where m.room.id=:id").setParameter("id",id),factory);
        }));
        var next=pick(t,List.of(pageOf(answer)),List.of(),List.of(),false);
        assertTrue(Collections.disjoint(next.cards,answer.contentIds()));
        history.complete(user,id,now,"q",new ChatResponse("a",usage,true,next.cards));
        assertEquals(6,history.prepare(user,id,"q").messageCount());
        results.put("failure",Map.of("innerOuterRollback",rollback,"committedCounts",List.of(4,6),
            "timeout","spring deadline","fallback",answer.contentIds(),"timeoutCards",next.cards,"partialDiscarded",true));
        var denied=new Meter();
        for(long owner:List.of(user+1,user)){
            long rid=owner==user?Long.MAX_VALUE:id;
            assertEquals(404,assertThrows(ChatException.class,()->tx.executeWithoutResult(s->
                page(guard(owner,rid,6,denied),0,1,4,true,denied))).status());
        }
        var old=history.prepare(user,id,"q");
        var a=new CountDownLatch(1);
        var b=new CountDownLatch(1);
        var reader=CompletableFuture.runAsync(()->tx.executeWithoutResult(s->{
            var r=guard(user,id,6,m);
            a.countDown();
            try{assertTrue(b.await(5,TimeUnit.SECONDS));}catch(InterruptedException ex){throw new IllegalStateException(ex);}
            assertEquals(3,page(r,0,6,4,true,m).size());
        }));
        assertTrue(a.await(5,TimeUnit.SECONDS));
        var writer=CompletableFuture.runAsync(()->{b.countDown();history.complete(user,id,old,"q",answer);});
        reader.get(10,TimeUnit.SECONDS);
        writer.get(10,TimeUnit.SECONDS);
        assertEquals("CHAT_CHANGED",assertThrows(ChatException.class,()->tx.executeWithoutResult(s->
            page(guard(user,id,6,denied),0,1,4,true,denied))).code());
        assertEquals(409,assertThrows(ChatException.class,()->history.complete(user,id,old,"q",answer)).status());
        var last=history.prepare(user,id,"q");
        assertEquals(8,last.messageCount());
        history.delete(user,id);
        assertEquals(404,assertThrows(ChatException.class,()->tx.executeWithoutResult(s->
            page(guard(user,id,8,denied),0,1,4,true,denied))).status());
        assertEquals(404,assertThrows(ChatException.class,()->history.complete(user,id,last,"q",answer)).status());
        assertEquals(0,denied.sql);
        results.put("denied54",denied);
    }

    Row pageOf(ChatResponse answer){
        var row=new Row();
        for(long i:answer.contentIds())row.put(i,List.of());
        return row;
    }

    @Override List<Map<Long,List<String>>> read(long uid,long id,String kind,Cost cost){
        var out=super.read(uid,id,kind,cost);
        if(kind.equals("full") && out.size()==9){
            var m=new Meter();
            var r=guard(uid,id,18,m);
            assertTrue(page(r,0,9,4,true,m).stream().allMatch(Map::isEmpty));
            assertTrue(rotate(r,4,Set.of(7L,10L),m,0).isEmpty());
            results.put("mixed54",m);
        }
        return out;
    }

    @Test void evaluate() throws Exception {
        stats().setStatisticsEnabled(true);
        var json=JsonMapper.builder().build();
        var data=json.readValue(Files.readString(Path.of("input.json")),Data.class);
        seed();
        assertEquals(data.genres,genres);
        var turns=data.traces.get("B-CA");
        transactions(turns);
        isolated().executeWithoutResult(s->{
            s.setRollbackOnly();
            edge(turns);
            boundaries();
            assertTrue(results.containsKey("mixed54"));
            saturation();
            for(int u=0;u<5;u++){
                for(var entry:data.traces.entrySet()){
                    var k=entry.getKey();
                    simulate(u,"U"+u+"/"+k,entry.getValue(),k.equals("stress-short")?4:6,json);
                }
            }
            for(int n:List.of(0,1,2,4,5,6))simulate(4,"context/"+n,turns,n,json);
        });
        Files.writeString(Path.of("measure.json"),json.writeValueAsString(results));
    }

    public static void main(String[] args){
        var listener=new org.junit.platform.launcher.listeners.SummaryGeneratingListener();
        var request=org.junit.platform.launcher.core.LauncherDiscoveryRequestBuilder.request()
            .selectors(org.junit.platform.engine.discovery.DiscoverySelectors.selectMethod(Qa6P54.class,"evaluate")).build();
        org.junit.platform.launcher.core.LauncherFactory.create().execute(request,listener);
        listener.getSummary().printFailuresTo(new java.io.PrintWriter(System.out,true));
        if(listener.getSummary().getTestsSucceededCount()!=1 || listener.getSummary().getTotalFailureCount()!=0) System.exit(1);
    }
}

