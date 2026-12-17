import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.dto.ConversationDtos.Turn;
import com.example.recommend.chat.service.*;
import com.example.recommend.domain.*;
import com.example.recommend.repository.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import javax.sql.DataSource;
import org.springframework.context.annotation.*;
import org.springframework.orm.jpa.LocalContainerEntityManagerFactoryBean;
import tools.jackson.databind.json.JsonMapper;

/** Test-only probes. No application bootstrap, user configuration or live connectors. */
public class Qa5 {
    static final Map<String,Object> results = new LinkedHashMap<>();
    static final ThreadLocal<Sample> probe = new ThreadLocal<>();
    static class Sample {
        long begin, enter, exit;
        int reads;
    }
    static void check(boolean ok) { if (!ok) throw new AssertionError(results.keySet()); }
    static Qa5Provider provider;

    @Configuration(proxyBeanMethods=false)
    @Import(ExternalDiscoveryEnrichment.class)
    static class Config extends IsolatedChatSmoke.Config {
        @Bean @Primary AiClient localSdk() { return provider.client; }
        @Bean IsolatedStreamChatSmoke.FixtureTmdb tmdb() { return new IsolatedStreamChatSmoke.FixtureTmdb(); }
        @Override @Bean AiProperties properties() {
            var p = new AiProperties(); p.setEnabled(true); return p;
        }
        @Override @Bean LocalContainerEntityManagerFactoryBean entityManagerFactory(DataSource ds) {
            var factory = super.entityManagerFactory(ds);
            org.hibernate.resource.jdbc.spi.StatementInspector inspector = sql -> {
                var s = probe.get();
                if (s != null && sql.startsWith("select")) s.reads++;
                return sql;
            };
            factory.getJpaPropertyMap().put("hibernate.session_factory.statement_inspector", inspector);
            return factory;
        }
    }
    static long user(AnnotationConfigApplicationContext c, String name) {
        return c.getBean(UserRepository.class).saveAndFlush(User.builder().email(name+"@example.invalid")
                .nickname(name).password("fixture").build()).getId();
    }
    static final String REC = "\"route\":\"RECOMMEND\",\"mode\":\"NEW\",\"media\":\"ANY\",\"mediaSource\":null";
    static final String EXPLAIN = "\"route\":\"EXPLAIN\"";
    static void measure(ConversationService svc,long user,long room,String name,String question,int expected) {
        int start = provider.count();
        Turn turn = svc.reply(user,room,question);
        var bytes = provider.bytes(start);
        var usage = turn.usage();
        results.put(name,Map.of("calls",bytes.size(),"requestBytes",bytes,"mockUsage",usage,
                "cards",turn.messages().get(1).contents().size()));
        System.out.println(name+" "+results.get(name));
        check(bytes.size()==expected && usage.inputTokens()==10L*expected && usage.outputTokens()==3L*expected);
    }
    static void routes(AnnotationConfigApplicationContext c, ChatHistoryStore history, ConversationService svc) {
        long u=user(c,"routes"), room=history.create(u).id();
        long id=c.getBean(ContentRepository.class).saveAndFlush(Content.builder().title("우주 탐험")
                .type("MOVIE").genres("Science Fiction").overview("합성 우주 이야기").build()).getId();
        String choice="""
                {"recommendations":[{"contentId":%d,"evidence":[{"field":"GENRES","quote":"Science Fiction"}],"interpretation":"우주 이야기예요."}]}
                """.formatted(id);
        provider.plan("\"route\":\"GREETING\"");
        measure(svc,u,history.create(u).id(),"greet","안녕",1);
        provider.plan(EXPLAIN); provider.answer("영화 일반 설명입니다.");
        measure(svc,u,history.create(u).id(),"explain","누아르란 무엇이야?",2);
        provider.plan(REC); provider.answer(choice);
        measure(svc,u,room,"recommend","SF 영화 추천해줘",2);
        provider.plan(REC.replace("NEW","CONTINUE").replace("\"ANY\"","\"MOVIE\"").replace("null","\"영화\""));
        provider.tool(); provider.answer(choice);
        measure(svc,u,room,"continueTool","이번에는 영화만 추천해줘",3);
        provider.plan(REC.replace("RECOMMEND","PERSONALIZED"));
        measure(svc,u,history.create(u).id(),"personal","내 취향에 맞는 영화 추천해줘",1);
        provider.plan("\"route\":\"COLLECTION\",\"title\":\"별빛\"");
        measure(svc,u,history.create(u).id(),"external","별빛 시리즈 개봉순",1);
        var t=c.getBean(IsolatedStreamChatSmoke.FixtureTmdb.class);
        results.put("tmdb",List.of(t.searches,t.reads));
        check(t.searches==1 && t.reads==1);
        reject(svc,u,room,"AI_BUSY",0);
    }
    static void reject(ConversationService svc,long u,long room,String code,int expected) {
        int before=provider.count();
        try { svc.reply(u,room,"누아르란 무엇이야?"); throw new AssertionError(); }
        catch(ChatException e) {
            results.put(code,Map.of("calls",provider.count()-before,"code",e.code()));
            check(code.equals(e.code()) && provider.count()-before==expected);
        }
    }

