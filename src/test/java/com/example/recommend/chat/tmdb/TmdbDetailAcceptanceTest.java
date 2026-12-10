package com.example.recommend.chat.tmdb;

import com.example.recommend.RecommendApplication;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.service.*;
import com.example.recommend.domain.*;
import com.example.recommend.repository.*;
import com.sun.net.httpserver.HttpServer;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.*;
import org.springframework.core.env.MapPropertySource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.web.context.support.StandardServletEnvironment;
import tools.jackson.databind.json.JsonMapper;
import javax.sql.DataSource;
import java.net.*;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

/** Real JWT/HTTP/OSIV/history plus local TMDB transport and unique synthetic H2. */
class TmdbDetailAcceptanceTest {
    static final JsonMapper JSON=JsonMapper.builder().build();
    static final String PASSWORD="Synthetic-Tmdb-Detail-Only-2026!";
    static final Path OUTPUT=Path.of("target/tmdb-detail-acceptance");
    static final class Probe {
        volatile ChatPlan plan; volatile long first, second; volatile String mode="SUCCESS";
        volatile DataSource source; final Map<Long,String> titles=new ConcurrentHashMap<>();
        final AtomicInteger metadataCalls=new AtomicInteger(); int classificationCalls; boolean osivBound, networkInTransaction;
    }
    @TestConfiguration(proxyBeanMethods=false) static class ScriptedProviders {
        @Bean Probe detailProbe(){return new Probe();}
        @Bean @Primary AiClient detailAi(Probe probe,EntityManager em){return new AiClient(){
            @Override public ChatPlan classify(List<AiMessage> messages,TurnBudget budget){
                probe.classificationCalls++;budget.consume(new ChatResponse.Usage(1,1,2));
                if(probe.first>0){var managed=em.find(Content.class,probe.first);probe.osivBound|=managed!=null&&em.contains(managed);}
                return probe.plan;
            }
            @Override public ChatResponse reply(List<AiMessage> messages){throw new AssertionError("Unexpected generation");}
        };}
        @Bean @Primary TmdbHttpClient detailTmdb(TmdbProperties properties,Probe probe,@Value("${test.tmdb.uri}") String uri){
            return new TmdbHttpClient(properties,URI.create(uri)){
                @Override Fetch fetch(TmdbMetadata.Media media,long id,Duration remaining){
                    probe.networkInTransaction|=TransactionSynchronizationManager.isActualTransactionActive();
                    return super.fetch(media,id,remaining);
                }
            };
        }
    }

