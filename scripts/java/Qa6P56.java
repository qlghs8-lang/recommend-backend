package com.example.recommend.chat.service;

import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.domain.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.repository.ChatMessageRepository;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import org.junit.jupiter.api.Test;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import tools.jackson.databind.json.JsonMapper;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

/** H2-only W series. One coordinator per test, never shared by competing writers. */
public class Qa6P56 extends Qa6P55 {
    long end;
    boolean rollback;
    final List<List<Object>> times=new ArrayList<>();
    final JsonMapper json=JsonMapper.builder().build();
    static class Expired extends RuntimeException {}
    @Override org.springframework.transaction.support.TransactionTemplate isolated(){
        var tx=super.isolated();
        tx.setIsolationLevel(org.springframework.transaction.TransactionDefinition.ISOLATION_READ_COMMITTED);
        return tx;
    }
    long now(){return System.nanoTime();}
    void begin(){end=now()+2_000_000_000L;}
    int remaining(){
        long ms=(end-now())/1_000_000;
        if(ms<1)throw new Expired();
        return (int)ms;
    }
    void timing(String kind,long start,long acquired){
        long finish=now();
        times.add(List.of(kind,finish-start,Math.max(0,finish-end),
            acquired==0?-1:acquired-start,acquired==0?-1:finish-acquired));
    }
    // SET is session state. Restore even on exceptions, before releasing the connection.
    <T> T locked(long uid,long id,java.util.function.Function<ChatRoom,T> work){
        remaining();
        long start=now();
        long[] acquired={0};
        try{
            T result=isolated().execute(s->{
                int old=((Number)em.createNativeQuery("select lock_timeout()").getSingleResult()).intValue();
                try{
                    em.createNativeQuery("set lock_timeout "+remaining()).executeUpdate();
                    var r=rooms.findOwnedForUpdate(id,uid).orElseThrow(ChatException::notFound);
                    acquired[0]=now();
                    remaining();
                    try{return work.apply(r);}
                    catch(OptionalFailure ex){rollback=s.isRollbackOnly();throw ex;}
                }finally{em.createNativeQuery("set lock_timeout "+old).executeUpdate();}
            });
            remaining();
            return result;
        }finally{timing("locked",start,acquired[0]);}
    }
    void check(ChatRoom r,int count){
        if(r.getMessageCount()!=count)throw ChatException.conflict();
        if(count>=200)throw ChatException.limitReached();
    }
    void gate(long id,int count){
        remaining();
        isolated().executeWithoutResult(s->check(rooms.findByIdAndUserId(id,user)
            .orElseThrow(ChatException::notFound),count));
        remaining();
    }
    ConversationService service(ChatHistoryStore store,ChatRouter router){
        var props=mock(AiProperties.class);
        when(props.isEnabled()).thenReturn(true);
        when(props.getMaxInputChars()).thenReturn(2000);
        return new ConversationService(store,router,props,mock(ChatRequestLimiter.class));
    }
    ChatResponse answer(){return new ChatResponse("a",usage,true,List.of(6L,8L,12L));}
    void stale(int w,boolean after){
        long id=fixture(false,false);
        var old=history.prepare(user,id,"q");
        var proxy=(ChatMessageRepository)java.lang.reflect.Proxy.newProxyInstance(getClass().getClassLoader(),
            new Class[]{ChatMessageRepository.class},(obj,method,args)->{
                if(!method.getName().startsWith("findByRoomId"))return method.invoke(messageRepo,args);
                Object recent=after?method.invoke(messageRepo,args):null;
                CompletableFuture.runAsync(()->history.complete(user,id,old,"q",answer())).get(8,TimeUnit.SECONDS);
                return after?recent:method.invoke(messageRepo,args);
            });
        var router=mock(ChatRouter.class);
        var calls=new AtomicInteger();
        when(router.reply(anyLong(),anyList(),anyMap())).thenAnswer(c->{calls.incrementAndGet();return answer();});
        var svc=service(new ChatHistoryStore(rooms,proxy,users,contents),router);
        var tx=isolated();
        tx.setIsolationLevel(w==2?4:2);
        var prepared=tx.execute(s->svc.prepare(user,id,"q"));
        var snap=prepared.snapshot();
        boolean mixed=snap.context().get(11).contentIds().equals(answer().contentIds());
        assertEquals(20,snap.messageCount());
        if(w!=2)assertEquals(!after,mixed);
        begin();
        assertEquals(409,assertThrows(ChatException.class,()->{
            if(w==1)gate(id,20);
            service(history,router).replyPrepared(user,id,prepared,new ChatTurnControl());
        }).status());
        assertEquals(w==1?0:1,calls.get());
        results.put("W"+w+"/"+after,List.of(mixed,calls.get(),409));
        history.delete(user,id);
    }
    void waitForBlock(int count){
        long stop=now()+1_500_000_000L;
        while(((Number)em.createNativeQuery("select count(*) from information_schema.sessions "+
                "where blocker_id=session_id()").getSingleResult()).intValue()<count)
            assertTrue(now()<stop,"missing database blocker");
    }
    void contention() throws Exception {
        long id=fixture(false,false),other=fixture(false,false);
        var old=history.prepare(user,id,"q");
        var second=history.prepare(user,other,"q");
        var jobs=new ArrayList<CompletableFuture<?>>();
        begin();
        var a=new Audit();
        locked(user,id,r->{
            jobs.add(CompletableFuture.runAsync(()->history.complete(user,id,old,"q",answer())));
            waitForBlock(1);
            var snap=history.prepare(user,id,"q");
            assertEquals(20,snap.messageCount());
            assertEquals(old.context(),snap.context());
            deadline=end;
            startBytes=0;
            restore(r,0,2,a);
            between=()->{
                jobs.add(CompletableFuture.runAsync(()->isolated().executeWithoutResult(s->
                    assertTrue(rooms.findOwnedForUpdate(id,user).isPresent()))));
                waitForBlock(2);
                CompletableFuture.runAsync(()->history.complete(user,other,second,"q",answer())).join();
                assertEquals(22,history.prepare(user,other,"q").messageCount());
            };
            assertTrue(rotate(r,4,Set.of(7L,10L),a,0).get(1).containsKey(10L));
            assertEquals(2,jobs.size());
            return null;
        });
        for(var job:jobs)job.get(5,TimeUnit.SECONDS);
        assertEquals(409,assertThrows(ChatException.class,()->gate(id,20)).status());
        results.put("W3",a);
        history.delete(user,id);
        history.delete(user,other);
    }
    void changes(Turn t,int step){
        long id=fixture(false,false);
        var router=mock(ChatRouter.class);
        var svc=service(history,router);
        var prior=history.prepare(user,id,"q");
        Runnable writer=()->history.complete(user,id,prior,"q",answer());
        if(step==0)writer.run();
        begin();
        var p=locked(user,id,r->svc.prepare(user,id,"q"));
        int count=p.snapshot().messageCount();
        assertEquals(step==0?22:20,count);
        var a=new Audit();
        var calls=new AtomicInteger();
        when(router.reply(anyLong(),anyList(),anyMap())).thenAnswer(c->{
            assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
            calls.incrementAndGet();
            if(step==5)CompletableFuture.runAsync(writer).join();
            return answer();
        });
        Runnable run=()->{
            if(step==1 || step==2)writer.run();
            if(step==1 || step==3 || step==4)select(id,count,t,context(p.snapshot()),a);
            if(step==3)writer.run();
            if(step==4)history.delete(user,id);
            gate(id,count);
            if(step==6)writer.run(); // change in the last gap, after validation
            if(step==7)history.delete(user,id);
            svc.replyPrepared(user,id,p,new ChatTurnControl());
        };
        int status=0;
        if(step==0)run.run();
        else{
            status=assertThrows(ChatException.class,run::run).status();
            assertEquals(step==4 || step==7?404:409,status);
        }
        assertEquals(step==0 || step>=5?1:0,calls.get());
        if(step<=2)assertEquals(0,a.pages);
        if(step!=4 && step!=7){
            assertEquals(step==0?24:22,history.prepare(user,id,"q").messageCount());
            history.delete(user,id);
        }
        results.put("change/"+step,List.of(count,status,calls.get(),a.pages));
    }
    void denied(){
        long id=fixture(false,false);
        for(int mode=0;mode<3;mode++){
            begin();
            if(mode==2)history.delete(user,id);
            var a=new Audit();
            long uid=mode==0?user+1:user;
            long rid=mode==1?Long.MAX_VALUE:id;
            assertEquals(404,assertThrows(ChatException.class,()->locked(uid,rid,r->
                rotate(r,4,Set.of(7L,10L),a,0))).status());
            assertEquals(0,a.sql);
        }
    }
    void sharedWait(boolean late){
        long id=fixture(false,false);
        var a=new Audit();
        var ready=new CountDownLatch(1);
        var holder=CompletableFuture.runAsync(()->isolated().executeWithoutResult(s->{
            rooms.findOwnedForUpdate(id,user).orElseThrow();
            ready.countDown();
            waitForBlock(1);
            if(late)java.util.concurrent.locks.LockSupport.parkNanos(1_200_000_000L);
        }));
        try{assertTrue(ready.await(5,TimeUnit.SECONDS));}
        catch(InterruptedException ex){throw new AssertionError(ex);}
        begin();
        long start=now();
        fault=late?-11:0;
        Runnable read=()->locked(user,id,r->{
            deadline=end;
            startBytes=0;
            return rotate(r,4,Set.of(7L,10L),a,0);
        });
        try{
            if(late){
                var ex=assertThrows(RuntimeException.class,read::run);
                assertEquals("57014",state(ex));
                assertThrows(Expired.class,()->gate(id,20));
            }else{
                read.run();
                gate(id,20);
                assertEquals(2,a.pages);
            }
        }finally{fault=0;holder.join();}
        timing("shared"+late,start,0);
        begin();
        locked(user,id,r->{check(r,20);return null;});
        history.delete(user,id);
    }
    void timeout(){
        long id=fixture(false,false);
        isolated().executeWithoutResult(s->{
            rooms.findOwnedForUpdate(id,user).orElseThrow();
            var job=CompletableFuture.runAsync(()->{
                begin();
                long start=now();
                var ex=assertThrows(RuntimeException.class,()->locked(user,id,r->fail()));
                timing("timeout",start,0);
                assertEquals("HYT00",state(ex));
            });
            waitForBlock(1);
            job.join();
        });
        assertThrows(Expired.class,()->gate(id,20));
        begin();
        locked(user,id,r->{check(r,20);return null;});
        history.complete(user,id,history.prepare(user,id,"q"),"q",answer());
        assertEquals(22,history.prepare(user,id,"q").messageCount());
        history.delete(user,id);
    }
    Pick select(long id,int count,Turn t,List<Row> local,Audit a){
        boolean restore=!t.sql().isEmpty() && local.size()<Math.min(count/2,6);
        var initial=pick(t,local,local,local,true);
        if(!restore && (count<=12 || initial.patch().size()<2))return initial;
        return locked(user,id,r->{
            a.owners++;
            check(r,count);
            deadline=end;
            startBytes=a.bytes;
            try{
                var clock=new ArrayList<>(local);
                if(restore)clock.addAll(restore(r,local.size(),Math.min(count/2,6)-local.size(),a));
                var choice=pick(t,local,clock,clock,true);
                if(count<=12 || choice.patch().size()<2)return choice;
                return pick(t,local,clock,rotate(r,4,choice.patch(),a,startBytes),true);
            }catch(jakarta.persistence.PersistenceException ex){
                a.failures++;
                throw new OptionalFailure(ex);
            }
        });
    }
    List<Row> context(ChatHistoryStore.Snapshot snap){
        var local=new ArrayList<Row>();
        for(int i=snap.context().size()-2;i>=0;i-=2){
            var row=new Row();
            var p=snap.provenance().get(i);
            if(p!=null && Boolean.TRUE.equals(p.positiveHistory()) && !p.conditionOnly()
                && p.ids().equals(snap.context().get(i).contentIds()))
                for(var b:p.works())row.put(b.contentId(),b.positiveGenres());
            local.add(row);
        }
        return local;
    }
    void failure(Turn t,int inject){
        long id=fixture(false,inject==-2);
        var router=mock(ChatRouter.class);
        var svc=service(history,router);
        var a=new Audit();
        begin();
        long start=now();
        var prepared=locked(user,id,r->svc.prepare(user,id,"q"));
        rollback=false;
        fault=inject;
        var local=context(prepared.snapshot());
        try{
            select(id,20,t,local,a);
            fail();
        }catch(OptionalFailure ex){
            assertEquals(inject>0?"22012":"57014",state(ex));
            assertEquals(inject==1||inject==-11?0:1,a.bases);
        }catch(Cap ex){assertEquals(-2,inject);}
        finally{fault=0;}
        var cards=pick(t,local,List.of(),List.of(),false).cards();
        assertEquals(answer().contentIds(),cards);
        when(router.reply(anyLong(),anyList(),anyMap())).thenAnswer(c->{
            assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
            return new ChatResponse("a",usage,true,cards);
        });
        gate(id,20);
        timing("fault"+inject,start,0);
        svc.replyPrepared(user,id,prepared,new ChatTurnControl());
        var saved=history.prepare(user,id,"q");
        assertEquals(22,saved.messageCount());
        assertEquals(cards,saved.context().get(11).contentIds());
        results.put("fault/"+inject,List.of(a,cards,22,rollback));
        history.delete(user,id);
    }
    void replay(String key,List<Turn> turns){
        long id=isolated().execute(s->{var r=fresh();em.flush();return r.getId();});
        var a=new Audit();
        long prepare=0,validation=0,total=0;
        int count=0;
        for(var t:turns){
            long start=now();
            begin();
            long before=statements();
            var snap=locked(user,id,r->history.prepare(user,id,"추천"));
            prepare+=statements()-before;
            assertEquals(count,snap.messageCount());
            var local=context(snap);
            if(key.equals("stress-short"))local=local.subList(0,Math.min(4,local.size()));
            var choice=select(id,count,t,local,a);
            assertEquals(t.cards(),choice.cards(),key+" "+count);
            assertTrue(t.sql().containsAll(choice.cards()));
            assertEquals(choice.cards().size(),Set.copyOf(choice.cards()).size());
            long b=statements();
            gate(id,count);
            validation+=statements()-b;
            total+=statements()-before;
            timing("read",start,0);
            var weights=new HashMap<String,Integer>();
            t.weights().forEach((g,w)->weights.put(CatalogRetriever.canonicalGenre(g),w));
            var taste=new ChatTaste(weights);
            var p=choice.cards().isEmpty()?null:new RecommendationProvenance("추천",true,
                choice.cards().stream().map(i->taste.basis(i,genres.get(i))).toList(),List.of());
            history.complete(user,id,snap,"추천",new ChatResponse("답변",usage,true,choice.cards(),p));
            count+=2;
            if(Set.of(40,100,200).contains(count))results.put(key+"/"+count/2,json.valueToTree(a));
        }
        assertThrows(ChatException.class,()->history.prepare(user,id,"추천"));
        results.put("sql/"+key,List.of(prepare,validation,total));
        history.delete(user,id);
    }
    @Override @Test void evaluate() throws Exception {
        stats().setStatisticsEnabled(true);
        var data=json.readValue(Files.readString(Path.of("input.json")),Data.class);
        seed();
        v=4;
        assertEquals(data.genres(),genres);
        for(int w=0;w<=2;w++)for(boolean after:List.of(false,true))stale(w,after);
        contention();
        denied();
        for(int i=0;i<3;i++){
            timeout();
            sharedWait(false);
            sharedWait(true);
        }
        var t=data.traces().get("B-CA").get(6);
        for(int i=0;i<8;i++)changes(t,i);
        for(int i:List.of(1,2,-11,-12,-2))failure(t,i);
        for(var entry:data.traces().entrySet())replay(entry.getKey(),entry.getValue());
        Files.writeString(Path.of("times.json"),json.writeValueAsString(times));
        Files.writeString(Path.of("measure.json"),json.writeValueAsString(results));
    }
    public static void main(String[] args){
        var listener=new org.junit.platform.launcher.listeners.SummaryGeneratingListener();
        var request=org.junit.platform.launcher.core.LauncherDiscoveryRequestBuilder.request()
            .selectors(org.junit.platform.engine.discovery.DiscoverySelectors.selectMethod(Qa6P56.class,"evaluate")).build();
        org.junit.platform.launcher.core.LauncherFactory.create().execute(request,listener);
        listener.getSummary().printFailuresTo(new java.io.PrintWriter(System.out,true));
        if(listener.getSummary().getTestsSucceededCount()!=1 || listener.getSummary().getTotalFailureCount()!=0) System.exit(1);
    }
}