    // Block after real limiter admission to keep the burst independent of provider speed.
    static void burst(ChatHistoryStore h, long u, long[] rooms, boolean same, int delay, int round) throws Exception {
        var p=new AiProperties(); p.setEnabled(true);
        var limiter=new ChatRequestLimiter(p);
        int capacity=same?1:4;
        var entered=new CountDownLatch(capacity);
        var gate=new CountDownLatch(1);
        var router=new ChatRouter(null,null,null,null,p) {
            @Override public ChatResponse reply(long user,List<AiMessage> ctx) {
                entered.countDown();
                try { gate.await(10,TimeUnit.SECONDS); }
                catch(InterruptedException ignored) { }
                throw ChatException.unavailable();
            }
        };
        var svc=new ConversationService(h,router,p,limiter) {
            @Override public Prepared prepare(long user,long room,String q) {
                var s=probe.get();
                s.enter=System.nanoTime();
                try {
                    if(delay>0) Thread.sleep(delay);
                    return super.prepare(user,room,q);
                } catch(InterruptedException e) { throw new AssertionError(e); }
                finally { s.exit=System.nanoTime(); }
            }
        };
        var streams=new ConversationStreams(svc,h,p);
        var pool=Executors.newFixedThreadPool(8);
        var barrier=new CyclicBarrier(8);
        var tasks=new ArrayList<Future<Map<String,Object>>>();
        try {
            for(long r:rooms) tasks.add(pool.submit(()->{
                var s=new Sample(); probe.set(s);
                String id=UUID.randomUUID().toString();
                barrier.await(5,TimeUnit.SECONDS);
                s.begin=System.nanoTime();
                boolean busy=false;
                try { streams.start(u,same?rooms[0]:r,id,"안녕"); }
                catch(ChatException e) { check(e.status()==429); busy=true; }
                finally { probe.remove(); }
                return Map.of("busy",busy,"waitUs",(s.enter-s.begin)/1000,"prepareUs",(s.exit-s.enter)/1000,
                        "startUs",(System.nanoTime()-s.begin)/1000,"selects",s.reads);
            }));
            var rows=new ArrayList<Map<String,Object>>();
            for(var task:tasks) rows.add(task.get(6,TimeUnit.SECONDS));
            check(entered.await(2,TimeUnit.SECONDS));
            check(rows.stream().filter(row->row.get("busy").equals(false)).count()==capacity);
            check(rows.stream().allMatch(row->row.get("selects").equals(2)));
            results.put((same?"same":"distinct")+delay+"-"+round,rows);
        } finally { gate.countDown(); streams.close(); pool.shutdownNow(); }
    }

