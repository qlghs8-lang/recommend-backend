package com.example.recommend.chat.config;

import com.example.recommend.RecommendApplication;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.service.*;
import com.example.recommend.chat.tmdb.*;
import com.example.recommend.domain.User;
import com.example.recommend.repository.*;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.*;
import org.springframework.core.env.MapPropertySource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.web.context.support.StandardServletEnvironment;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static org.junit.jupiter.api.Assertions.*;

/** Real SDK classifier/web wire, HTTP/JWT/history, product TMDB transport; every provider is loopback. */
class ExternalIntegrationOfflineTest {
    static final String TV="어메이징 디지털 서커스",MOVIE="대도시의 사랑법";
    static final String SYNTHETIC_MOVIE_DATE="2024-01-02"; // Not a verified public release date.
    static final class State {
        ExternalIntegrationGuard guard;ExternalIntegrationGuard.Scenario scenario;
        AtomicLong clock=new AtomicLong();AtomicInteger sdkHttp=new AtomicInteger(),tmdbHttp=new AtomicInteger();
        List<Map<String,Object>> observed=new ArrayList<>();
    }
    @TestConfiguration(proxyBeanMethods=false) static class Providers {
        @Bean @Primary OfficialTitlePageVerifier noRealPageFetch(){return org.mockito.Mockito.mock(OfficialTitlePageVerifier.class);}
        @Bean @Primary AiClient guardedClient(State s,AiProperties p,org.springframework.core.env.Environment env){
            return new OpenAiClient(ExternalIntegrationGuard.offlineSdk(p,env.getRequiredProperty("test.external.uri"),s.guard),p);
        }
        @Bean @Primary TmdbHttpClient loopbackTmdb(TmdbProperties p,org.springframework.core.env.Environment env){
            return new ExternalIntegrationTmdbClient(p,env.getRequiredProperty("test.external.tmdb"));
        }
    }
    @Test void fixedElevenTurnsUseSixteenGuardedSdkRequestsAndPersistOnlyOwnedExternalReferences()throws Exception{
        Path out=Path.of("target/external-integration-offline").resolve(UUID.randomUUID().toString());Files.createDirectories(out);
        var state=new State();
        try(var guard=new ExternalIntegrationGuard(out,state.clock::get)){
            state.guard=guard;
            var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);var workers=Executors.newCachedThreadPool();server.setExecutor(workers);
            server.createContext("/v1/responses",e->{try{
                assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
                state.sdkHttp.incrementAndGet();String body=new String(e.getRequestBody().readAllBytes(),StandardCharsets.UTF_8);
                var r=ExternalIntegrationGuard.JSON.readTree(body);boolean web=r.has("tools");
                assertEquals(web?2:1,state.guard.requestCount()-state.observed.stream().mapToInt(v->(int)v.get("calls")).sum());
                String reply=web?webEnvelope(state.scenario):envelope(classification(state.scenario),List.of());
                state.clock.addAndGet(Duration.ofSeconds(11).toNanos());
                byte[] bytes=reply.getBytes(StandardCharsets.UTF_8);e.getResponseHeaders().set("Content-Type","application/json");e.sendResponseHeaders(200,bytes.length);e.getResponseBody().write(bytes);
            }finally{e.close();}});
            server.createContext("/3/",e->{try{
                state.tmdbHttp.incrementAndGet();String path=e.getRequestURI().getPath();Object payload;
                if(path.equals("/3/search/multi")){
                    boolean tv=URLDecoder.decode(e.getRequestURI().getRawQuery(),StandardCharsets.UTF_8).contains("amazing digital circus");
                    payload=Map.of("page",1,"results",tv?List.of(searchRow(true,261145)):List.of(searchRow(false,99001),searchRow(true,99002)));
                }else{long id=Long.parseLong(path.substring(path.lastIndexOf('/')+1));payload=metadata(path.contains("/tv/"),id);}
                byte[] bytes=ExternalIntegrationGuard.JSON.writeValueAsString(payload).getBytes(StandardCharsets.UTF_8);
                e.getResponseHeaders().set("Content-Type","application/json");e.sendResponseHeaders(200,bytes.length);e.getResponseBody().write(bytes);
            }finally{e.close();}});server.start();
            try{
                var env=new StandardServletEnvironment();env.getPropertySources().remove("systemEnvironment");env.getPropertySources().remove("systemProperties");
                var values=new LinkedHashMap<String,Object>();
                values.put("server.port","0");values.put("server.address","127.0.0.1");values.put("spring.datasource.url","jdbc:h2:mem:external_guard_"+UUID.randomUUID()+";DB_CLOSE_DELAY=0");
                values.put("spring.datasource.username","sa");values.put("spring.datasource.password","");values.put("spring.datasource.driver-class-name","org.h2.Driver");
                values.put("spring.jpa.database-platform","org.hibernate.dialect.H2Dialect");values.put("spring.jpa.hibernate.ddl-auto","create-drop");values.put("spring.jpa.open-in-view","true");values.put("spring.jpa.show-sql","false");values.put("spring.main.banner-mode","off");
                values.put("spring.security.user.password",OttDetailAcceptanceTest.PASSWORD);values.put("JWT_SECRET","synthetic-external-integration-only-jwt-2026");
                values.put("app.ai.enabled","true");values.put("app.ai.api-key","synthetic-external-integration-only");values.put("app.ai.model",ExternalIntegrationGuard.MODEL);
                values.put("app.ai.max-output-tokens","800");values.put("app.ai.timeout-seconds","20");values.put("app.ai.requests-per-minute","60");values.put("app.ai.global-requests-per-minute","600");
                values.put("app.ai.web-search-enabled","true");values.put("app.ai.web-search-allowed-domains",ExternalIntegrationGuard.DOMAINS);
                values.put("app.tmdb.enabled","true");values.put("app.tmdb.read-access-token","synthetic-external-integration-only");values.put("app.phone.store","memory");values.put("app.upload-dir",out.resolve("uploads").toAbsolutePath().toString());
                String origin="http://127.0.0.1:"+server.getAddress().getPort();values.put("test.external.uri",origin+"/v1");values.put("test.external.tmdb",origin+"/3/");
                env.getPropertySources().addFirst(new MapPropertySource("externalOffline",values));
                // Register a fixed test State, so the SDK guard exists before Spring constructs the client.
                try(var app=new SpringApplicationBuilder(RecommendApplication.class,Providers.class).environment(env)
                        .initializers(c->c.getBeanFactory().registerSingleton("state",state)).run()){
                    var users=app.getBean(UserRepository.class);var encoder=app.getBean(PasswordEncoder.class);
                    var owner=users.saveAndFlush(User.builder().email("external-guard-owner@example.invalid").nickname("검사").password(encoder.encode(OttDetailAcceptanceTest.PASSWORD)).onboardingDone(true).build());
                    var foreign=users.saveAndFlush(User.builder().email("external-guard-other@example.invalid").nickname("다른검사").password(encoder.encode(OttDetailAcceptanceTest.PASSWORD)).onboardingDone(true).build());
                    var api=new OttDetailAcceptanceTest.Api(app.getEnvironment().getRequiredProperty("local.server.port",Integer.class));String token=api.login(owner.getEmail()),other=api.login(foreign.getEmail());
                    var rooms=new LinkedHashMap<String,Long>();for(String r:List.of("A","B","C","D")){
                        var created=api.call("POST","/api/chat/rooms",token,null);assertEquals(201,created.statusCode());rooms.put(r,ExternalIntegrationGuard.JSON.readTree(created.body()).path("id").asLong());
                    }
                    var jdbc=app.getBean(JdbcTemplate.class);
                    for(var scenario:ExternalIntegrationGuard.scenarios()){
                        state.scenario=scenario;boolean tv=scenario.room().equals("A");
                        var target=scenario.purpose()==null?null:new WebSearchRequest.OttWork(tv?TV:MOVIE,tv?"TV":"MOVIE",tv?"2023-10-13":SYNTHETIC_MOVIE_DATE);
                        guard.begin(scenario,target);int before=state.sdkHttp.get();
                        var response=api.message(rooms.get(scenario.room()),token,scenario.question());assertEquals(200,response.statusCode(),scenario.id()+response.body());guard.assertOpen();
                        var root=ExternalIntegrationGuard.JSON.readTree(response.body());var answer=root.path("messages").get(1);
                        assertTrue(answer.path("contents").isEmpty());assertFalse(root.path("catalogGrounded").asBoolean());assertFalse(response.body().contains("externalReferences"));
                        String saved=jdbc.queryForObject("select text from chat_messages where room_id=? and role='ASSISTANT' order by id desc limit 1",String.class,rooms.get(scenario.room()));
                        assertNotNull(saved);
                        if(scenario.id().equals("A1"))assertTrue(saved.contains("The Amazing Digital Circus"),saved+" mockTMDB="+state.tmdbHttp.get());
                        if(scenario.id().equals("A2")||scenario.id().equals("B2"))assertTrue(saved.contains("https://www.netflix.com/kr/title/"));
                        if(scenario.id().equals("A3"))assertTrue(saved.contains("일부 공개자료의 AI 요약"));
                        if(scenario.id().equals("A4"))assertTrue(saved.contains("지표: 플랫폼 순위"));
                        if(scenario.id().equals("B3"))assertTrue(saved.contains("지표: 관객수"));
                        if(scenario.id().equals("B4"))assertTrue(saved.contains("합성 배우"));
                        if(scenario.id().equals("B5"))assertTrue(saved.contains("한 목적만"));
                        if(scenario.id().equals("C1"))assertTrue(saved.contains("알려 주세요"));
                        if(scenario.id().equals("D1"))assertTrue(saved.contains("여러 개"));
                        String refs=jdbc.queryForObject("select external_references from chat_messages where room_id=? and role='ASSISTANT' order by id desc limit 1",String.class,rooms.get(scenario.room()));
                        var restored=ExternalWorkReference.decode(refs);assertEquals(scenario.id().equals("C1")?0:scenario.id().equals("D1")?2:1,restored.size());
                        if(!restored.isEmpty()&&!scenario.id().equals("D1"))assertEquals(tv?261145:99001,restored.get(0).tmdbId());
                        assertTrue(api.call("GET","/api/chat/rooms/"+rooms.get(scenario.room())+"/messages",token,null).body().contains(saved.substring(0,Math.min(8,saved.length()))));
                        guard.finish();state.observed.add(Map.of("scenario",scenario.id(),"calls",state.sdkHttp.get()-before,"status","OFFLINE_PASS","sourceReview","NOT_PERFORMED_SYNTHETIC"));
                    }
                    int before=state.sdkHttp.get(),tmdbBefore=state.tmdbHttp.get();long room=rooms.get("A");
                    assertEquals(404,api.message(room,other,"그 작품 관람평").statusCode());assertEquals(404,api.call("GET","/api/chat/rooms/"+room+"/messages",other,null).statusCode());
                    assertEquals(401,api.message(room,null,"그 작품 관람평").statusCode());assertEquals(before,state.sdkHttp.get());assertEquals(tmdbBefore,state.tmdbHttp.get());
                    assertEquals(22,jdbc.queryForObject("select count(*) from chat_messages",Integer.class));assertEquals(4,jdbc.queryForObject("select count(*) from chat_rooms",Integer.class));
                    assertEquals(0,app.getBean(ContentRepository.class).count());assertEquals(0,app.getBean(UserContentInteractionRepository.class).count());
                    assertEquals(16,state.sdkHttp.get());assertEquals(16,guard.requestCount());assertEquals(new java.math.BigDecimal("1.37"),guard.reserved());
                    Files.writeString(out.resolve("report.json"),ExternalIntegrationGuard.JSON.writerWithDefaultPrettyPrinter().writeValueAsString(Map.of("status","OFFLINE_PASS","cases",state.observed,"sdkMockHttp",state.sdkHttp.get(),"tmdbMockHttp",state.tmdbHttp.get(),"actualProviderCalls",0,"serviceDatabaseCalls",0,"newLiveReservations",0,"syntheticReservationUsd",guard.reserved().toPlainString(),"humanReview","NOT_PERFORMED","liveReady",false)));
                }
            }finally{server.stop(0);workers.shutdownNow();}
        }
    }
    static Map<String,Object> searchRow(boolean tv,long id){return tv?Map.of("id",id,"adult",false,"media_type","tv","name",id==261145?TV:MOVIE,"first_air_date",id==261145?"2023-10-13":SYNTHETIC_MOVIE_DATE):Map.of("id",id,"adult",false,"media_type","movie","title",MOVIE,"release_date",SYNTHETIC_MOVIE_DATE);}
    static Object metadata(boolean tv,long id){
        var r=new LinkedHashMap<String,Object>();r.put("id",id);r.put(tv?"name":"title",id==261145?TV:MOVIE);r.put(tv?"original_name":"original_title",id==261145?"The Amazing Digital Circus":MOVIE);
        r.put(tv?"first_air_date":"release_date",id==261145?"2023-10-13":SYNTHETIC_MOVIE_DATE);r.put("overview","합성 검사용 줄거리입니다.");r.put("genres",List.of(Map.of("id",1,"name","드라마")));
        r.put(tv?"aggregate_credits":"credits",Map.of("cast",List.of(Map.of("id",1,"name","합성 배우")),"crew",List.of()));return r;
    }
    static String classification(ExternalIntegrationGuard.Scenario s){
        var op=new LinkedHashMap<String,Object>();op.put("route","DETAIL");op.put("media",s.id().equals("B1")?"MOVIE":"ANY");op.put("title",s.id().equals("A1")?"amazing digital circus":s.id().equals("B1")||s.id().equals("D1")?MOVIE:null);
        op.put("contentId",null);op.put("releaseYear",s.id().equals("B1")||s.id().equals("D1")?2024:null);op.put("referenceTurn",Set.of("A1","B1","D1").contains(s.id())?null:1);
        Integer position=null;if(s.id().equals("A2"))position=1;else if(s.id().equals("C1"))position=2;else if(!Set.of("A1","B1","D1").contains(s.id()))position=0;op.put("referencePosition",position);
        if(s.id().equals("C1")){op.clear();op.put("route","CLARIFY");op.put("reason",null);op.put("source",null);}
        var composition=new LinkedHashMap<String,Object>();composition.put("requests",List.of(op));composition.put("comparison",false);composition.put("splitAfter",null);
        return ExternalIntegrationGuard.JSON.writeValueAsString(Map.of("composition",composition,"constraints",List.of()));
    }
    static String envelope(String text,List<Object> extra){
        var outputs=new ArrayList<Object>(extra);outputs.add(Map.of("id","msg_offline","type","message","status","completed","role","assistant","content",List.of(Map.of("type","output_text","text",text,"annotations",List.of()))));
        return ExternalIntegrationGuard.JSON.writeValueAsString(Map.of("id","resp_offline","object","response","created_at",1,"model",ExternalIntegrationGuard.MODEL,"status","completed","output",outputs,"usage",Map.of("input_tokens",10,"output_tokens",3,"total_tokens",13)));
    }
    static String webEnvelope(ExternalIntegrationGuard.Scenario s){
        boolean tv=s.room().equals("A");String title=tv?TV:MOVIE;
        String url=s.purpose().equals("OTT_KR")?"https://www.netflix.com/kr/title/123":s.purpose().equals("REVIEW_KEYWORDS_KR")?"https://namu.wiki/w/"+URLEncoder.encode(title,StandardCharsets.UTF_8).replace("+","%20"):tv?"https://www.netflix.com/tudum/top10/south-korea/tv":"https://www.kobis.or.kr/kobis/business/stat/boxs/findDailyBoxOfficeList.do";
        String text="출처만 사용하는 합성 OTT 본문";
        if(!s.purpose().equals("OTT_KR")){
            boolean review=s.purpose().equals("REVIEW_KEYWORDS_KR");var data=new LinkedHashMap<String,Object>();data.put("title",title);data.put("year",tv?2023:2024);data.put("region","KR");data.put("metric",review?"REVIEW_KEYWORDS":tv?"PLATFORM_RANK":"AUDIENCE");
            String date=LocalDate.now(ZoneId.of("Asia/Seoul")).minusDays(1).toString();data.put("periodStart",review?null:date);data.put("periodEnd",review?null:date);data.put("points",List.of(Map.of("keyword","합성","text","합성 검사용 자료이며 실제 원문 검증이 아닙니다.","sourceUrl",url)));text=ExternalIntegrationGuard.JSON.writeValueAsString(data);
        }
        var citation=Map.of("type","url_citation","start_index",0,"end_index",1,"url",url,"title",title+(s.purpose().equals("REVIEW_KEYWORDS_KR")?" - 나무위키":" | 넷플릭스"));
        var search=Map.of("id","ws_offline","type","web_search_call","status","completed","action",Map.of("type","search","query","synthetic","sources",List.of(Map.of("type","url","url",url))));
        var message=Map.of("id","msg_offline","type","message","status","completed","role","assistant","content",List.of(Map.of("type","output_text","text",text,"annotations",List.of(citation))));
        return ExternalIntegrationGuard.JSON.writeValueAsString(Map.of("id","resp_offline","object","response","created_at",1,"model",ExternalIntegrationGuard.MODEL,"status","completed","output",List.of(search,message),"usage",Map.of("input_tokens",10,"output_tokens",3,"total_tokens",13),"tool_usage",Map.of("web_search",Map.of("num_requests",1))));
    }
}
