package com.example.recommend.chat.service;

import com.example.recommend.chat.domain.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.repository.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import tools.jackson.databind.json.JsonMapper;
import static org.junit.jupiter.api.Assertions.*;

/** Isolated H2 only. Reuse U4's ranking, fixtures and unchanged turn oracle. */
public class Qa6P55 extends Qa6P54 {
    static final int LIMIT=256*1024;
    int v;
    long startBytes, deadline;
    int fault;
    Runnable between;
    static class Audit extends Meter {
        public long metaSQL,metaRows,metaBytes,flags,jsonBytes,csvBytes,pre,post,excess,rowCaps;
    }
    @Override ChatRoom guard(long uid,long id,int count,Meter m){
        startBytes=m.bytes;
        deadline=System.nanoTime()+TimeUnit.SECONDS.toNanos(2);
        return super.guard(uid,id,count,m);
    }
    Cap stop(Audit a){a.caps++;a.pre++;return new Cap();}
    // No LOB projection outside CASE. Prefix test excludes private turns, never authenticates evidence.
    @SuppressWarnings("unchecked")
    List<Object[]> fetch(ChatRoom room,int offset,int n,boolean clock,Audit a,boolean meta){
        long remaining=LIMIT-(a.bytes-startBytes);
        long ms=TimeUnit.NANOSECONDS.toMillis(deadline-System.nanoTime());
        if(ms<=0)throw stop(a);
        String base="""
            select m.id, m.content_references refs, m.recommendation_provenance doc,
              case when substring(m.text,1,:plen)=:prefix or m.external_references is not null
                or m.franchise_context is not null then '0' else '1' end ok
            from chat_messages m join chat_rooms r on r.id=m.room_id
            where r.id=:rid and r.user_id=:uid and m.role='ASSISTANT'
            """+(clock?"":" and m.content_references is not null and m.recommendation_provenance is not null ")+
            " order by m.id desc offset "+offset+" rows fetch next "+n+" rows only";
        String lengths="select b.*, case when char_length(doc)>24000 or char_length(refs)>128 then 262145 "+
            "else 1+coalesce(octet_length(stringtoutf8(doc)),0)+coalesce(octet_length(stringtoutf8(refs)),0) end sz from ("+base+") b";
        String sql=meta?"select cast(sz as varchar), ok from ("+lengths+") x order by id desc":
            "select case when used<=:budget then refs end, case when used<=:budget then cast(doc as varchar) end,"+
            " case when used<=:budget then ok end from (select x.*,sum(sz) over(order by id desc) used from ("+
            lengths+") x) y order by id desc";
        var q=em.createNativeQuery(sql).setParameter("rid",room.getId()).setParameter("uid",user)
            .setParameter("prefix",ChatInteractionReader.LIST_PREFIX).setParameter("plen",ChatInteractionReader.LIST_PREFIX.length())
            .setHint("jakarta.persistence.query.timeout",(int)ms);
        if(!meta)q.setParameter("budget",remaining);
        long before=statements();
        try{
            if(fault==-1 && a.pages==1){
                em.createNativeQuery("select sum(mod(x,97)) from system_range(1,500000000)")
                    .setHint("jakarta.persistence.query.timeout",1000).getSingleResult();
                fail("Expected active query timeout");
            }
            if(fault>0 && a.pages+1==fault)em.createNativeQuery("select 1/0").getResultList();
            return q.getResultList();
        }finally{
            long calls=statements()-before;
            a.sql+=calls;
            if(meta)a.metaSQL+=calls;
            a.pages++;
        }
    }
    Row verified(String csv,String doc,boolean ok,Audit a){
        Row row=new Row();
        if(ok && doc!=null){
            a.decoded++;
            try{
                var p=RecommendationProvenance.decode(doc);
                a.bases+=p.works().size();
                if(Boolean.TRUE.equals(p.positiveHistory()) && !p.conditionOnly() &&
                   String.join(",",p.ids().stream().map(String::valueOf).toList()).equals(csv))
                    for(var b:p.works())row.put(b.contentId(),b.positiveGenres());
            }catch(ChatException invalid){ /* exclude malformed evidence */ }
        }
        if(row.isEmpty())a.excluded++;
        return row;
    }
    void account(Audit a,long bytes,int rows){
        a.bytes+=bytes;a.rows+=rows;
        a.maxRows=Math.max(a.maxRows,rows);
        a.maxBytes=Math.max(a.maxBytes,bytes);
        a.maxRequest=Math.max(a.maxRequest,a.bytes-startBytes);
        assertTrue(a.maxRequest<=LIMIT);
    }
    @Override List<Row> page(ChatRoom r,int off,int n,int u,boolean clock,Meter m){
        if(v==0 || !(m instanceof Audit a)){
            var out=super.page(r,off,n,4,clock,m);
            m.maxRequest=Math.max(m.maxRequest,m.bytes-startBytes);
            if(m instanceof Audit b && m.bytes-startBytes>LIMIT){
                b.post++;b.excess+=m.bytes-startBytes-LIMIT;
            }
            return out;
        }
        if(clock)a.clock++;
        if(between!=null && off>0){var hook=between;between=null;hook.run();}
        long left=LIMIT-(a.bytes-startBytes);
        if(v==2){
            if(left<7L*n)throw stop(a);
            var sizes=fetch(r,off,n,clock,a,true);
            long overhead=sizes.stream().mapToLong(s->size((String)s[0])+1).sum();
            account(a,overhead,sizes.size());
            a.metaRows+=sizes.size();a.metaBytes+=overhead;
            long planned=overhead;
            for(var s:sizes)planned+=Long.parseLong((String)s[0]);
            if(planned>left)throw stop(a);
            if(sizes.isEmpty())return List.of();
        }
        if(left<=0)throw stop(a);
        var rows=fetch(r,off,n,clock,a,false);
        var out=new ArrayList<Row>();
        long bytes=0;
        boolean blocked=false;
        for(var row:rows){
            if(row[2]==null){blocked=true;continue;}
            String csv=(String)row[0],doc=(String)row[1];
            a.csvBytes+=size(csv);a.jsonBytes+=size(doc);a.flags++;
            bytes+=size(csv)+size(doc)+1;
            out.add(verified(csv,doc,"1".equals(row[2].toString()),a));
        }
        account(a,bytes,rows.size());
        if(blocked || System.nanoTime()>deadline)throw stop(a);
        return out;
    }
    int width(int ideal,Meter m){
        if(v!=1)return ideal;
        int n=(int)Math.min(ideal,(LIMIT-m.bytes+startBytes)/72385);
        if(n==0)throw stop((Audit)m);
        return n;
    }
    List<Row> restore(ChatRoom r,int off,int n,Audit a){
        var out=new ArrayList<Row>();
        while(out.size()<n){
            int w=width(n-out.size(),a);
            var part=page(r,off+out.size(),w,4,true,a);
            if(part.size()!=w)throw ChatException.conflict();
            out.addAll(part);
        }
        return out;
    }
    @Override List<Row> rotate(ChatRoom r,int u,Set<Long> candidates,Meter m,long start){
        if(v==0 || !(m instanceof Audit a))return super.rotate(r,4,candidates,m,start);
        if(candidates.size()<2)return List.of();
        a.requests++;
        var missing=new HashSet<>(candidates);
        var prior=new ArrayList<Row>();
        int max=v==4?99:60, normal=candidates.size()==2?9:30;
        int w=v==3?candidates.size():normal;
        long before=a.pages;
        for(int i=0;i<max;){
            int n=width(Math.min(max-i,w),a);
            var batch=page(r,i,n,4,false,a);
            i+=n;
            a.maxPages=Math.max(a.maxPages,a.pages-before);
            for(var row:batch)if(!row.isEmpty()){
                prior.add(row);missing.removeAll(row.keySet());
                if(missing.size()<=1){a.early++;return prior;}
                if(prior.size()==30)return prior;
            }
            if(batch.size()<n || i>=r.getMessageCount()/2){
                if(prior.isEmpty())a.empty++;
                return prior;
            }
            w=Math.min(normal,w*2);
        }
        a.rowCaps++;a.caps++;throw new Cap();
    }
    @Override void simulate(int u,String key,List<Turn> turns,int context,JsonMapper json){
        var r=fresh();
        var m=new Audit();
        var saved=new ArrayList<Row>();
        for(var t:turns){
            int count=saved.size();
            var local=saved.subList(0,Math.min(count,context));
            var clock=new ArrayList<>(local);
            long start=m.bytes;
            boolean restore=!t.sql().isEmpty() && local.size()<Math.min(count,6);
            if(restore){
                guard(user,r.getId(),2*count,m);
                var rows=restore(r,local.size(),Math.min(count,6)-local.size(),m);
                clock.addAll(rows.subList(0,Math.min(rows.size(),6-clock.size())));
            }
            assertEquals(saved.subList(0,Math.min(6,count)),clock,key);
            // Even with no visible pairs, avoid the latest validated cards.
            var recent=local.isEmpty() && !clock.isEmpty()?clock.subList(0,1):local;
            var initial=pick(t,recent,clock,clock,true);
            boolean query=count>6 && !initial.patch().isEmpty();
            if(context==6 || key.contains("stress-short"))
                assertEquals(t.query(),restore?"full":query?"valid":"skip",key);
            var chosen=initial;
            if(query && (initial.patch().size()>1)){
                if(!restore)guard(user,r.getId(),count*2,m);
                var prior=rotate(r,u,initial.patch(),m,start);
                chosen=pick(t,recent,clock,prior,true);
            }
            if(context==6 || key.contains("stress-short"))assertEquals(t.cards(),chosen.cards(),key+" "+count);
            else assertTrue(t.sql().containsAll(chosen.cards()));
            assertEquals(chosen.cards().size(),Set.copyOf(chosen.cards()).size());
            assertTrue(t.sql().containsAll(chosen.cards()));
            if(key.startsWith("context/")){
                if(count>0 && !Collections.disjoint(chosen.cards(),saved.get(0).keySet()))m.previousOverlap++;
                for(long i:chosen.cards())if(tags(i).contains("Action")){
                    m.action++;
                    for(var row:saved)if(row.keySet().stream().anyMatch(x->tags(x).contains("Action"))){
                        if(row.containsKey(i))m.repeatedAction++;
                        break;
                    }
                }
                assertEquals(0,m.previousOverlap);
                assertEquals(0,m.repeatedAction);
            }
            saved.add(0,basis(new Turn(chosen.cards(),t.query(),t.weights(),t.sql(),t.bands()),r));
            if(Set.of(20,50,100).contains(count+1))results.put(key+"/"+(count+1),json.valueToTree(m));
        }
        assertEquals(m.sql,m.pages);
        em.clear();
    }