    // Deterministic interleaving of two /messages callers that prepared the same room version.
    static void conflict(AnnotationConfigApplicationContext c,ChatHistoryStore h,ConversationService svc) {
        long u=user(c,"race"), room=h.create(u).id();
        var first=svc.prepare(u,room,"누아르란 무엇이야?");
        var second=svc.prepare(u,room,"누아르란 무엇이야?");
        int before=provider.count();
        for(int i=0;i<2;i++) { provider.plan(EXPLAIN); provider.answer("일반 설명입니다."); }
        svc.replyPrepared(u,room,first,new ChatTurnControl());
        check(provider.count()==before+2);
        try { svc.replyPrepared(u,room,second,new ChatTurnControl()); throw new AssertionError(); }
        catch(ChatException e) { check(e.code().equals("CHAT_CHANGED")); }
        check(provider.count()==before+4 && h.history(u,room,null).messages().size()==2);
        results.put("conflict",Map.of("calls",provider.count()-before,"savedPairs",1,"discardedCalls",2));
    }
    static void faults(AnnotationConfigApplicationContext c,ChatHistoryStore h,ConversationService svc) throws Exception {
        int initial=provider.count();
        long u=user(c,"faults"), room=h.create(u).id();
        provider.status(503);
        reject(svc,u,room,"AI_UNAVAILABLE",1);
        provider.status(200);
        provider.plan(REC); provider.answer("invalid");
        reject(svc,u,room,"AI_INVALID_RESPONSE",2);
        var done=new CountDownLatch(1);
        var p=c.getBean(AiProperties.class);
        var watched=new ConversationService(h,null,p,null) {
            @Override public Turn replyPrepared(long user,long r,Prepared prepared,ChatTurnControl control) {
                try { return svc.replyPrepared(user,r,prepared,control); }
                finally { done.countDown(); }
            }
        };
        var streams=new ConversationStreams(watched,h,p);
        try {
            int start=provider.count();
            provider.plan(EXPLAIN); provider.delay(1200);
            String id=UUID.randomUUID().toString();
            streams.start(u,room,id,"누아르란 무엇이야?");
            long deadline=System.nanoTime()+TimeUnit.SECONDS.toNanos(5);
            while(provider.count()==start && System.nanoTime()<deadline) Thread.sleep(5);
            long cancel=System.nanoTime();
            check(provider.count()==start+1 && streams.cancel(u,room,id).cancelled());
            long returned=System.nanoTime();
            check(done.await(5,TimeUnit.SECONDS));
            long finished=System.nanoTime();
            Thread.sleep(1300);
            check(provider.count()==start+1);
            results.put("cancel",Map.of("atCancel",1,"after",0,"cancelUs",(returned-cancel)/1000,
                    "untilWorkerReturnUs",(finished-cancel)/1000));
        } finally { streams.close(); }
        provider.delay(48000); provider.plan(EXPLAIN);
        long begin=System.nanoTime();
        reject(svc,u,room,"AI_TIMEOUT",1);
        results.put("timeoutMs",(System.nanoTime()-begin)/1000000);
        Thread.sleep(3500);
        check(provider.bytes(0).size()==provider.count() && provider.count()==initial+5);
        check(h.history(u,room,null).messages().isEmpty());
    }
    public static void main(String[] args) throws Exception {
        try(var local=new Qa5Provider(); var c=new AnnotationConfigApplicationContext()) {
            provider=local;
            c.getEnvironment().getPropertySources().remove("systemEnvironment");
            c.getEnvironment().getPropertySources().remove("systemProperties");
            c.register(Config.class); c.refresh();
            var h=c.getBean(ChatHistoryStore.class);
            var svc=c.getBean(ConversationService.class);
            routes(c,h,svc);
            long u=user(c,"burst");
            long[] rooms=new long[8];
            for(int i=0;i<8;i++) { rooms[i]=h.create(u).id(); svc.prepare(u,rooms[i],"안녕"); }
            for(int round=1;round<=3;round++) for(int delay:new int[]{0,25})
                for(boolean same:new boolean[]{false,true}) burst(h,u,rooms,same,delay,round);
            conflict(c,h,svc);
            faults(c,h,svc);
            Files.writeString(Path.of(args[0]),JsonMapper.builder().build().writeValueAsString(results));
        }
    }
}