    @Test void actualDetailRoutePersistsSourcesAndRejectsStaleCatalogOrSourceBindings() throws Exception {
        Files.createDirectories(OUTPUT);var observations=new ArrayList<Map<String,Object>>();
        var report=new LinkedHashMap<String,Object>();report.put("provider","local fake TMDB; scripted AI; no actual API");report.put("cases",observations);report.put("status","NOT_COMPLETED");
        var probeRef=new java.util.concurrent.atomic.AtomicReference<Probe>();
        var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);var workers=Executors.newCachedThreadPool();server.setExecutor(workers);
        server.createContext("/3/",exchange->{
            try{
                var probe=probeRef.get();probe.metadataCalls.incrementAndGet();
                String path=exchange.getRequestURI().getPath();long external=Long.parseLong(path.substring(path.lastIndexOf('/')+1));
                var jdbc=new JdbcTemplate(probe.source);
                if(probe.mode.equals("UPDATE"))jdbc.update("update contents set overview='변경된 DB 줄거리' where id=?",probe.first);
                if(probe.mode.equals("DELETE"))jdbc.update("delete from contents where id=?",probe.first);
                if(probe.mode.equals("FINAL_REMAP")&&external==1000+probe.second)
                    jdbc.update("update catalog_import_sources set tmdb_id=tmdb_id+10000 where content_id=?",probe.first);
                int code=probe.mode.equals("FAILURE")?500:200;
                String title=probe.mode.equals("CONFLICT")?"다른 리메이크":probe.titles.get(external);
                var data=Map.of("id",external,"title",title,"original_title",title,"release_date","2020-01-02","overview","TMDB 공개 줄거리",
                        "credits",Map.of("cast",List.of(Map.of("id",1,"name","외부 배우")),"crew",List.of(Map.of("id",2,"name","외부 감독","job","Director"))));
                byte[] body=(code==200?JSON.writeValueAsString(data):"{\"message\":\"synthetic-upstream-private\"}").getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().set("Content-Type","application/json");exchange.sendResponseHeaders(code,body.length);exchange.getResponseBody().write(body);
            }finally{exchange.close();}
        });server.start();
        var values=new LinkedHashMap<String,Object>();
        values.put("server.port","0");values.put("server.address","127.0.0.1");values.put("spring.datasource.url","jdbc:h2:mem:tmdb_detail_"+UUID.randomUUID()+";DB_CLOSE_DELAY=0");
        values.put("spring.datasource.username","sa");values.put("spring.datasource.password","");values.put("spring.datasource.driver-class-name","org.h2.Driver");
        values.put("spring.jpa.database-platform","org.hibernate.dialect.H2Dialect");values.put("spring.jpa.hibernate.ddl-auto","create-drop");values.put("spring.jpa.open-in-view","true");
        values.put("spring.jpa.show-sql","false");values.put("spring.main.banner-mode","off");values.put("spring.security.user.password",PASSWORD);
        values.put("JWT_SECRET","synthetic-tmdb-detail-jwt-not-for-existing-accounts-2026");
        values.put("app.ai.enabled","true");values.put("app.ai.api-key","synthetic-test-no-api");values.put("app.ai.model","synthetic");
        values.put("app.ai.requests-per-minute","60");values.put("app.ai.global-requests-per-minute","600");
        values.put("app.tmdb.enabled","true");values.put("app.tmdb.read-access-token","synthetic-tmdb-test-token");
        values.put("test.tmdb.uri","http://127.0.0.1:"+server.getAddress().getPort()+"/3/");
        values.put("app.phone.store","memory");values.put("app.upload-dir",OUTPUT.resolve("uploads").toAbsolutePath().toString());
        var environment=new StandardServletEnvironment();environment.getPropertySources().addFirst(new MapPropertySource("tmdbDetailSynthetic",values));
        try(var app=new SpringApplicationBuilder(RecommendApplication.class,ScriptedProviders.class).environment(environment).run()){
            var source=app.getBean(DataSource.class);
            try(var connection=source.getConnection()){assertTrue(connection.getMetaData().getURL().startsWith("jdbc:h2:mem:tmdb_detail_"));}
            var probe=app.getBean(Probe.class);probe.source=source;probeRef.set(probe);
            var jdbc=new JdbcTemplate(source);jdbc.execute("CREATE TABLE catalog_import_sources(media_type VARCHAR(10),tmdb_id BIGINT,content_id BIGINT UNIQUE,fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(media_type,tmdb_id),FOREIGN KEY(content_id) REFERENCES contents(id) ON DELETE CASCADE)");
            var users=app.getBean(UserRepository.class);var encoder=app.getBean(PasswordEncoder.class);
            var owner=users.saveAndFlush(User.builder().email("tmdb-owner@example.invalid").nickname("TMDB검사").password(encoder.encode(PASSWORD)).onboardingDone(true).build());
            users.saveAndFlush(User.builder().email("tmdb-other@example.invalid").nickname("다른검사").password(encoder.encode(PASSWORD)).onboardingDone(true).build());
            var api=new Api(app.getEnvironment().getRequiredProperty("local.server.port",Integer.class));String token=api.login("tmdb-owner@example.invalid"),foreign=api.login("tmdb-other@example.invalid");
            var history=app.getBean(ChatHistoryStore.class);var contents=app.getBean(ContentRepository.class);
            long unauthorizedRoom=history.create(owner.getId()).id();
            assertEquals(401,api.call("GET","/api/chat/rooms",null,null).statusCode());
            assertEquals(404,api.call("POST","/api/chat/rooms/"+unauthorizedRoom+"/messages",foreign,JSON.writeValueAsString(Map.of("message","ID 1 감독"))).statusCode());
            assertEquals(0,probe.classificationCalls);assertEquals(0,probe.metadataCalls.get());observations.add(Map.of("case","authorization","status","PASS"));

            for(String mode:List.of("SUCCESS","FAILURE","CONFLICT","UPDATE","DELETE")){
                probe.mode=mode;var work=seed(contents,jdbc,probe,"확인 작품 "+mode);probe.first=work.getId();probe.plan=ChatPlan.single(detail(work.getId(),null));
                long room=history.create(owner.getId()).id();int before=probe.metadataCalls.get();
                var response=api.call("POST","/api/chat/rooms/"+room+"/messages",token,JSON.writeValueAsString(Map.of("message","ID "+work.getId()+" 감독과 배우")));
                int expected=mode.equals("UPDATE")||mode.equals("DELETE")?502:200;
                assertEquals(expected,response.statusCode(),mode);assertEquals(1,probe.metadataCalls.get()-before,mode);
                assertEquals(expected==200?2:0,history.history(owner.getId(),room,null).messages().size());
                if(expected==200){String text=JSON.readTree(response.body()).get("messages").get(1).get("text").asString();
                    assertTrue(text.contains("DB 원본 줄거리"));assertFalse(text.contains("synthetic-upstream-private"));
                    if(mode.equals("SUCCESS")){
                        assertTrue(text.contains("외부 감독"));assertTrue(text.contains("https://www.themoviedb.org/movie/"+(1000+work.getId())));
                        assertFalse(JSON.readTree(response.body()).get("catalogGrounded").asBoolean());
                        assertEquals(work.getId().longValue(),JSON.readTree(response.body()).get("messages").get(1).get("contents").get(0).get("id").asLong());
                        probe.plan=ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null));
                        var cached=api.call("POST","/api/chat/rooms/"+room+"/messages",token,JSON.writeValueAsString(Map.of("message","그 작품 감독은?")));
                        assertEquals(200,cached.statusCode());assertEquals(before+1,probe.metadataCalls.get());
                        assertEquals(text,JSON.readTree(cached.body()).get("messages").get(1).get("text").asString());
                        var saved=api.call("GET","/api/chat/rooms/"+room+"/messages",token,null);assertEquals(200,saved.statusCode());
                        assertEquals(text,JSON.readTree(saved.body()).get("messages").get(1).get("text").asString());
                        report.put("cachedReferenceAndHistory","PASS");
                    }else{assertFalse(text.contains("외부 감독"));assertFalse(text.contains("TMDB 출처:"));}
                }
                observations.add(Map.of("case",mode,"httpStatus",response.statusCode(),"metadataCalls",1,"status","PASS"));
            }

            probe.mode="SUCCESS";var ambiguous=seed(contents,jdbc,probe,"동명 검사");seed(contents,jdbc,probe,"동명 검사");probe.first=ambiguous.getId();
            probe.plan=ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"동명 검사",null,null));
            long room=history.create(owner.getId()).id();int before=probe.metadataCalls.get();
            var unresolved=api.call("POST","/api/chat/rooms/"+room+"/messages",token,JSON.writeValueAsString(Map.of("message","동명 검사 감독")));
            assertEquals(200,unresolved.statusCode());assertTrue(unresolved.body().contains("여러 개"));assertEquals(before,probe.metadataCalls.get());observations.add(Map.of("case","ambiguous-no-fetch","status","PASS"));

            var shortWork=seed(contents,jdbc,probe,"짧은 예산 검사");probe.first=shortWork.getId();probe.plan=ChatPlan.single(detail(shortWork.getId(),null));
            var limits=app.getBean(AiProperties.class);limits.setTimeoutSeconds(3);room=history.create(owner.getId()).id();before=probe.metadataCalls.get();
            try{var shortReply=api.call("POST","/api/chat/rooms/"+room+"/messages",token,JSON.writeValueAsString(Map.of("message","ID "+shortWork.getId()+" 감독")));
                assertEquals(200,shortReply.statusCode());assertTrue(shortReply.body().contains("현재 확인하지 못해"));assertEquals(before,probe.metadataCalls.get());}
            finally{limits.setTimeoutSeconds(20);}observations.add(Map.of("case","completion-reserve-fallback","status","PASS"));

            probe.mode="SUCCESS";var compareFirst=seed(contents,jdbc,probe,"정상 비교 첫 작품");var compareSecond=seed(contents,jdbc,probe,"정상 비교 둘째 작품");
            probe.first=compareFirst.getId();probe.second=compareSecond.getId();probe.plan=new ChatPlan(List.of(detail(probe.first,null),detail(probe.second,null)),true);
            room=history.create(owner.getId()).id();before=probe.metadataCalls.get();
            var compared=api.call("POST","/api/chat/rooms/"+room+"/messages",token,JSON.writeValueAsString(Map.of("message","ID "+probe.first+" 감독 ID "+probe.second+" 감독")));
            assertEquals(200,compared.statusCode());assertEquals(2,probe.metadataCalls.get()-before);
            assertFalse(JSON.readTree(compared.body()).get("catalogGrounded").asBoolean());
            String comparedText=JSON.readTree(compared.body()).get("messages").get(1).get("text").asString();
            assertTrue(comparedText.contains("카탈로그 정보와 확인된 TMDB 보강 정보"));
            assertTrue(comparedText.contains("https://www.themoviedb.org/movie/"+(1000+probe.first)));
            assertTrue(comparedText.contains("https://www.themoviedb.org/movie/"+(1000+probe.second)));
            assertEquals(2,history.history(owner.getId(),room,null).messages().size());observations.add(Map.of("case","two-detail-comparison","metadataCalls",2,"status","PASS"));

            probe.mode="FINAL_REMAP";var first=seed(contents,jdbc,probe,"첫 비교 작품");var second=seed(contents,jdbc,probe,"둘째 비교 작품");
            probe.first=first.getId();probe.second=second.getId();String q1="ID "+first.getId()+" 감독",q2="ID "+second.getId()+" 감독";
            probe.plan=new ChatPlan(List.of(detail(first.getId(),null),detail(second.getId(),null)),true);room=history.create(owner.getId()).id();before=probe.metadataCalls.get();
            var remapped=api.call("POST","/api/chat/rooms/"+room+"/messages",token,JSON.writeValueAsString(Map.of("message",q1+" "+q2)));
            assertEquals(502,remapped.statusCode());assertEquals(2,probe.metadataCalls.get()-before);assertTrue(history.history(owner.getId(),room,null).messages().isEmpty());
            observations.add(Map.of("case","final-source-binding-recheck","httpStatus",502,"metadataCalls",2,"status","PASS"));
            assertTrue(probe.osivBound);assertFalse(probe.networkInTransaction);report.put("metadataHttpCalls",probe.metadataCalls.get());report.put("networkInDatabaseTransaction",false);report.put("osivBound",true);report.put("status","PASS");
        }finally{server.stop(0);workers.shutdownNow();report.put("finishedAt",Instant.now().toString());Files.writeString(OUTPUT.resolve("report.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(report));}
        assertEquals("PASS",report.get("status"));
    }

    private static Content seed(ContentRepository contents,JdbcTemplate jdbc,Probe probe,String title){
        var work=contents.saveAndFlush(Content.builder().title(title).type("MOVIE").overview("DB 원본 줄거리").genres("drama").runtimeMinutes(90).releaseDate(LocalDate.of(2020,1,2)).build());
        long id=1000+work.getId();jdbc.update("INSERT INTO catalog_import_sources(media_type,tmdb_id,content_id) VALUES('MOVIE',?,?)",id,work.getId());probe.titles.put(id,title);return work;
    }
    private static ChatIntent detail(long id,String question){return new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,id,null,null,null,question);}
    private static final class Api{
        final int port;final HttpClient client=HttpClient.newHttpClient();Api(int port){this.port=port;}
        HttpResponse<String> call(String method,String path,String token,String body)throws Exception{
            var request=HttpRequest.newBuilder(URI.create("http://127.0.0.1:"+port+path)).timeout(Duration.ofSeconds(30)).header("Content-Type","application/json");
            if(token!=null)request.header("Authorization","Bearer "+token);
            return client.send(request.method(method,body==null?HttpRequest.BodyPublishers.noBody():HttpRequest.BodyPublishers.ofString(body)).build(),HttpResponse.BodyHandlers.ofString());
        }
        String login(String email)throws Exception{var response=call("POST","/login",null,JSON.writeValueAsString(Map.of("email",email,"password",PASSWORD)));assertEquals(200,response.statusCode());return JSON.readTree(response.body()).get("token").asString();}
    }
}
