package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.openai.core.RequestOptions;
import com.openai.models.responses.*;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import java.math.BigDecimal;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalIntegrationV2GuardTest {
    @TempDir Path temp;
    static AiProperties properties(){var p=new AiProperties();p.setEnabled(true);p.setApiKey("synthetic-external-integration-only");p.setModel(ExternalIntegrationV2Guard.MODEL);p.setWebSearchEnabled(true);p.setWebSearchAllowedDomains(ExternalIntegrationV2Guard.DOMAINS);return p;}
    static Response response(String wire){try{return com.openai.core.ObjectMappers.jsonMapper().readValue(wire,Response.class);}catch(Exception e){throw new AssertionError(e);}}
    static Response complete(){return complete(ExternalIntegrationV2Guard.scenarios().get(0));}
    static Response complete(ExternalIntegrationV2Guard.Scenario s){return response(ExternalIntegrationV2OfflineTest.envelope(ExternalIntegrationV2OfflineTest.classification(s),List.of()));}
    static ResponseCreateParams params(ExternalIntegrationV2Guard.Scenario scenario){
        var sdk=mock(com.openai.client.OpenAIClient.class,RETURNS_DEEP_STUBS);var captured=new AtomicReference<ResponseCreateParams>();
        when(sdk.responses().create(any(ResponseCreateParams.class),any(RequestOptions.class))).thenAnswer(a->{captured.set(a.getArgument(0));return response(ExternalIntegrationV2OfflineTest.envelope(ExternalIntegrationV2OfflineTest.classification(scenario),List.of()));});
        new OpenAiClient(sdk,properties()).classify(List.of(new AiMessage(AiMessage.Role.USER,scenario.question())),new TurnBudget(properties()));return captured.get();
    }
    static ResponseCreateParams webParams(ExternalIntegrationV2Guard.Scenario scenario,WebSearchRequest.OttWork work){
        var sdk=mock(com.openai.client.OpenAIClient.class,RETURNS_DEEP_STUBS);var captured=new AtomicReference<ResponseCreateParams>();
        when(sdk.responses().create(any(ResponseCreateParams.class),any(RequestOptions.class))).thenAnswer(a->{captured.set(a.getArgument(0));return response(ExternalIntegrationV2OfflineTest.webEnvelope(scenario));});
        var budget=new TurnBudget(properties());budget.consume(new com.example.recommend.chat.dto.ChatResponse.Usage(10,3,13));
        new OpenAiClient(sdk,properties()).searchWebEvidence(new WebSearchRequest(WebSearchRequest.Purpose.valueOf(scenario.purpose()),scenario.purpose().equals("OTT_KR")?"한국 OTT 작품 페이지와 승인된 보조자료 확인":"확정된 작품의 한국 보조자료 확인",work),budget,Duration.ofSeconds(5));return captured.get();
    }
    @Test void duplicateMarkerSurvivesCloseAndRefusesAnotherOwner(){
        try(var guard=new ExternalIntegrationV2Guard(temp,()->0L)){assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->new ExternalIntegrationV2Guard(temp,()->0L));}
        assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->new ExternalIntegrationV2Guard(temp,()->0L));assertTrue(Files.exists(temp.resolve("run.lock")));
    }
    @Test void unreviewedModelStorageOptionsAndSizeStopBeforeReservation(){
        var scenario=ExternalIntegrationV2Guard.scenarios().get(0);var original=params(scenario);
        for(var bad:List.of(original.toBuilder().model("other").build(),original.toBuilder().store(true).build(),original.toBuilder().maxOutputTokens(801).build(),original.toBuilder().instructions("가".repeat(17000)).build())){
            try(var guard=new ExternalIntegrationV2Guard(temp.resolve(UUID.randomUUID().toString()),()->0L)){
                guard.begin(scenario,null);assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->guard.reserve(bad));assertEquals(BigDecimal.ZERO,guard.reserved());assertEquals(0,guard.requestCount());assertThrows(ExternalIntegrationV2Guard.Stopped.class,guard::assertOpen);
            }
        }
    }
    @Test void questionDriftOutOfOrderAndExtraGenerationNeverReserve(){
        var a=ExternalIntegrationV2Guard.scenarios().get(0);
        try(var g=new ExternalIntegrationV2Guard(temp.resolve("order"),()->0L)){assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.begin(ExternalIntegrationV2Guard.scenarios().get(1),null));assertEquals(0,g.requestCount());}
        try(var g=new ExternalIntegrationV2Guard(temp.resolve("question"),()->0L)){g.begin(a,null);assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.reserve(params(a).toBuilder().input("private-other-question").build()));assertEquals(0,g.requestCount());}
        try(var g=new ExternalIntegrationV2Guard(temp.resolve("extra"),()->0L)){g.begin(a,null);g.reserve(params(a));g.observed(complete());assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.reserve(params(a)));assertEquals(1,g.requestCount());}
    }
    @Test void incompleteOrMissingUsagePreservesReservationAndCannotContinue(){
        String good=ExternalIntegrationV2OfflineTest.envelope("{}",List.of());
        for(String wire:List.of(good.replace("\"status\":\"completed\"","\"status\":\"incomplete\""),good.replaceAll("\"usage\":\\{[^}]*\\}","\"usage\":null"))){
            try(var g=new ExternalIntegrationV2Guard(temp.resolve(UUID.randomUUID().toString()),()->0L)){
                g.begin(ExternalIntegrationV2Guard.scenarios().get(0),null);g.reserve(params(ExternalIntegrationV2Guard.scenarios().get(0)));assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.observed(response(wire)));assertEquals(new BigDecimal("0.02"),g.reserved());assertThrows(ExternalIntegrationV2Guard.Stopped.class,g::finish);
            }
        }
    }
    @Test void webIdentityDriftAndMultipleBillableSearchesStopWithoutExtraCall(){
        var a1=ExternalIntegrationV2Guard.scenarios().get(0);var a2=ExternalIntegrationV2Guard.scenarios().get(1);var target=new WebSearchRequest.OttWork(ExternalIntegrationV2OfflineTest.TV,"TV","2023-10-13");
        try(var g=new ExternalIntegrationV2Guard(temp.resolve("billing"),()->0L)){
            g.begin(a1,null);g.reserve(params(a1));g.observed(complete());g.finish();g.begin(a2,target);g.reserve(params(a2));g.observed(complete(a2));g.reserve(webParams(a2,target));
            var raw=ExternalIntegrationV2OfflineTest.webEnvelope(a2).replace("\"num_requests\":1","\"num_requests\":2");assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.observed(response(raw)));assertEquals(new BigDecimal("0.27"),g.reserved());assertEquals(3,g.requestCount());
        }
        try(var g=new ExternalIntegrationV2Guard(temp.resolve("identity"),()->0L)){
            g.begin(a1,null);g.reserve(params(a1));g.observed(complete());g.finish();
            assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.begin(a2,new WebSearchRequest.OttWork("다른 작품","TV","2023-10-13")));assertEquals(1,g.requestCount());
        }
    }
    @Test void sdkDeadlineAndSixPerMinuteAreFailClosed(){
        var clock=new AtomicLong();try(var g=new ExternalIntegrationV2Guard(temp.resolve("deadline"),clock::get)){g.begin(ExternalIntegrationV2Guard.scenarios().get(0),null);clock.set(Duration.ofMinutes(15).toNanos());assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.reserve(params(ExternalIntegrationV2Guard.scenarios().get(0))));assertEquals(0,g.requestCount());}
        try(var g=new ExternalIntegrationV2Guard(temp.resolve("rate"),()->0L)){
            for(var s:ExternalIntegrationV2Guard.scenarios().subList(0,4)){
                g.begin(s,s.purpose()==null?null:new WebSearchRequest.OttWork(ExternalIntegrationV2OfflineTest.TV,"TV","2023-10-13"));g.reserve(params(s));g.observed(complete(s));
                if(s.purpose()!=null){var web=webParams(s,new WebSearchRequest.OttWork(ExternalIntegrationV2OfflineTest.TV,"TV","2023-10-13"));if(s.id().equals("A4")){assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.reserve(web));break;}g.reserve(web);g.observed(response(ExternalIntegrationV2OfflineTest.webEnvelope(s)));}g.finish();
            }assertEquals(6,g.requestCount());
        }
    }
    @Test void unwritableJournalAndConcurrentDuplicatesCannotPass(){
        var s=ExternalIntegrationV2Guard.scenarios().get(0);var p=params(s);var g=new ExternalIntegrationV2Guard(temp.resolve("closed"),()->0L);g.begin(s,null);g.close();assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.reserve(p));assertThrows(ExternalIntegrationV2Guard.Stopped.class,g::assertOpen);
        try(var concurrent=new ExternalIntegrationV2Guard(temp.resolve("concurrent"),()->0L)){
            concurrent.begin(s,null);var workers=Executors.newFixedThreadPool(2);try{var calls=List.of(workers.submit(()->{try{concurrent.reserve(p);return true;}catch(ExternalIntegrationV2Guard.Stopped e){return false;}}),workers.submit(()->{try{concurrent.reserve(p);return true;}catch(ExternalIntegrationV2Guard.Stopped e){return false;}}));assertNotEquals(calls.get(0).get(),calls.get(1).get());assertEquals(1,concurrent.requestCount());}catch(Exception e){throw new AssertionError(e);}finally{workers.shutdownNow();}
        }
    }
    @Test void realSdkErrorIsSingleAttemptSanitizedAndReservationIsRetained()throws Exception{
        var calls=new AtomicInteger();var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/v1/responses",e->{try{calls.incrementAndGet();byte[] bytes="{\"error\":{\"message\":\"private-upstream-marker\",\"type\":\"server_error\"}}".getBytes(StandardCharsets.UTF_8);e.getResponseHeaders().set("Content-Type","application/json");e.getResponseHeaders().set("x-should-retry","true");e.sendResponseHeaders(503,bytes.length);e.getResponseBody().write(bytes);}finally{e.close();}});server.start();
        try(var g=new ExternalIntegrationV2Guard(temp,()->0L);var client=new OpenAiClient(ExternalIntegrationV2Guard.offlineSdk(properties(),"http://127.0.0.1:"+server.getAddress().getPort()+"/v1",g),properties())){
            var s=ExternalIntegrationV2Guard.scenarios().get(0);g.begin(s,null);var error=assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->client.classify(List.of(new AiMessage(AiMessage.Role.USER,s.question())),new TurnBudget(properties())));assertFalse(error.toString().contains("private-upstream-marker"));assertEquals(1,calls.get());assertEquals(new BigDecimal("0.02"),g.reserved());assertThrows(ExternalIntegrationV2Guard.Stopped.class,g::assertOpen);
            String journal=Files.readString(temp.resolve("journal.jsonl"));assertTrue(journal.contains("SDK_EXCEPTION_BILLING_UNKNOWN"));assertFalse(journal.contains("private-upstream-marker"));assertFalse(journal.contains("synthetic-external-integration-only"));assertFalse(journal.contains(s.question()));
        }finally{server.stop(0);}
    }
    @Test void remoteOriginAndRealKeysCannotConstructOfflineTransport(){
        try(var g=new ExternalIntegrationV2Guard(temp,()->0L)){assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->ExternalIntegrationV2Guard.offlineSdk(properties(),"https://api.openai.com/v1",g));var p=properties();p.setApiKey("different-key");assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->ExternalIntegrationV2Guard.offlineSdk(p,"http://127.0.0.1:1/v1",g));}
    }
    @Test void redirectDoesNotReachAnotherEndpoint()throws Exception{
        var reached=new AtomicInteger();var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/v1/responses",e->{try{e.getResponseHeaders().set("Location","http://127.0.0.1:"+server.getAddress().getPort()+"/escape");e.sendResponseHeaders(302,-1);}finally{e.close();}});
        server.createContext("/escape",e->{reached.incrementAndGet();e.sendResponseHeaders(500,-1);e.close();});server.start();
        try(var g=new ExternalIntegrationV2Guard(temp,()->0L);var client=new OpenAiClient(ExternalIntegrationV2Guard.offlineSdk(properties(),"http://127.0.0.1:"+server.getAddress().getPort()+"/v1",g),properties())){
            var s=ExternalIntegrationV2Guard.scenarios().get(0);g.begin(s,null);assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->client.classify(List.of(new AiMessage(AiMessage.Role.USER,s.question())),new TurnBudget(properties())));assertEquals(0,reached.get());assertEquals(1,g.requestCount());
        }finally{server.stop(0);}
    }
    @Test void realSdkTimeoutRetainsReservationAndNeverRetries()throws Exception{
        var calls=new AtomicInteger();var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);var workers=Executors.newCachedThreadPool();server.setExecutor(workers);
        server.createContext("/v1/responses",e->{try{calls.incrementAndGet();Thread.sleep(1600);e.sendResponseHeaders(500,-1);}catch(Exception ignored){}finally{e.close();}});server.start();
        var p=properties();p.setTimeoutSeconds(1);
        try(var g=new ExternalIntegrationV2Guard(temp,()->0L);var client=new OpenAiClient(ExternalIntegrationV2Guard.offlineSdk(p,"http://127.0.0.1:"+server.getAddress().getPort()+"/v1",g),p)){
            var s=ExternalIntegrationV2Guard.scenarios().get(0);g.begin(s,null);assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->client.classify(List.of(new AiMessage(AiMessage.Role.USER,s.question())),new TurnBudget(p)));assertEquals(1,calls.get());assertEquals(new BigDecimal("0.02"),g.reserved());assertThrows(ExternalIntegrationV2Guard.Stopped.class,g::assertOpen);
        }finally{server.stop(0);workers.shutdownNow();}
    }
    static WebSearchRequest.OttWork work(ExternalIntegrationV2Guard.Scenario s){
        return s.purpose()==null?null:new WebSearchRequest.OttWork(s.room().equals("A")?ExternalIntegrationV2OfflineTest.TV:ExternalIntegrationV2OfflineTest.MOVIE,
                s.room().equals("A")?"TV":"MOVIE",s.room().equals("A")?"2023-10-13":ExternalIntegrationV2OfflineTest.MOVIE_DATE);
    }
    static void advance(ExternalIntegrationV2Guard g,int until,AtomicLong clock){
        for(var s:ExternalIntegrationV2Guard.scenarios().subList(0,until)){
            g.begin(s,work(s));g.reserve(params(s));g.observed(complete(s));clock.addAndGet(Duration.ofSeconds(11).toNanos());
            if(s.purpose()!=null){g.reserve(webParams(s,work(s)));g.observed(response(ExternalIntegrationV2OfflineTest.webEnvelope(s)));clock.addAndGet(Duration.ofSeconds(11).toNanos());}
            g.finish();
        }
    }
    @Test void classifierRouteMediaAndReferenceMismatchStopBeforeAnyTmdbDispatch(){
        for(int index:List.of(0,2,4,5,9,10)){
            var clock=new AtomicLong();var s=ExternalIntegrationV2Guard.scenarios().get(index);
            try(var g=new ExternalIntegrationV2Guard(temp.resolve("mismatch"+index),clock::get)){
                advance(g,index,clock);g.begin(s,work(s));g.reserve(params(s));var reserved=g.reserved();
                String text=ExternalIntegrationV2OfflineTest.classification(s);
                text=s.id().equals("A1")?text.replace("amazing digital circus","different movie")
                        :s.id().equals("B1")?text.replace("\"media\":\"MOVIE\"","\"media\":\"ANY\"")
                        :s.id().equals("D1")?text.replace("\"media\":\"ANY\"","\"media\":\"TV\"")
                        :s.id().equals("A3")?text.replace("\"referencePosition\":0","\"referencePosition\":1")
                        :text.replace("\"comparison\":false","\"comparison\":true");
                String wrong=text;assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.observed(response(ExternalIntegrationV2OfflineTest.envelope(wrong,List.of()))));
                assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.tmdbAttempt("SEARCH"));
                assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.reserve(params(s)));
                assertEquals(0,g.tmdbCount());assertEquals(reserved,g.reserved());
            }
        }
    }
    @Test void tmdbAttemptsAreBoundedAndCatalogSearchCannotDispatch(){
        var a=ExternalIntegrationV2Guard.scenarios().get(0);
        try(var g=new ExternalIntegrationV2Guard(temp.resolve("tmdb-cap"),()->0L)){
            g.begin(a,null);g.reserve(params(a));g.observed(complete());
            for(int i=0;i<3;i++)g.tmdbAttempt("TV:261145");
            assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.tmdbAttempt("TV:261145"));assertEquals(3,g.tmdbCount());
        }
        var clock=new AtomicLong();try(var g=new ExternalIntegrationV2Guard(temp.resolve("catalog-search"),clock::get)){
            advance(g,5,clock);var b=ExternalIntegrationV2Guard.scenarios().get(5);g.begin(b,null);g.reserve(params(b));g.observed(complete(b));
            assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.tmdbAttempt("SEARCH"));assertEquals(0,g.tmdbCount());
        }
    }
    @Test void sharedOutputBudgetRejectsExtraWebTokensBeforeReservation(){
        var clock=new AtomicLong();try(var g=new ExternalIntegrationV2Guard(temp.resolve("shared-output"),clock::get)){
            advance(g,1,clock);var a2=ExternalIntegrationV2Guard.scenarios().get(1);g.begin(a2,work(a2));g.reserve(params(a2));g.observed(complete(a2));
            var before=g.reserved();assertThrows(ExternalIntegrationV2Guard.Stopped.class,()->g.reserve(webParams(a2,work(a2)).toBuilder().maxOutputTokens(798).build()));assertEquals(before,g.reserved());
        }
    }
}