    @Override void edge(List<Turn> turns){
        var ids=List.of(7L,10L);
        for(boolean refs:List.of(false,true)){
            var r=fresh();
            var p=new RecommendationProvenance("q",true,List.of(new RecommendationProvenance.Basis(10L,2,List.of("액션"))));
            save(r,"q",new ChatMessage(r,"a",List.of(10L),p));
            for(int n=0;n<=98;n++){
                if(Set.of(0,1,6,29,30,31,59,60,61,98).contains(n)){
                    int u=v;
                        var m=new Audit();
                        guard(user,r.getId(),r.getMessageCount(),m);
                        String status;
                        List<Row> rows=List.of();
                        try{
                            rows=rotate(r,u,Set.copyOf(ids),m,0);
                            status=rows.isEmpty()?"lost":"found";
                            assertTrue(!rows.isEmpty(),v+" "+n+" "+refs+" "+m.rows+" "+m.decoded+" "+m.bytes);
                        }catch(Cap limit){status="fallback";assertTrue(u!=4 && refs && n>=60);}
                        var t=turns.get(6);
                        var clock=Collections.nCopies(6,new Row());
                        var cards=pick(t,List.of(),clock,rows,!status.equals("fallback")).cards();
                        assertEquals(status.equals("found")?7L:12L,cards.get(2));
                        results.put("sat/"+refs+"/"+n+"/"+u,Map.of("status",status,"cost",m,"cards",cards));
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
            var m=new Audit();
            guard(user,r.getId(),60,m);
            try{rotate(r,4,Set.of(7L,10L,16L,22L,28L),m,0);}
            catch(Cap cap){assertEquals(2001,len);}
            results.put("size/"+len+"/"+v,m);
            var c=new Audit();
            guard(user,r.getId(),60,c);
            try{restore(r,0,6,c);rotate(r,4,Set.of(7L,10L),c,0);}
            catch(Cap cap){assertTrue(len==2001 || v==1 && len==2000);}
            results.put("combined/"+len+"/"+v,c);
        }
    }

    RecommendationProvenance proof(long id){
        return new RecommendationProvenance("q",true,List.of(new RecommendationProvenance.Basis(id,2,List.of("액션"))));
    }
    long fixture(boolean shorten,boolean oversized){
        return isolated().execute(s->{
            var r=fresh();
            if(oversized)raw(r,"{".repeat(400000));
            else save(r,"q",new ChatMessage(r,"a",List.of(10L),proof(10)));
            save(r,"q",new ChatMessage(r,"a",List.of(1L),proof(1)));
            for(int i=0;i<8;i++){
                String q=shorten?"가".repeat(2000):"q";
                save(r,q,new ChatMessage(r,"a",List.of(99L),RecommendationProvenance.publicConditionState(q,List.of())));
            }
            return r.getId();
        });
    }
    static class OptionalFailure extends RuntimeException {
        OptionalFailure(Throwable cause){super(cause);}
    }
    String state(Throwable t){
        for(;t!=null;t=t.getCause())if(t instanceof java.sql.SQLException sql)return sql.getSQLState();
        return "";
    }
    void integration(Turn t,int inject){
        long id=fixture(inject==0,inject==-2);
        String question=inject==0?"가".repeat(2000):"q";
        var snap=history.prepare(user,id,question);
        var local=new ArrayList<Row>();
        var a=new Audit();
        for(int i=snap.context().size()-2;i>=0;i-=2){
            var msg=snap.context().get(i);
            var p=snap.provenance().get(i);
            assertTrue(p.conditionOnly());
            assertEquals(List.of(99L),msg.contentIds());
            local.add(new Row());
        }
        assertEquals(inject==0?4:6,local.size());
        fault=inject;
        boolean[] rollback=new boolean[2];
        var answer=isolated().execute(outer->{
            Pick choice;
            try{
                choice=isolated().execute(inner->{
                    var r=guard(user,id,snap.messageCount(),a);
                    try{
                        var clock=new ArrayList<>(local);
                        clock.addAll(restore(r,local.size(),6-local.size(),a));
                        var initial=pick(t,local,clock,clock,true);
                        assertEquals(Set.of(7L,10L),initial.patch());
                        return pick(t,local,clock,rotate(r,4,initial.patch(),a,0),true);
                    }catch(jakarta.persistence.PersistenceException ex){
                        a.failures++;
                        rollback[0]=inner.isRollbackOnly();
                        throw new OptionalFailure(ex);
                    }
                });
                assertEquals(0,inject);
            }catch(Cap limit){
                assertEquals(-2,inject);
                assertEquals(1,a.bases);
                assertEquals(1,a.pre);
                assertFalse(outer.isRollbackOnly());
                choice=pick(t,local,List.of(),List.of(),false);
            }catch(OptionalFailure failure){
                assertEquals(inject<0?"57014":"22012",state(failure));
                rollback[1]=outer.isRollbackOnly();
                assertFalse(rollback[1]);
                if(inject>0)assertTrue(rollback[0]);
                assertEquals(inject==1?0:1,a.bases);
                choice=pick(t,local,List.of(),List.of(),false);
            }
            assertEquals(inject==0?List.of(6L,8L,7L):List.of(6L,8L,12L),choice.cards());
            history.complete(user,id,snap,question,new ChatResponse("a",usage,true,choice.cards()));
            return choice.cards();
        });
        fault=0;
        var after=history.prepare(user,id,"q");
        assertEquals(22,after.messageCount());
        assertEquals(answer,after.context().get(after.context().size()-2).contentIds());
        history.delete(user,id);
        results.put("integrated/"+inject,Map.of("cost",a,"cards",answer,"rollback",rollback,"stored",22,"context",local.size()));
    }

    @Autowired ChatMessageRepository messageRepo;
    void races() throws Exception {
        long id=fixture(false,false);
        var old=history.prepare(user,id,"q");
        var answer=new ChatResponse("a",usage,true,List.of(6L,8L,12L));
        // Interpose only at the repository call. Both reads still reach H2.
        var proxy=(ChatMessageRepository)java.lang.reflect.Proxy.newProxyInstance(getClass().getClassLoader(),
            new Class[]{ChatMessageRepository.class},(obj,method,args)->{
                if(method.getName().startsWith("findByRoomId")){
                    CompletableFuture.runAsync(()->history.complete(user,id,old,"q",answer)).get(8,TimeUnit.SECONDS);
                }
                return method.invoke(messageRepo,args);
            });
        var interleaved=new ChatHistoryStore(rooms,proxy,users,contents);
        var mixed=isolated().execute(s->interleaved.prepare(user,id,"q"));
        assertEquals(20,mixed.messageCount());
        assertEquals(answer.contentIds(),mixed.context().get(11).contentIds());
        var denied=new Audit();
        var tx=isolated();
        assertEquals(409,assertThrows(ChatException.class,()->tx.executeWithoutResult(s->
            rotate(guard(user,id,mixed.messageCount(),denied),4,Set.of(7L,10L),denied,0))).status());
        assertEquals(409,assertThrows(ChatException.class,()->history.complete(user,id,mixed,"q",answer)).status());
        for(long owner:List.of(user,user+1)){
            long rid=owner==user?Long.MAX_VALUE:id;
            assertEquals(404,assertThrows(ChatException.class,()->tx.executeWithoutResult(s->
                rotate(guard(owner,rid,22,denied),4,Set.of(7L,10L),denied,0))).status());
        }
        var current=history.prepare(user,id,"q");
        var a=new Audit();
        tx.executeWithoutResult(s->{
            var r=guard(user,id,22,a);
            long begin=System.nanoTime();
            var waiting=CompletableFuture.runAsync(()->tx.executeWithoutResult(inner->{
                em.createNativeQuery("set lock_timeout 200").executeUpdate();
                guard(user,id,22,new Audit());
            }));
            var error=assertThrows(CompletionException.class,waiting::join);
            assertEquals("HYT00",state(error));
            System.out.println("lockTimeoutUs "+(System.nanoTime()-begin)/1000);
            assertTrue(rotate(r,4,Set.of(7L,10L),a,0).get(1).containsKey(10L));
        });
        CompletableFuture.runAsync(()->history.complete(user,id,current,"q",answer)).get(8,TimeUnit.SECONDS);
        assertEquals(24,history.prepare(user,id,"q").messageCount());
        assertEquals(409,assertThrows(ChatException.class,()->history.complete(user,id,current,"q",answer)).status());

        long other=fixture(false,false);
        var before=history.prepare(user,other,"q");
        var deleting=new java.util.concurrent.atomic.AtomicReference<CompletableFuture<Void>>();
        var latch=new CountDownLatch(1);
        between=()->{
            long entered=System.nanoTime();
            deleting.set(CompletableFuture.runAsync(()->{
                latch.countDown();
                history.delete(user,other);
                System.out.println("deleteTxUs "+(System.nanoTime()-entered)/1000);
            }));
            try{
                assertTrue(latch.await(5,TimeUnit.SECONDS));
                long end=System.nanoTime()+TimeUnit.SECONDS.toNanos(1);
                while(((Number)em.createNativeQuery("select count(*) from information_schema.sessions "+
                        "where blocker_id=session_id()").getSingleResult()).intValue()==0){
                    assertTrue(System.nanoTime()<end);
                    Thread.sleep(2);
                }
                assertFalse(deleting.get().isDone());
            }catch(InterruptedException ex){throw new AssertionError(ex);}
        };
        long begin=System.nanoTime();
        tx.executeWithoutResult(s->{
            var m=new Audit();
            var rows=rotate(guard(user,other,20,m),4,Set.of(7L,10L),m,0);
            assertEquals(2,m.pages);
            assertTrue(rows.get(1).containsKey(10L));
        });
        System.out.println("readerTxUs "+(System.nanoTime()-begin)/1000);
        deleting.get().get(8,TimeUnit.SECONDS);
        assertEquals(404,assertThrows(ChatException.class,()->tx.executeWithoutResult(s->
            rotate(guard(user,other,20,denied),4,Set.of(7L,10L),denied,0))).status());
        assertEquals(404,assertThrows(ChatException.class,()->history.complete(user,other,before,"q",answer)).status());
        assertEquals(24,history.prepare(user,id,"q").messageCount());
        assertEquals(0,denied.sql);
        results.put("rejections",denied);
        history.delete(user,id);
        results.put("race",List.of(mixed.messageCount(),22,24));
    }

    // Fill a valid, encoder-produced 24,000 UTF-16-unit record with a chosen UTF-8 cost.
    RecommendationProvenance exact(int cost){
        var gs=new ArrayList<String>();
        for(int i=0;i<16;i++)gs.add("장".repeat(195)+i);
        var works=List.of(1L,2L,3L).stream().map(i->new RecommendationProvenance.Basis(i,2,gs)).toList();
        var base=new RecommendationProvenance("a",true,works).encode();
        int units=24001-base.length();
        int extra=cost-6-24000-(size(base)-base.length());
        int escapes=(units-extra/2-extra%2)/2;
        String q="가".repeat(extra/2)+"é".repeat(extra%2)+"\n".repeat(escapes)+"a".repeat((units-extra/2-extra%2)%2);
        var p=new RecommendationProvenance(q,true,works);
        assertEquals(24000,p.encode().length());
        assertEquals(cost,size(p.encode())+6);
        return p;
    }
    void raw(ChatRoom r,String value){
        var msg=new ChatMessage(r,"a",List.of(10L),proof(10));
        save(r,"q",msg);
        em.createQuery("update ChatMessage m set m.recommendationProvenance=:val where m.id=:id")
            .setParameter("id",msg.getId()).setParameter("val",value).executeUpdate();
    }
    void limits(){
        for(int delta:List.of(-1,0,1)){
            var r=fresh();
            for(int i=0;i<6;i++){
                var p=exact(i==0?43694+delta:43690);
                save(r,"q",new ChatMessage(r,"a",p.ids(),p));
            }
            for(v=0;v<=4;v++){
                var a=new Audit();
                guard(user,r.getId(),12,a);
                try{
                    assertEquals(6,restore(r,0,6,a).size());
                    assertEquals(LIMIT+delta-(v==0?6:0),a.bytes);
                    assertTrue(v==0 || delta<=0);
                }catch(Cap limit){assertTrue(v==1 || v==2 || v>2 && delta==1);}
                results.put("clockExact/"+delta+"/"+v,a);
            }
        }
        var r=fresh();
        raw(r,"{".repeat(400000));
        for(v=0;v<=4;v++){
            var a=new Audit();
            guard(user,r.getId(),2,a);
            if(v==0)assertTrue(restore(r,0,1,a).get(0).isEmpty());
            else{
                assertThrows(Cap.class,()->restore(r,0,1,a));
                assertEquals(0,a.jsonBytes);
            }
            results.put("corrupt/"+v,a);
        }
        v=4;
        var mixed=fresh();
        save(mixed,"q",new ChatMessage(mixed,"a",List.of(10L),proof(10)));
        save(mixed,"q",new ChatMessage(mixed,"a",List.of()));
        var big=exact(43690);
        save(mixed,"q",new ChatMessage(mixed,"a",big.ids(),big));
        raw(mixed,proof(10).encode().replace("\"version\":1","\"version\":99"));
        String q="🎬가é7 \"positiveHistory\":true";
        var condition=RecommendationProvenance.publicConditionState(q,List.of());
        save(mixed,q,new ChatMessage(mixed,"a",List.of(7L),condition));
        var a=new Audit();
        guard(user,mixed.getId(),10,a);
        var rows=rotate(mixed,4,Set.of(7L,10L),a,0);
        assertEquals(2,rows.size());
        assertTrue(rows.get(1).containsKey(10L));
        assertEquals(2,a.excluded);
        assertEquals(43690+size(proof(10).encode())*2+7+size(condition.encode())+2,a.bytes);
        results.put("unicodeMixed",a);
        var empty=fresh();
        var b=new Audit();
        assertTrue(rotate(guard(user,empty.getId(),0,b),4,Set.of(7L,10L),b,0).isEmpty());
        assertEquals(1,b.empty);
        assertEquals(0,b.caps);
        results.put("empty55",b);
        var full=fresh();
        for(int i=0;i<99;i++)save(full,"q",new ChatMessage(full,"a",List.of()));
        guard(user,full.getId(),198,new Audit());
        save(full,"q",new ChatMessage(full,"a",List.of()));
        assertThrows(ChatException.class,()->guard(user,full.getId(),200,new Audit()));
    }
    @Override List<Map<Long,List<String>>> read(long uid,long id,String kind,Cost cost){
        var out=super.read(uid,id,kind,cost);
        if(kind.equals("full") && out.size()==9){
            var a=new Audit();
            var r=guard(uid,id,18,a);
            assertTrue(page(r,0,9,4,true,a).stream().allMatch(Map::isEmpty));
            assertTrue(rotate(r,4,Set.of(7L,10L),a,0).isEmpty());
            results.put("mixed55",a);
        }
        if(kind.equals("full") && out.size()==31){
            var a=new Audit();
            var rows=rotate(guard(uid,id,62,a),4,Set.of(7L,10L),a,0);
            assertEquals(out.get(30),rows.get(0));
            results.put("deleted55",a);
        }
        return out;
    }

    @Override @Test void evaluate() throws Exception {
        stats().setStatisticsEnabled(true);
        var json=JsonMapper.builder().build();
        var data=json.readValue(Files.readString(Path.of("input.json")),Data.class);
        seed();
        assertEquals(data.genres(),genres);
        var turns=data.traces().get("B-CA");
        v=4;
        for(int inject:List.of(0,1,2,-1,-2))integration(turns.get(6),inject);
        races();
        isolated().executeWithoutResult(s->{
            s.setRollbackOnly();
            limits();
            boundaries();
            saturation();
            for(v=0;v<5;v++){
                edge(turns);
                for(var entry:data.traces().entrySet()){
                    var k=entry.getKey();
                    simulate(4,"V"+v+"/"+k,entry.getValue(),k.equals("stress-short")?4:6,json);
                }
            }
            v=4;
            for(int n:List.of(0,1,2,4,5,6))simulate(4,"context/"+n,turns,n,json);
        });
        Files.writeString(Path.of("measure.json"),json.writeValueAsString(results));
    }
    public static void main(String[] args){
        var listener=new org.junit.platform.launcher.listeners.SummaryGeneratingListener();
        var request=org.junit.platform.launcher.core.LauncherDiscoveryRequestBuilder.request()
            .selectors(org.junit.platform.engine.discovery.DiscoverySelectors.selectMethod(Qa6P55.class,"evaluate")).build();
        org.junit.platform.launcher.core.LauncherFactory.create().execute(request,listener);
        listener.getSummary().printFailuresTo(new java.io.PrintWriter(System.out,true));
        if(listener.getSummary().getTestsSucceededCount()!=1 || listener.getSummary().getTotalFailureCount()!=0) System.exit(1);
    }
}
