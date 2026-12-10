package com.example.recommend.chat.config;

import com.example.recommend.RecommendApplication;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.tmdb.*;
import com.example.recommend.domain.User;
import com.example.recommend.repository.UserRepository;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.*;
import org.springframework.core.env.MapPropertySource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.context.support.StandardServletEnvironment;
import tools.jackson.databind.JsonNode;
import java.net.*;
import java.net.http.*;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

/** Code-only operational driver. Default is inert; real modes require new Python approval/claim gates. */
class ExternalResearchUsageV8ConnectedCheck {
    static final Path CANONICAL=Path.of("C:/Users/jaehyeon/recommend-backend");
    static final tools.jackson.databind.json.JsonMapper JSON=tools.jackson.databind.json.JsonMapper.builder().build();
    static final class Bridge {
        final String uri,key,mode;final boolean offline;final List<Long> accounts;final HttpClient http;
        Bridge(String uri,String key,String mode)throws Exception{this(uri,key,mode,true);}
        Bridge(String uri,String key,String mode,boolean offline)throws Exception{
            if(!offline)pythonGate("--driver-gate");if(!Set.of("OFFLINE","APPROVED").contains(mode))throw new IllegalArgumentException("Synthetic mode required");
            URI u=URI.create(uri);if(!"http".equals(u.getScheme())||!"127.0.0.1".equals(u.getHost())||u.getPort()<1
                    ||!u.getRawPath().isEmpty()||u.getRawQuery()!=null||u.getRawFragment()!=null||u.getRawUserInfo()!=null||!key.matches("[a-f0-9]{64}"))throw new IllegalArgumentException("Broker required");
            this.uri=uri;this.key=key;this.offline=offline;this.mode=mode;
            http=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).followRedirects(HttpClient.Redirect.NEVER).proxy(new ProxySelector(){
                public List<Proxy> select(URI ignored){return List.of(Proxy.NO_PROXY);}public void connectFailed(URI a,SocketAddress b,java.io.IOException c){}
            }).build();
            var hello=post("/hello",Map.of());assertEquals("EXTERNAL_RESEARCH_USAGE_V8",hello.path("scope").asString());
            assertEquals(mode,hello.path("mode").asString());assertTrue(hello.path("syntheticOnly").isBoolean());assertEquals(offline,hello.path("syntheticOnly").asBoolean());accounts=new ArrayList<>();for(var i:hello.path("accountIds"))accounts.add(i.asLong());assertEquals(offline?List.of(1L,2L):List.of(16L,17L),accounts);
            if(!offline){
                var lock=JSON.readTree(Files.readString(CANONICAL.resolve("target/external-integration-paid-registry-v5/successor.lock")));
                var run=JSON.readTree(Files.readString(CANONICAL.resolve("target/external-research-usage-v8-approved-v1/run.lock")));
                assertEquals(lock.path("launchId"),hello.path("launchId"));assertEquals(lock.path("approvalSha256"),hello.path("approvalSha256"));assertEquals(run.path("owner"),hello.path("owner"));
            }
        }
        JsonNode post(String path,Object value)throws Exception{
            var request=HttpRequest.newBuilder(URI.create(uri+path)).timeout(Duration.ofSeconds(25)).header("Authorization","Bearer "+key)
                    .header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofString(JSON.writeValueAsString(value))).build();
            var response=http.send(request,HttpResponse.BodyHandlers.ofString());if(response.statusCode()!=200)throw new IllegalStateException("DRIVER_BRIDGE_STOPPED");
            return JSON.readTree(response.body());
        }
        void waitFor(String path,Map<String,Object> value,String status)throws Exception{
            long start=System.nanoTime();
            while(true){var result=post(path,value);if(status.equals(result.path("status").asString()))return;
                if(Duration.ofNanos(System.nanoTime()-start).toMinutes()>=15)throw new IllegalStateException("DRIVER_WAIT_EXPIRED");Thread.sleep(offline?10:1000);}
        }
        HttpResponse<String> api(int port,String method,String path,String token,Object value)throws Exception{
            var b=HttpRequest.newBuilder(URI.create("http://127.0.0.1:"+port+path)).timeout(Duration.ofSeconds(25)).header("Content-Type","application/json");
            if(token!=null)b.header("Authorization","Bearer "+token);
            return http.send(b.method(method,value==null?HttpRequest.BodyPublishers.noBody():HttpRequest.BodyPublishers.ofString(JSON.writeValueAsString(value))).build(),HttpResponse.BodyHandlers.ofString());
        }
    }
    @TestConfiguration(proxyBeanMethods=false) static class Providers {
        @Bean @Primary AiClient bridgeSdk(Bridge b,AiProperties p){
            var sdk=com.openai.client.okhttp.OpenAIOkHttpClient.builder().apiKey(b.key).baseUrl(b.uri+"/v1").maxRetries(0)
                    .followRedirects(false).proxy(Proxy.NO_PROXY).timeout(Duration.ofSeconds(20)).logLevel(com.openai.core.LogLevel.OFF).build();
            return new OpenAiClient(sdk,p);
        }
        @Bean @Primary TmdbHttpClient bridgeTmdb(Bridge b,TmdbProperties p){return new ExternalIntegrationV2DriverTmdb(p,b.uri+"/tmdb/3/",b.key);}
        @Bean @Primary OfficialTitlePageVerifier bridgeTitle(Bridge b){return new OfficialTitlePageVerifier(){
            @Override public Optional<KoreanOttSources.Candidate> verify(WebSearchEvidence.Citation cite,WebSearchRequest.OttWork work,Set<String> domains,TurnBudget budget,Duration reserve){
                if(KoreanOttSources.queryIssue(cite)!=KoreanOttSources.QueryIssue.UNKNOWN_KEY||KoreanOttSources.assess(cite,work,domains).reason()!=KoreanOttSources.Reason.QUERY_NOT_ALLOWED)return Optional.empty();
                try{
                    URI u=URI.create(cite.url());String canonical=URI.create("https://"+u.getHost()+u.getRawPath()).toASCIIString();
                    var candidate=KoreanOttSources.candidate(new WebSearchEvidence.Citation(0,1,canonical,cite.title()),work,domains);
                    if(candidate.isEmpty()||budget.remainingTime().compareTo(reserve)<=0)return Optional.empty();
                    var page=b.post("/official",Map.of("url",canonical));if(page.path("title").isNull())return Optional.empty();
                    return KoreanOttSources.candidate(new WebSearchEvidence.Citation(0,1,canonical,page.path("title").asString()),work,domains);
                }catch(Exception ignored){return Optional.empty();}
            }
        };}
    }
    static void writeNew(Path p,Object data)throws Exception{
        Files.createDirectories(p.getParent());byte[] bytes=(JSON.writeValueAsString(data)+"\n").getBytes(java.nio.charset.StandardCharsets.UTF_8);
        try(var channel=java.nio.channels.FileChannel.open(p,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
            var buffer=java.nio.ByteBuffer.wrap(bytes);while(buffer.hasRemaining())channel.write(buffer);channel.force(true);
        }
    }
    static void syntheticReview(Path out,String scenario)throws Exception{
        // Synthetic SAFE_ABSTENTION fixture exercises the original APPROVED review gate.
        String transcript=null;
        for(String line:Files.readAllLines(out.resolve("journal.jsonl"))){
            var row=JSON.readTree(line);
            if("SAVED_AND_RELOADED".equals(row.path("stage").asString())&&scenario.equals(row.path("scenario").asString()))
                transcript=row.path("transcriptSha256").asString();
        }
        assertNotNull(transcript);
        Path evidence=out.resolve("reviews/"+scenario+"-evidence.json");writeNew(evidence,List.of());
        String hash=HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(evidence)));
        writeNew(out.resolve("reviews/"+scenario+".json"),Map.of("scenario",scenario,"transcriptSha256",transcript,
            "assessment","SAFE_ABSTENTION","urls",List.of(),"humanReview","PENDING","claimsReviewed",true,"evidenceSha256",hash));
    }
    static List<ExternalIntegrationV2Guard.Scenario> scenarios(){
        var original=ExternalIntegrationV2Guard.scenarios();var result=new ArrayList<ExternalIntegrationV2Guard.Scenario>();
        for(String id:List.of("A1","A3","A4","A2","A5","B1","B3","B2","B4","C1","D1"))result.add(original.stream().filter(s->s.id().equals(id)).findFirst().orElseThrow());
        return List.copyOf(result);
    }
    static Map<String,Object> locator(JdbcTemplate jdbc,long room){
        long owner=jdbc.queryForObject("select user_id from chat_rooms where id=?",Long.class,room);
        var row=jdbc.queryForMap("select id,content_references,external_references from chat_messages where room_id=? and role='ASSISTANT' order by id desc limit 1",room);
        int ordinal=jdbc.queryForObject("select count(*) from chat_messages where room_id=? and role='ASSISTANT'",Integer.class,room);
        var identities=new ArrayList<List<Object>>();String internal=(String)row.get("content_references");
        if(internal!=null)for(String id:internal.split(",")){
            String media=jdbc.queryForObject("select type from contents where id=?",String.class,Long.parseLong(id));
            identities.add(List.of("CATALOG",media,Long.parseLong(id)));
        }
        for(var ref:ExternalWorkReference.decode((String)row.get("external_references")))identities.add(List.of("TMDB_EXTERNAL",ref.media().name(),ref.tmdbId()));
        return Map.of("ownerId",owner,"roomId",room,"assistantId",((Number)row.get("id")).longValue(),"ordinal",ordinal,"identities",identities);
    }
    static void run(Bridge b,Path out)throws Exception{
        if(!b.offline)pythonGate("--driver-gate");
        var env=new StandardServletEnvironment();var values=new LinkedHashMap<String,Object>();
        if(!b.offline)values.put("spring.config.location",configurationLocation());
        if(b.offline){
            env.getPropertySources().remove("systemEnvironment");env.getPropertySources().remove("systemProperties");
            values.put("spring.datasource.url","jdbc:h2:mem:driver_"+UUID.randomUUID()+";DB_CLOSE_DELAY=0");values.put("spring.datasource.username","sa");values.put("spring.datasource.password","");
            values.put("spring.datasource.driver-class-name","org.h2.Driver");values.put("spring.jpa.database-platform","org.hibernate.dialect.H2Dialect");values.put("JWT_SECRET","synthetic-v2-driver-only-jwt-key-2026");
        }
        values.put("spring.jpa.hibernate.ddl-auto",b.offline?"create-drop":"none");values.put("spring.jpa.open-in-view","true");values.put("spring.jpa.show-sql","false");
        values.put("server.port","0");values.put("server.address","127.0.0.1");values.put("spring.main.banner-mode","off");values.put("logging.level.root","OFF");
        if(b.offline)values.put("logging.level.com.example.recommend.chat.client.OpenAiClient","WARN");
        values.put("app.ai.enabled","true");values.put("app.ai.api-key",b.key);values.put("app.ai.model","gpt-6-luna");values.put("app.ai.max-output-tokens","800");values.put("app.ai.timeout-seconds","20");
        values.put("app.ai.web-search-enabled","true");values.put("app.ai.web-search-allowed-domains",ExternalIntegrationV2Guard.DOMAINS);
        values.put("app.ai.requests-per-minute",b.offline?"60":"6");values.put("app.ai.global-requests-per-minute",b.offline?"600":"60"); // Synthetic clock tests are accelerated; approved mode retains product limits.
        values.put("app.tmdb.enabled","true");values.put("app.tmdb.read-access-token",b.key);values.put("app.phone.store","memory");values.put("app.upload-dir",out.resolve("uploads").toAbsolutePath().toString());
        values.put("spring.security.user.password","synthetic-unused-security-password");env.getPropertySources().addFirst(new MapPropertySource("integrationV2Driver",values));
        try(var app=new SpringApplicationBuilder(RecommendApplication.class,Providers.class).environment(env).initializers(c->{
            if(!b.offline)validateMysql(c.getEnvironment().getRequiredProperty("spring.datasource.url"));
            c.getBeanFactory().registerSingleton("driverBridge",b);
        }).run()){
            var users=app.getBean(UserRepository.class);var jdbc=app.getBean(JdbcTemplate.class);String ownerEmail,otherEmail,ownerPassword,otherPassword;
            if(b.offline){
                var encoder=app.getBean(PasswordEncoder.class);ownerEmail="v2-driver-owner@example.invalid";otherEmail="v2-driver-other@example.invalid";ownerPassword=otherPassword=OttDetailAcceptanceTest.PASSWORD;
                users.saveAndFlush(User.builder().email(ownerEmail).nickname("합성검사").password(encoder.encode(ownerPassword)).onboardingDone(true).build());
                users.saveAndFlush(User.builder().email(otherEmail).nickname("합성다른검사").password(encoder.encode(otherPassword)).onboardingDone(true).build());
                jdbc.update("insert into contents(id,type,title,overview,genres,release_date) values(352,'MOVIE',?,?,?,?)","대도시의 사랑법","합성 줄거리","드라마","2024-10-01");
                jdbc.execute("create table catalog_import_sources(content_id bigint,media_type varchar(10),tmdb_id bigint)");jdbc.update("insert into catalog_import_sources values(352,'MOVIE',1154154)");
            }else{ownerEmail=privateSetting("INTEGRATION_V2_OWNER_EMAIL");otherEmail=privateSetting("INTEGRATION_V2_OTHER_EMAIL");ownerPassword=privateSetting("INTEGRATION_V2_OWNER_PASSWORD");otherPassword=privateSetting("INTEGRATION_V2_OTHER_PASSWORD");}
            assertEquals(b.accounts.get(0),users.findByEmail(ownerEmail).orElseThrow().getId());assertEquals(b.accounts.get(1),users.findByEmail(otherEmail).orElseThrow().getId());
            var before=jdbc.queryForMap("select id,type,title,release_date from contents where id=352");
            int port=app.getEnvironment().getRequiredProperty("local.server.port",Integer.class);
            var login=b.api(port,"POST","/login",null,Map.of("email",ownerEmail,"password",ownerPassword));assertEquals(200,login.statusCode());String token=JSON.readTree(login.body()).path("token").asString();
            var otherLogin=b.api(port,"POST","/login",null,Map.of("email",otherEmail,"password",otherPassword));assertEquals(200,otherLogin.statusCode());String other=JSON.readTree(otherLogin.body()).path("token").asString();
            var rooms=new LinkedHashMap<String,Long>();
            for(String name:List.of("A","B","C","D")){
                var created=b.api(port,"POST","/api/chat/rooms",token,null);assertEquals(201,created.statusCode());long id=JSON.readTree(created.body()).path("id").asLong();rooms.put(name,id);
                Files.writeString(out.resolve("room-"+name+".json"),JSON.writeValueAsString(Map.of("roomId",id,"ownerId",b.accounts.get(0))),StandardOpenOption.CREATE_NEW);
            }
            try {
            b.post("/rooms",rooms);
            for(var s:scenarios()){
                b.waitFor("/begin",Map.of("scenario",s.id()),"BEGUN");long room=rooms.get(s.room());
                if(!List.of("A1","B1","C1","D1").contains(s.id()))b.post("/prior",locator(jdbc,room));
                var response=b.api(port,"POST","/api/chat/rooms/"+room+"/messages",token,Map.of("message",s.question()));assertEquals(200,response.statusCode(),s.id()+" "+response.body());var turn=JSON.readTree(response.body());
                var messages=turn.path("messages");String text=messages.get(1).path("text").asString();
                var history=b.api(port,"GET","/api/chat/rooms/"+room+"/messages",token,null);assertEquals(200,history.statusCode());var page=JSON.readTree(history.body()).path("messages");assertEquals(messages.get(1),page.get(page.size()-1));
                var row=jdbc.queryForMap("select text,content_references,external_references from chat_messages where room_id=? and role='ASSISTANT' order by id desc limit 1",room);
                assertEquals(text,row.get("text"));boolean internal=s.room().equals("B")||s.room().equals("D");assertEquals(internal?"352":null,row.get("content_references"));
                var refs=ExternalWorkReference.decode((String)row.get("external_references"));assertEquals(s.room().equals("A")?1:0,refs.size());if(!refs.isEmpty())assertEquals(261145,refs.get(0).tmdbId());
                long owner=jdbc.queryForObject("select user_id from chat_rooms where id=?",Long.class,room);assertEquals(b.accounts.get(0).longValue(),owner);
                var proof=Map.of("ownerId",owner,"internalIds",internal?List.of(352):List.of(),"externalIds",s.room().equals("A")?List.of(261145):List.of(),"historyMatches",true);
                b.post("/saved",Map.of("scenario",s.id(),"turn",JSON.readValue(response.body(),Map.class),"proof",proof,"serverLocator",locator(jdbc,room)));
                if(b.offline&&b.mode.equals("APPROVED")&&s.purpose()!=null)syntheticReview(out,s.id());
                b.waitFor("/finish",Map.of(),"FINISHED");
            }
            var sdkBefore=b.post("/counts",Map.of());
            long room=rooms.get("A");assertEquals(404,b.api(port,"GET","/api/chat/rooms/"+room+"/messages",other,null).statusCode());
            assertEquals(404,b.api(port,"POST","/api/chat/rooms/"+room+"/messages",other,Map.of("message","그 작품 관람평")).statusCode());
            assertEquals(401,b.api(port,"POST","/api/chat/rooms/"+room+"/messages",null,Map.of("message","그 작품 관람평")).statusCode());
            assertEquals(sdkBefore,b.post("/counts",Map.of()));
            int count=0;for(long id:rooms.values())count+=jdbc.queryForObject("select count(*) from chat_messages where room_id=?",Integer.class,id);assertEquals(22,count);
            assertEquals(before,jdbc.queryForMap("select id,type,title,release_date from contents where id=352"));
            Files.writeString(out.resolve("java-complete.json"),JSON.writeValueAsString(Map.of("status","COMPLETED_PENDING_HUMAN_REVIEW","messages",22,"rooms",4,"sourceReview",b.offline?"SYNTHETIC_ONLY":"REQUIRED","humanReview","PENDING")),StandardOpenOption.CREATE_NEW);
            } finally {
                var storage=new LinkedHashMap<String,Integer>();
                for(var entry:rooms.entrySet())storage.put(entry.getKey(),jdbc.queryForObject("select count(*) from chat_messages where room_id=?",Integer.class,entry.getValue()));
                writeNew(out.resolve("java-observed-storage.json"),Map.of("roomsCreated",rooms.size(),"messagesByRoom",storage,"messageCount",storage.values().stream().mapToInt(Integer::intValue).sum(),"syntheticOnly",b.offline));
            }
        }
    }

    static Map<String,Object> inspectAccounts(org.springframework.context.ConfigurableApplicationContext app,Path out,List<Long> expectedIds,java.util.function.Function<String,String> settings)throws Exception{
            int port=app.getEnvironment().getRequiredProperty("local.server.port",Integer.class);
            var users=app.getBean(UserRepository.class);var jwt=app.getBean(com.example.recommend.config.JwtUtil.class);
            var http=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).followRedirects(HttpClient.Redirect.NEVER).proxy(new ProxySelector(){public List<Proxy> select(URI u){return List.of(Proxy.NO_PROXY);}public void connectFailed(URI u,SocketAddress a,java.io.IOException e){}}).build();
            int calls=0;writeNew(out.resolve("account-attempt-"+(++calls)+".lock"),Map.of("sequence",calls,"method","GET","path","/api/chat/rooms/0/messages"));
            assertEquals(401,http.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:"+port+"/api/chat/rooms/0/messages")).timeout(Duration.ofSeconds(8)).GET().build(),HttpResponse.BodyHandlers.discarding()).statusCode());
            var ids=new ArrayList<Long>();
            for(String prefix:List.of("OWNER","OTHER")){
                String email=settings.apply("INTEGRATION_V2_"+prefix+"_EMAIL"),password=settings.apply("INTEGRATION_V2_"+prefix+"_PASSWORD");
                long id=users.findByEmail(email).orElseThrow().getId();assertFalse(ids.contains(id));ids.add(id);
                writeNew(out.resolve("account-attempt-"+(++calls)+".lock"),Map.of("sequence",calls,"method","POST","path","/login"));
                var login=http.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:"+port+"/login")).timeout(Duration.ofSeconds(8)).header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofString(JSON.writeValueAsString(Map.of("email",email,"password",password)))).build(),HttpResponse.BodyHandlers.ofString());
                assertEquals(200,login.statusCode());String token=JSON.readTree(login.body()).path("token").asString();assertEquals(id,((Number)jwt.validateAndGetClaims(token).get("uid")).longValue());
                writeNew(out.resolve("account-attempt-"+(++calls)+".lock"),Map.of("sequence",calls,"method","GET","path","/api/chat/rooms/0/messages"));
                assertEquals(404,http.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:"+port+"/api/chat/rooms/0/messages")).timeout(Duration.ofSeconds(8)).header("Authorization","Bearer "+token).GET().build(),HttpResponse.BodyHandlers.discarding()).statusCode());
            }
            assertEquals(expectedIds,ids);
            return Map.ofEntries(Map.entry("status","ACCOUNT_AUTH_READINESS_PASS"),Map.entry("observedAt",Instant.now().toString()),Map.entry("accountIds",ids),Map.entry("loginStatuses",List.of(200,200)),Map.entry("authenticatedMissingRoomStatuses",List.of(404,404)),Map.entry("unauthenticatedStatus",401),Map.entry("httpRequests",calls),Map.entry("openAiCalls",0),Map.entry("tmdbCalls",0),Map.entry("applicationWriteEndpointsCalled",0),Map.entry("jwtSignatureVerified",true));
    }
    static void validateMysql(String url){
        if(url==null||!url.split("\\?",2)[0].equals("jdbc:mysql://localhost:3306/myproject"))throw new IllegalStateException("Fixed local MySQL database required");
    }
    static String privateSetting(String name){String value=System.getenv(name);if(value==null||value.isBlank())throw new IllegalStateException("Private configuration required; values withheld");return value;}
    static String configurationLocation()throws Exception{
        Path p=CANONICAL.resolve("src/main/resources/application.properties");
        if(!p.toRealPath().equals(p)||Files.isSymbolicLink(p))throw new IllegalStateException("Fixed configuration path required");
        return p.toUri().toString();
    }
    static void pythonGate(String option)throws Exception{
        if(!Path.of("").toRealPath().equals(CANONICAL)||!Set.of("--driver-gate","--driver-start","--account-phase").contains(option))throw new IllegalStateException("Canonical V8 gate required");
        var child=new ProcessBuilder("python","-B",CANONICAL.resolve("scripts/external_research_usage_v8_connected.py").toString(),option)
            .directory(CANONICAL.toFile()).redirectOutput(ProcessBuilder.Redirect.DISCARD).redirectError(ProcessBuilder.Redirect.DISCARD).start();
        if(!child.waitFor(30,java.util.concurrent.TimeUnit.SECONDS)){child.destroyForcibly();throw new IllegalStateException("V8 gate expired");}
        if(child.exitValue()!=0)throw new IllegalStateException("V8 gate blocked");
    }
    static void readonlyAccounts()throws Exception{
        pythonGate("--account-phase");
        Path out=CANONICAL.resolve("target/external-research-usage-v8-readonly-v1");
        var values=new LinkedHashMap<String,Object>();values.put("spring.config.location",configurationLocation());
        values.put("spring.jpa.hibernate.ddl-auto","none");values.put("spring.jpa.show-sql","false");values.put("spring.main.banner-mode","off");values.put("logging.level.root","OFF");
        values.put("server.port","0");values.put("server.address","127.0.0.1");values.put("app.ai.enabled","false");values.put("app.ai.web-search-enabled","false");values.put("app.tmdb.enabled","false");values.put("app.phone.store","memory");
        values.put("app.upload-dir",out.resolve("uploads").toString());values.put("spring.security.user.password","synthetic-unused-security-password");
        var env=new StandardServletEnvironment();env.getPropertySources().addFirst(new MapPropertySource("v7ReadOnlyActivation",values));
        try(var app=new SpringApplicationBuilder(RecommendApplication.class).environment(env).initializers(c->validateMysql(c.getEnvironment().getRequiredProperty("spring.datasource.url"))).run()){
            writeNew(out.resolve("account-report.json"),inspectAccounts(app,out,List.of(16L,17L),ExternalResearchUsageV8ConnectedCheck::privateSetting));
        }
    }
    public static void main(String[] args)throws Exception{
        String mode=System.getProperty("external.research.usage.v8.run","");
        if(!Set.of("APPROVED_V1","READ_ONLY_V1").contains(mode)){System.out.println("{\"status\":\"V8_DRIVER_DISABLED\"}");return;}
        System.out.println("{\"status\":\"V8_DRIVER_MODE_SELECTED\",\"mode\":\""+mode+"\"}");
        try{
            if(mode.equals("READ_ONLY_V1"))readonlyAccounts();
            else{
                pythonGate("--driver-start");
                var bridge=new Bridge(privateSetting("INTEGRATION_V2_BRIDGE"),privateSetting("INTEGRATION_V2_SESSION"),"APPROVED",false);
                run(bridge,CANONICAL.resolve("target/external-research-usage-v8-approved-v1"));
            }
        }catch(Throwable ignored){throw new IllegalStateException("V8_ACTIVATION_STOPPED_DETAILS_WITHHELD");}
    }
}
