import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.domain.FranchiseContext;
import com.example.recommend.chat.service.*;
import com.example.recommend.chat.tmdb.*;
import com.example.recommend.config.JwtUtil;
import com.example.recommend.domain.*;
import com.example.recommend.repository.*;
import java.io.*;
import java.net.*;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.time.LocalDate;
import java.util.*;
import java.util.concurrent.*;
import org.springframework.context.annotation.*;
import org.springframework.web.context.support.StandardServletEnvironment;
import org.springframework.boot.web.server.servlet.context.AnnotationConfigServletWebServerApplicationContext;
import tools.jackson.databind.json.JsonMapper;

/** Real loopback HTTP/JWT/SSE/H2 and production router/store with fixture AI and TMDB. */
public final class IsolatedStreamChatSmoke {
    @Configuration(proxyBeanMethods=false)
    @Import({IsolatedHttpChatSmoke.Config.class, ConversationStreams.class, ExternalDiscoveryEnrichment.class})
    static class Config {
        @Bean @Primary StreamAi streamAi(IsolatedChatSmoke.ScriptedAi delegate) { return new StreamAi(delegate); }
        @Bean FixtureTmdb fixtureTmdb() { return new FixtureTmdb(); }
    }
    static final class FixtureTmdb extends TmdbCatalogTool {
        int searches, reads;
        FixtureTmdb() { super(new TmdbProperties(), null, null); }
        @Override public TmdbHttpClient.SearchResults<FranchiseContext.Choice> searchCollections(
                String title, TurnBudget budget, Duration reserve) {
            budget.claimTmdbSearch();
            searches++;
            int id = title.equals("별빛") ? 1 : 2;
            return new TmdbHttpClient.SearchResults<>(TmdbHttpClient.Status.FOUND,
                    List.of(new FranchiseContext.Choice(id, title + " Collection")));
        }
        @Override public TmdbHttpClient.SearchResults<TmdbHttpClient.CollectionPart> collectionParts(
                FranchiseContext.Choice choice, TurnBudget budget, Duration reserve) {
            budget.claimTmdbCollection();
            reads++;
            var parts = new ArrayList<TmdbHttpClient.CollectionPart>();
            parts.add(part(3, "먼 예정작", LocalDate.of(2199, 12, 1)));
            if (choice.id() == 1) parts.add(part(1, "개봉작", LocalDate.of(2020, 1, 1)));
            parts.add(part(2, "가까운 예정작", LocalDate.of(2199, 1, 2)));
            return new TmdbHttpClient.SearchResults<>(TmdbHttpClient.Status.FOUND, parts);
        }
        private static TmdbHttpClient.CollectionPart part(int id, String title, LocalDate release) {
            return new TmdbHttpClient.CollectionPart(new ExternalWorkReference(TmdbMetadata.Media.MOVIE, id, title, release), "", "");
        }
    }
    static final class StreamAi implements AiClient {
        final IsolatedChatSmoke.ScriptedAi delegate;
        volatile CountDownLatch entered = new CountDownLatch(0), release = new CountDownLatch(0);
        volatile boolean blocked, interrupted;
        StreamAi(IsolatedChatSmoke.ScriptedAi delegate) { this.delegate = delegate; }
        public com.example.recommend.chat.dto.ChatResponse reply(List<AiMessage> context) { throw new AssertionError(); }
        void block() { entered=new CountDownLatch(1);release=new CountDownLatch(1);blocked=true;interrupted=false; }
        public ChatPlan classify(List<AiMessage> context,TurnBudget budget) {
            if(blocked) {
                entered.countDown();
                // Simulate an upstream operation that ignores/clears the Java interrupt.
                while(release.getCount()>0) try { release.await(); } catch(InterruptedException error) { interrupted=true; }
                blocked=false;
            }
            String current = context.get(context.size() - 1).text();
            if (current.equals("별빛 시리즈 개봉순") || current.equals("달빛 시리즈 개봉순")) {
                return ChatPlan.single(new ChatIntent(ChatIntent.Route.COLLECTION, ChatIntent.Media.ANY,
                        current.split(" ", 2)[0], null, null));
            }
            return delegate.classify(context,budget);
        }
        public CatalogSelection recommendWithTools(List<AiMessage> c,CatalogTools t,TurnBudget b) {
            return delegate.recommendWithTools(c,t,b);
        }
    }
    private static final JsonMapper JSON=JsonMapper.builder().build();
    private static HttpClient http;
    private static String base;
    private static int assertions, requests;
    private static void check(boolean ok) { assertions++;if(!ok)throw new AssertionError("check "+assertions); }
    private static HttpResponse<InputStream> send(String method,String path,String token,String body) throws Exception {
        requests++;
        var b=HttpRequest.newBuilder(URI.create(base+path)).timeout(Duration.ofSeconds(8));
        if(token!=null)b.header("Authorization","Bearer "+token);
        if(body!=null)b.header("Content-Type","application/json");
        b.header("Origin",base);
        return http.send(b.method(method,body==null?HttpRequest.BodyPublishers.noBody():HttpRequest.BodyPublishers.ofString(body))
                .build(),HttpResponse.BodyHandlers.ofInputStream());
    }
    private static String body(HttpResponse<InputStream> response,int expected) throws Exception {
        try(var in=response.body()) { check(response.statusCode()==expected);return new String(in.readNBytes(131072),StandardCharsets.UTF_8); }
    }
    private static String frame(BufferedReader in) throws Exception {
        StringBuilder b=new StringBuilder();String line;
        while((line=in.readLine())!=null) { if(line.isEmpty()&&b.length()>0)return b.toString();b.append(line).append('\n'); }
        return b.toString();
    }
    private static String until(BufferedReader in,String event) throws Exception {
        StringBuilder all=new StringBuilder();
        for(int i=0;i<90;i++) {String f=frame(in);all.append(f);if(f.contains("event:"+event))return all.toString();if(f.isEmpty())break;}
        throw new AssertionError("Missing "+event);
    }
    private static String question="{\"message\":\"SF 영화 추천해줘\"}";
    private static void controlChecks() throws Exception {
        var cancelled=new ChatTurnControl();cancelled.cancel();
        try { cancelled.commit(()->1);throw new AssertionError(); } catch(CancellationException expected) {check(true);}
        var committed=new ChatTurnControl();check(committed.commit(()->7)==7);check(!committed.cancel());
        var entered=new CountDownLatch(1);var release=new CountDownLatch(1);var control=new ChatTurnControl();
        var pool=Executors.newFixedThreadPool(2);
        try {
            var save=pool.submit(()->control.commit(()->{entered.countDown();try {release.await();}catch(InterruptedException e){throw new AssertionError();}return 1;}));
            check(entered.await(2,TimeUnit.SECONDS));var cancel=pool.submit(control::cancel);
            release.countDown();check(save.get(2,TimeUnit.SECONDS)==1);check(!cancel.get(2,TimeUnit.SECONDS));
        } finally {release.countDown();pool.shutdownNow();}
    }
    private static void franchiseCards(String token, String foreign, FixtureTmdb tmdb) throws Exception {
        for (String title : List.of("별빛", "달빛")) {
            long room = JSON.readTree(body(send("POST", "/api/chat/rooms", token, null), 201)).path("id").asLong();
            String root = "/api/chat/rooms/" + room;
            String question = JSON.writeValueAsString(Map.of("message", title + " 시리즈 개봉순"));
            var response = send("POST", root + "/streams/" + UUID.randomUUID(), token, question);
            check(response.statusCode() == 200);
            tools.jackson.databind.JsonNode assistant;
            try (var reader = new BufferedReader(new InputStreamReader(response.body(), StandardCharsets.UTF_8))) {
                String events = until(reader, "completed");
                var payload = events.lines().filter(line -> line.startsWith("data:")).reduce((first, last) -> last).orElseThrow();
                assistant = JSON.readTree(payload.substring(5)).path("messages").get(1);
            }
            var display = assistant.path("recommendation");
            check(display.path("releaseOrdered").asBoolean());
            check(display.path("works").isArray() && display.path("works").size() == (title.equals("별빛") ? 1 : 0));
            var upcoming = display.path("upcoming");
            check(upcoming.size() == 2 && upcoming.get(0).path("title").asString().equals("가까운 예정작"));
            check(upcoming.get(0).path("releaseDate").asString().equals("2199-01-02"));
            check(upcoming.get(0).path("sourceUrl").asString().equals("https://www.themoviedb.org/movie/2"));
            check(display.path("note").asString().contains("변경될 수 있어요"));
            var fromHistory = JSON.readTree(body(send("GET", root + "/messages", token, null), 200)).path("messages").get(1);
            check(assistant.equals(fromHistory));
            body(send("GET", root + "/messages", foreign, null), 404);
        }
        check(tmdb.searches == 2 && tmdb.reads == 2);
    }
    public static void main(String[] args) throws Exception {
        controlChecks();
        try(var context=new AnnotationConfigServletWebServerApplicationContext()) {
            var env=new StandardServletEnvironment();env.getPropertySources().remove("systemEnvironment");env.getPropertySources().remove("systemProperties");
            context.setEnvironment(env);context.register(Config.class);context.refresh();
            base="http://127.0.0.1:"+context.getWebServer().getPort();
            if(args.length==3) {
                // Optional loopback nginx test: publish the ephemeral upstream port, then await readiness.
                var ready=Path.of(args[2]);Files.writeString(ready,String.valueOf(context.getWebServer().getPort()));
                long deadline=System.nanoTime()+TimeUnit.SECONDS.toNanos(15);
                while(!Files.exists(Path.of(args[2]+".go"))) {
                    if(System.nanoTime()>deadline)throw new AssertionError("Proxy startup timed out");
                    Thread.sleep(10);
                }
                check(args[1].matches("http://127\\.0\\.0\\.1:[0-9]{1,5}"));base=args[1];
            }
            http=HttpClient.newBuilder().proxy(new IsolatedHttpChatSmoke.DirectProxy()).connectTimeout(Duration.ofSeconds(2)).build();
            var users=context.getBean(UserRepository.class);var fake=context.getBean(StreamAi.class);
            var owner=users.saveAndFlush(User.builder().email("stream-owner@example.invalid").nickname("stream-owner").password("fixture").build());
            var other=users.saveAndFlush(User.builder().email("stream-other@example.invalid").nickname("stream-other").password("fixture").build());
            fake.delegate.content=context.getBean(ContentRepository.class).saveAndFlush(Content.builder()
                    .title("우주 탐험").type("MOVIE").genres("Science Fiction").overview("공개 합성 우주 이야기")
                    .releaseDate(LocalDate.of(2024, 1, 1)).posterUrl("https://image.tmdb.org/t/p/w500/fixture.jpg").build()).getId();
            var jwt=context.getBean(JwtUtil.class);
            String token=jwt.generateToken(owner.getEmail(),owner.getId(),owner.getTokenVersion());
            String foreign=jwt.generateToken(other.getEmail(),other.getId(),other.getTokenVersion());
            long room=JSON.readTree(body(send("POST","/api/chat/rooms",token,null),201)).get("id").asLong();
            String root="/api/chat/rooms/"+room, id=UUID.randomUUID().toString(), path=root+"/streams/"+id;
            body(send("POST",path,null,question),401);body(send("POST",path,"invalid-jwt",question),401);
            body(send("POST",path,foreign,question),404);body(send("DELETE",path,foreign,null),404);
            body(send("DELETE",path,null,null),401);body(send("POST",root+"/streams/bad",token,question),400);
            body(send("POST",path,token,"{\"message\":\" \"}"),400);
            body(send("POST",path,token,"{\"message\":\"hi\",\"userId\":9}"),400);
            check(fake.delegate.classifications==0);
            var response=send("POST",path,token,question);check(response.statusCode()==200);
            check(response.headers().firstValue("content-type").orElse("").contains("text/event-stream"));
            check(response.headers().firstValue("cache-control").orElse("").contains("no-store"));
            tools.jackson.databind.JsonNode completedMessages;
            try(var reader=new BufferedReader(new InputStreamReader(response.body(),StandardCharsets.UTF_8))) {
                String events=until(reader,"completed");check(events.contains("event:started"));check(events.contains("generating"));check(events.contains("saving"));
                check(events.contains("\"catalogGrounded\":true"));check(events.contains("\"id\":"+fake.delegate.content));
                var payload = events.lines().filter(line -> line.startsWith("data:")).reduce((first, last) -> last).orElseThrow();
                completedMessages = JSON.readTree(payload.substring(5)).path("messages");
                var assistant = completedMessages.get(1);
                var recommendation = assistant.path("recommendation");
                var work = recommendation.path("works").get(0);
                check(recommendation.path("summary").asString().contains("1편"));
                check(work.path("contentId").asLong()==fake.delegate.content && work.path("year").asInt()==2024);
                check(work.path("title").asString().equals("우주 탐험") && !work.path("reason").asString().isBlank());
                check(work.path("overview").asString().equals("공개 합성 우주 이야기"));
                check(assistant.path("contents").get(0).path("posterUrl").asString().endsWith("/fixture.jpg"));
                check(!completedMessages.get(0).has("recommendation"));
                check(reader.readLine()==null); // Async completion goes through real security filters.
            }
            check(JSON.readTree(body(send("GET",root+"/messages",token,null),200)).get("messages").equals(completedMessages));
            body(send("DELETE",path,token,null),404);
            int classified = fake.delegate.classifications;
            body(send("POST",path,foreign,question),404);
            var replay = send("POST",path,token,question);
            check(JSON.readTree(body(replay,409)).path("code").asString().equals("CHAT_CHANGED"));
            int stored = JSON.readTree(body(send("GET",root+"/messages",token,null),200)).path("messages").size();
            check(stored==2 && fake.delegate.classifications==classified);
            // Existing JSON API remains available.
            check(JSON.readTree(body(send("POST",root+"/messages",token,question),200)).get("messages").size()==2);
            int before=fake.delegate.recommendations;
            fake.block();path=root+"/streams/"+UUID.randomUUID();
            response=send("POST",path,token,question);check(response.statusCode()==200);
            try(var reader=new BufferedReader(new InputStreamReader(response.body(),StandardCharsets.UTF_8))) {
                until(reader,"started");check(fake.entered.await(2,TimeUnit.SECONDS));
                check(until(reader,"heartbeat").contains("event:progress"));
                body(send("POST",root+"/streams/"+UUID.randomUUID(),token,question),429);
                body(send("DELETE",path,foreign,null),404);
                check(JSON.readTree(body(send("DELETE",path,token,null),200)).get("cancelled").asBoolean());
                check(until(reader,"cancelled").contains("CHAT_CANCELLED"));
                fake.release.countDown();
            } finally {fake.release.countDown();}
            for(int i=0;i<100&&!fake.interrupted;i++)Thread.sleep(10);
            check(fake.interrupted);
            check(JSON.readTree(body(send("GET",root+"/messages",token,null),200)).get("messages").size()==4);
            // Wait for worker exit; cleared interrupts must not allow another tool/model operation.
            Thread.sleep(100);
            check(fake.delegate.recommendations==before);
            fake.delegate.mode="FABRICATE";
            response=send("POST",root+"/streams/"+UUID.randomUUID(),token,question);
            try(var reader=new BufferedReader(new InputStreamReader(response.body(),StandardCharsets.UTF_8))) {
                String events=until(reader,"error");check(events.contains("AI_INVALID_RESPONSE"));check(!events.contains("event:completed"));
            }
            check(JSON.readTree(body(send("GET",root+"/messages",token,null),200)).get("messages").size()==4);
            // Server deadline cancels further operations even if the provider ignores interruption.
            before=fake.delegate.recommendations;
            fake.delegate.mode="RECOMMEND";fake.block();
            context.getBean(AiProperties.class).setTimeoutSeconds(1);
            response=send("POST",root+"/streams/"+UUID.randomUUID(),token,question);
            try(var reader=new BufferedReader(new InputStreamReader(response.body(),StandardCharsets.UTF_8))) {
                check(fake.entered.await(2,TimeUnit.SECONDS));
                check(until(reader,"error").contains("AI_TIMEOUT"));
            } finally {fake.release.countDown();}
            Thread.sleep(100);
            check(fake.interrupted);check(fake.delegate.recommendations==before);
            check(JSON.readTree(body(send("GET",root+"/messages",token,null),200)).get("messages").size()==4);
            context.getBean(AiProperties.class).setTimeoutSeconds(20);
            // A transport disconnect is detected by a heartbeat, without a cancel endpoint call.
            fake.block();response=send("POST",root+"/streams/"+UUID.randomUUID(),token,question);
            try(var reader=new BufferedReader(new InputStreamReader(response.body(),StandardCharsets.UTF_8))) {
                until(reader,"started");check(fake.entered.await(2,TimeUnit.SECONDS));
            }
            for(int i=0;i<700&&!fake.interrupted;i++)Thread.sleep(10);
            check(fake.interrupted);fake.release.countDown();Thread.sleep(100);
            check(fake.delegate.recommendations==before);
            check(JSON.readTree(body(send("GET",root+"/messages",token,null),200)).get("messages").size()==4);
            fake.delegate.mode="ERROR";
            path=root+"/streams/"+UUID.randomUUID();
            response=send("POST",path,token,question);
            try(var reader=new BufferedReader(new InputStreamReader(response.body(),StandardCharsets.UTF_8))) {check(until(reader,"error").contains("AI_UNAVAILABLE"));}
            check(JSON.readTree(body(send("GET",root+"/messages",token,null),200)).get("messages").size()==4);
            fake.delegate.mode="RECOMMEND";
            response=send("POST",path,token,question);
            check(response.statusCode()==200);
            try(var reader=new BufferedReader(new InputStreamReader(response.body(),StandardCharsets.UTF_8))) {
                var payload=until(reader,"completed").lines().filter(line -> line.startsWith("data:"))
                        .reduce((first,last)->last).orElseThrow();
                var retry=JSON.readTree(payload.substring(5)).path("messages");
                var history=JSON.readTree(body(send("GET",root+"/messages",token,null),200)).path("messages");
                check(history.size()==6 && retry.size()==2);
                check(history.get(4).equals(retry.get(0)) && history.get(5).equals(retry.get(1)));
            }
            franchiseCards(token, foreign, context.getBean(FixtureTmdb.class));
            var result=Map.of("status","PASS","assertions",assertions,"httpRequests",requests,"externalCalls",0);
            Files.writeString(Path.of(args[0]),JSON.writeValueAsString(result));
        }
    }
}
