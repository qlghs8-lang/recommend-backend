package com.example.recommend.chat.config;

import com.example.recommend.RecommendApplication;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.service.*;
import com.example.recommend.domain.*;
import com.example.recommend.repository.*;
import com.sun.net.httpserver.HttpServer;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.Test;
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
import java.util.concurrent.atomic.*;
import static org.junit.jupiter.api.Assertions.*;

/** Authenticated app HTTP + actual SDK + local fake web provider + independent synthetic H2. */
class OttDetailAcceptanceTest {
    static final JsonMapper JSON=JsonMapper.builder().build();
    static final String PASSWORD="Synthetic-Ott-Only-2026!";
    static final Path OUTPUT=Path.of("target/ott-detail-acceptance");
    static final class Probe {
        volatile ChatPlan plan;volatile long first;volatile DataSource source;volatile String mode="SUCCESS";
        volatile String wire="";final AtomicInteger webCalls=new AtomicInteger();int classifications;boolean networkInTransaction,osivBound;
    }
    @TestConfiguration(proxyBeanMethods=false)static class Providers {
        @Bean @Primary OfficialTitlePageVerifier testPageVerifier(){return org.mockito.Mockito.mock(OfficialTitlePageVerifier.class);}
        @Bean Probe ottProbe(){return new Probe();}
        @Bean @Primary AiClient ottFixtureClient(AiProperties properties,Probe probe,EntityManager em,org.springframework.core.env.Environment env){
            return new OpenAiClient(AiConfig.createSdk(properties,env.getRequiredProperty("test.ott.uri")),properties){
                @Override public ChatPlan classify(List<AiMessage> context,TurnBudget budget){
                    probe.classifications++;budget.consume(new ChatResponse.Usage(1,1,2));
                    if(probe.first>0){var managed=em.find(Content.class,probe.first);probe.osivBound|=managed!=null && em.contains(managed);}
                    return probe.plan;
                }
                @Override public WebSearchEvidence searchWebEvidence(WebSearchRequest request,TurnBudget budget,Duration reserve){
                    probe.networkInTransaction|=TransactionSynchronizationManager.isActualTransactionActive();
                    return super.searchWebEvidence(request,budget,reserve);
                }
            };
        }
    }
    @Test void persistsCheckedSourcesPreservesOwnershipAndRejectsStaleCatalog()throws Exception{
        Files.createDirectories(OUTPUT);var cases=new ArrayList<Map<String,Object>>();var report=new LinkedHashMap<String,Object>();
        report.put("status","NOT_COMPLETED");report.put("provider","local fake web provider; scripted classifier; synthetic H2/JWT; no actual API");report.put("cases",cases);
        var ref=new AtomicReference<Probe>();var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        var workers=Executors.newCachedThreadPool();server.setExecutor(workers);
        server.createContext("/v1/responses",exchange->{try{
            var probe=ref.get();probe.webCalls.incrementAndGet();probe.wire=new String(exchange.getRequestBody().readAllBytes(),StandardCharsets.UTF_8);
            var jdbc=new JdbcTemplate(probe.source);
            if(probe.mode.equals("UPDATE"))jdbc.update("update contents set overview='DB changed during search' where id=?",probe.first);
            if(probe.mode.equals("DELETE"))jdbc.update("delete from contents where id=?",probe.first);
            int status=probe.mode.equals("FAILURE")?429:200;
            String url=probe.mode.equals("WRONG_COUNTRY")?"https://www.netflix.com/us/title/123":"https://www.netflix.com/kr/title/123";
            if(probe.mode.equals("UNAPPROVED"))url="https://blog.example/private";
            if(probe.mode.equals("NAMU")||probe.mode.equals("REVIEW"))url="https://namu.wiki/w/%ED%99%95%EC%9D%B8%20%EC%9E%91%ED%92%88";
            if(probe.mode.startsWith("APPLE_"))url="https://tv.apple.com/kr/"+(probe.mode.equals("APPLE_TV")?"show":"movie")
                    +"/example/umc.cmc.abc123?action=play&utm_source=private-tracking-marker";
            if(probe.mode.equals("BAD_QUERY")||probe.mode.equals("VERIFIED_QUERY"))url="https://www.netflix.com/kr/title/123?token=private-query-secret";
            String text=OttWebSearchClientTest.envelope(url);
            if(!Set.of("NAMU","REVIEW").contains(probe.mode))text=text.replace("확인 작품 - 나무위키",probe.mode.startsWith("APPLE_")?"\u200e확인 작품 - Apple\u00a0TV":"확인 작품 | 넷플릭스");
            if(probe.mode.equals("REVIEW")){
                var research=new LinkedHashMap<String,Object>();research.put("title","확인 작품");research.put("year",2020);research.put("region","KR");research.put("metric","REVIEW_KEYWORDS");research.put("periodStart",null);research.put("periodEnd",null);
                research.put("points",List.of(Map.of("keyword","성장","text","일부 감상에서 성장이라는 주제를 언급해요.","sourceUrl",url)));
                text=text.replace(JSON.writeValueAsString("공개 자료"),JSON.writeValueAsString(JSON.writeValueAsString(research)));
            }
            if(status!=200)text="{\"error\":{\"message\":\"private-ott-upstream-secret\",\"type\":\"rate_limit_exceeded\"}}";
            byte[] bytes=text.getBytes(StandardCharsets.UTF_8);exchange.getResponseHeaders().set("Content-Type","application/json");
            exchange.getResponseHeaders().set("x-should-retry","true");exchange.sendResponseHeaders(status,bytes.length);exchange.getResponseBody().write(bytes);
        }finally{exchange.close();}});server.start();
        var values=new LinkedHashMap<String,Object>();
        values.put("server.port","0");values.put("server.address","127.0.0.1");values.put("spring.datasource.url","jdbc:h2:mem:ott_detail_"+UUID.randomUUID()+";DB_CLOSE_DELAY=0");
        values.put("spring.datasource.username","sa");values.put("spring.datasource.password","");values.put("spring.datasource.driver-class-name","org.h2.Driver");
        values.put("spring.jpa.database-platform","org.hibernate.dialect.H2Dialect");values.put("spring.jpa.hibernate.ddl-auto","create-drop");values.put("spring.jpa.open-in-view","true");
        values.put("spring.jpa.show-sql","false");values.put("spring.main.banner-mode","off");values.put("spring.security.user.password",PASSWORD);
        values.put("JWT_SECRET","synthetic-ott-detail-jwt-for-tests-only-2026");values.put("app.ai.enabled","true");values.put("app.ai.api-key","synthetic-ott-no-api");values.put("app.ai.model","synthetic");
        values.put("app.ai.requests-per-minute","60");values.put("app.ai.global-requests-per-minute","600");values.put("app.tmdb.enabled","false");
        values.put("app.ai.web-search-enabled","true");values.put("app.ai.web-search-allowed-domains",List.of("netflix.com","tv.apple.com","namu.wiki"));
        values.put("test.ott.uri","http://127.0.0.1:"+server.getAddress().getPort()+"/v1");
        values.put("app.phone.store","memory");values.put("app.upload-dir",OUTPUT.resolve("uploads").toAbsolutePath().toString());
        var env=new StandardServletEnvironment();env.getPropertySources().addFirst(new MapPropertySource("ottSynthetic",values));
        try(var app=new SpringApplicationBuilder(RecommendApplication.class,Providers.class).environment(env).run()){
            var probe=app.getBean(Probe.class);probe.source=app.getBean(DataSource.class);ref.set(probe);var jdbc=new JdbcTemplate(probe.source);
            org.mockito.Mockito.when(app.getBean(OfficialTitlePageVerifier.class).verify(org.mockito.ArgumentMatchers.any(),org.mockito.ArgumentMatchers.any(),org.mockito.ArgumentMatchers.any(),org.mockito.ArgumentMatchers.any(),org.mockito.ArgumentMatchers.any()))
                    .thenAnswer(invocation->probe.mode.equals("VERIFIED_QUERY")?Optional.of(new KoreanOttSources.Candidate("넷플릭스","https://www.netflix.com/kr/title/123",false,true)):Optional.empty());
            try(var connection=probe.source.getConnection()){assertTrue(connection.getMetaData().getURL().startsWith("jdbc:h2:mem:ott_detail_"));}
            var users=app.getBean(UserRepository.class);var encoder=app.getBean(PasswordEncoder.class);
            var owner=users.saveAndFlush(User.builder().email("ott-owner@example.invalid").nickname("OTT검사").password(encoder.encode(PASSWORD)).onboardingDone(true).build());
            users.saveAndFlush(User.builder().email("ott-other@example.invalid").nickname("다른검사").password(encoder.encode(PASSWORD)).onboardingDone(true).build());
            var api=new Api(app.getEnvironment().getRequiredProperty("local.server.port",Integer.class));String token=api.login("ott-owner@example.invalid"),other=api.login("ott-other@example.invalid");
            var history=app.getBean(ChatHistoryStore.class);var contents=app.getBean(ContentRepository.class);var props=app.getBean(AiProperties.class);
            long room=history.create(owner.getId()).id();assertEquals(401,api.call("GET","/api/chat/rooms",null,null).statusCode());
            assertEquals(404,api.message(room,other,"ID 1 OTT").statusCode());assertEquals(0,probe.classifications);assertEquals(0,probe.webCalls.get());
            cases.add(Map.of("case","authorization-before-classification-or-web","status","PASS"));
            for(String mode:List.of("SUCCESS","NAMU","REVIEW","APPLE_NORMALIZED","APPLE_TV","VERIFIED_QUERY","BAD_QUERY","FAILURE","WRONG_COUNTRY","UNAPPROVED","UPDATE","DELETE")){
                var work=contents.saveAndFlush(Content.builder().type(mode.equals("APPLE_TV")?"TV":"MOVIE").title("확인 작품").overview("DB public plot").genres("drama").releaseDate(LocalDate.of(2020,1,2)).build());
                probe.first=work.getId();probe.plan=ChatPlan.single(detail(work.getId()));probe.mode=mode;room=history.create(owner.getId()).id();int before=probe.webCalls.get();
                var response=api.message(room,token,"ID "+work.getId()+(mode.equals("REVIEW")?" 관람평 키워드 비공개대화":" 어디서 볼 수 있어? 비공개대화"));
                assertEquals(mode.equals("UPDATE")||mode.equals("DELETE")?502:200,response.statusCode(),mode+response.body());
                assertEquals(before+1,probe.webCalls.get());
                if(response.statusCode()==502)assertEquals(0,jdbc.queryForObject("select count(*) from chat_messages where room_id=?",Integer.class,room));
                else {
                    String answer=JSON.readTree(response.body()).get("messages").get(1).get("text").asString();
                    assertFalse(answer.contains("private-ott-upstream-secret"));assertFalse(answer.contains("비공개대화"));assertFalse(answer.contains("blog.example"));
                    if(mode.equals("SUCCESS")) {
                        assertTrue(answer.contains("https://www.netflix.com/kr/title/123"));assertTrue(answer.contains("현재 재생 가능 여부는 미확인"));
                        assertFalse(JSON.readTree(response.body()).get("catalogGrounded").asBoolean());
                        var data=JSON.readTree(response.body()).get("messages").get(1);assertEquals(work.getId().longValue(),data.get("contents").get(0).get("id").asLong());
                        assertTrue(api.call("GET","/api/chat/rooms/"+room+"/messages",token,null).body().contains("https://www.netflix.com/kr/title/123"));
                        probe.plan=ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null));
                        assertEquals(200,api.message(room,token,"그 작품 어디서 볼 수 있어?").statusCode());assertEquals(before+2,probe.webCalls.get());
                    } else if(mode.equals("REVIEW")) {
                        assertTrue(answer.contains("성장"));assertTrue(answer.contains("전체 관객의 합의는 아니"));assertTrue(answer.contains("출처: https://namu.wiki/w/"));
                        assertTrue(api.call("GET","/api/chat/rooms/"+room+"/messages",token,null).body().contains("성장"));assertEquals(work.getId().longValue(),JSON.readTree(response.body()).path("messages").get(1).path("contents").get(0).path("id").asLong());
                    } else if(mode.equals("VERIFIED_QUERY")) {
                        assertTrue(answer.contains("출처: https://www.netflix.com/kr/title/123"));assertTrue(answer.contains("공식 페이지 제목 추가 대조"));
                        assertFalse(answer.contains("private-query-secret"));assertFalse(answer.contains("token="));
                        String stored=api.call("GET","/api/chat/rooms/"+room+"/messages",token,null).body();assertFalse(stored.contains("private-query-secret"));
                    } else if(mode.startsWith("APPLE_")) {
                        String canonical="https://tv.apple.com/kr/"+(mode.equals("APPLE_TV")?"show":"movie")+"/example/umc.cmc.abc123";
                        assertTrue(answer.contains("출처: "+canonical));assertFalse(answer.contains("action="));assertFalse(answer.contains("utm_"));
                        assertFalse(answer.contains("private-tracking-marker"));assertFalse(answer.contains("\u200e"));
                        assertTrue(answer.contains("현재 재생 가능 여부는 미확인"));assertFalse(JSON.readTree(response.body()).get("catalogGrounded").asBoolean());
                        String stored=api.call("GET","/api/chat/rooms/"+room+"/messages",token,null).body();
                        assertTrue(stored.contains(canonical));assertFalse(stored.contains("private-tracking-marker"));
                        assertEquals(work.getId().longValue(),JSON.readTree(response.body()).get("messages").get(1).get("contents").get(0).get("id").asLong());
                    } else {
                        assertFalse(answer.contains("https://www.netflix.com/kr/title/123"));
                        if(mode.equals("NAMU")){assertTrue(answer.contains("https://namu.wiki/w/"));assertTrue(answer.contains("편집형 보조자료, 공식 제공 근거 아님"));}
                        if(mode.equals("BAD_QUERY")){assertFalse(answer.contains("private-query-secret"));assertTrue(answer.contains("작품이 없다는 뜻이 아니"));}
                    }
                    assertFalse(probe.wire.contains("비공개대화"));assertFalse(probe.wire.contains("ott-owner"));
                }
                cases.add(Map.of("case",mode,"status","PASS","httpStatus",response.statusCode()));
            }
            probe.mode="SUCCESS";
            var work=contents.saveAndFlush(Content.builder().type("MOVIE").title("비중복 작품").overview("DB").releaseDate(LocalDate.of(2020,1,2)).build());probe.first=work.getId();probe.plan=ChatPlan.single(detail(work.getId()));
            int before=probe.webCalls.get();room=history.create(owner.getId()).id();assertEquals(200,api.message(room,token,"ID "+work.getId()+" 줄거리").statusCode());assertEquals(before,probe.webCalls.get());
            cases.add(Map.of("case","metadata-no-web","status","PASS"));
            props.setTimeoutSeconds(3);room=history.create(owner.getId()).id();assertEquals(200,api.message(room,token,"ID "+work.getId()+" OTT").statusCode());assertEquals(before,probe.webCalls.get());props.setTimeoutSeconds(20);
            cases.add(Map.of("case","completion-reserve-no-web","status","PASS"));
            props.setWebSearchEnabled(false);room=history.create(owner.getId()).id();assertEquals(200,api.message(room,token,"ID "+work.getId()+" OTT").statusCode());assertEquals(before,probe.webCalls.get());props.setWebSearchEnabled(true);
            cases.add(Map.of("case","disabled-no-web","status","PASS"));
            var second=contents.saveAndFlush(Content.builder().type("MOVIE").title("두 번째 작품").overview("DB").releaseDate(LocalDate.of(2020,1,2)).build());
            probe.plan=new ChatPlan(List.of(detail(work.getId()),detail(second.getId())),true);room=history.create(owner.getId()).id();
            var compound=api.message(room,token,"ID "+work.getId()+"와 ID "+second.getId()+" OTT 비교");
            assertEquals(200,compound.statusCode());assertTrue(compound.body().contains("한 번에 한 작품"));assertEquals(before+1,probe.webCalls.get());before=probe.webCalls.get();
            cases.add(Map.of("case","two-details-share-one-web-call","status","PASS"));
            contents.saveAndFlush(Content.builder().type("TV").title("비중복 작품").overview("DB").releaseDate(LocalDate.of(2020,1,2)).build());
            probe.plan=ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"비중복 작품",null,null));room=history.create(owner.getId()).id();
            assertEquals(200,api.message(room,token,"비중복 작품 OTT").statusCode());assertEquals(before,probe.webCalls.get());cases.add(Map.of("case","ambiguous-no-web","status","PASS"));
            assertTrue(probe.osivBound);assertFalse(probe.networkInTransaction);
            report.put("webCalls",probe.webCalls.get());report.put("osivBound",probe.osivBound);report.put("networkInDatabaseTransaction",probe.networkInTransaction);report.put("status","PASS");
        }finally{
            server.stop(0);workers.shutdownNow();JSON.writerWithDefaultPrettyPrinter().writeValue(OUTPUT.resolve("report.json").toFile(),report);
        }
    }
    static ChatIntent detail(long id){return new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,id,null);}
    static final class Api {
        final int port;final HttpClient client=HttpClient.newHttpClient();Api(int port){this.port=port;}
        HttpResponse<String> call(String method,String path,String token,String body)throws Exception{
            var request=HttpRequest.newBuilder(URI.create("http://127.0.0.1:"+port+path)).timeout(Duration.ofSeconds(30)).header("Content-Type","application/json");
            if(token!=null)request.header("Authorization","Bearer "+token);
            return client.send(request.method(method,body==null?HttpRequest.BodyPublishers.noBody():HttpRequest.BodyPublishers.ofString(body)).build(),HttpResponse.BodyHandlers.ofString());
        }
        HttpResponse<String> message(long room,String token,String text)throws Exception{return call("POST","/api/chat/rooms/"+room+"/messages",token,JSON.writeValueAsString(Map.of("message",text)));}
        String login(String email)throws Exception{var response=call("POST","/login",null,JSON.writeValueAsString(Map.of("email",email,"password",PASSWORD)));assertEquals(200,response.statusCode());return JSON.readTree(response.body()).get("token").asString();}
    }
}
