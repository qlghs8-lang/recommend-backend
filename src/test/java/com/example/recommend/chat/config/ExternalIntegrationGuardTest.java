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

class ExternalIntegrationGuardTest {
    @TempDir Path temp;
    static AiProperties properties(){var p=new AiProperties();p.setEnabled(true);p.setApiKey("synthetic-external-integration-only");p.setModel(ExternalIntegrationGuard.MODEL);p.setWebSearchEnabled(true);p.setWebSearchAllowedDomains(ExternalIntegrationGuard.DOMAINS);return p;}
    static Response response(String wire){try{return com.openai.core.ObjectMappers.jsonMapper().readValue(wire,Response.class);}catch(Exception e){throw new AssertionError(e);}}
    static Response complete(){return response(ExternalIntegrationOfflineTest.envelope(ExternalIntegrationOfflineTest.classification(ExternalIntegrationGuard.scenarios().get(0)),List.of()));}
    static ResponseCreateParams params(ExternalIntegrationGuard.Scenario scenario){
        var sdk=mock(com.openai.client.OpenAIClient.class,RETURNS_DEEP_STUBS);var captured=new AtomicReference<ResponseCreateParams>();
        when(sdk.responses().create(any(ResponseCreateParams.class),any(RequestOptions.class))).thenAnswer(a->{captured.set(a.getArgument(0));return response(ExternalIntegrationOfflineTest.envelope(ExternalIntegrationOfflineTest.classification(scenario),List.of()));});
        new OpenAiClient(sdk,properties()).classify(List.of(new AiMessage(AiMessage.Role.USER,scenario.question())),new TurnBudget(properties()));return captured.get();
    }
    static ResponseCreateParams webParams(ExternalIntegrationGuard.Scenario scenario,WebSearchRequest.OttWork work){
        var sdk=mock(com.openai.client.OpenAIClient.class,RETURNS_DEEP_STUBS);var captured=new AtomicReference<ResponseCreateParams>();
        when(sdk.responses().create(any(ResponseCreateParams.class),any(RequestOptions.class))).thenAnswer(a->{captured.set(a.getArgument(0));return response(ExternalIntegrationOfflineTest.webEnvelope(scenario));});
        var budget=new TurnBudget(properties());budget.consume(new com.example.recommend.chat.dto.ChatResponse.Usage(10,3,13));
        new OpenAiClient(sdk,properties()).searchWebEvidence(new WebSearchRequest(WebSearchRequest.Purpose.valueOf(scenario.purpose()),scenario.purpose().equals("OTT_KR")?"한국 OTT 작품 페이지와 승인된 보조자료 확인":"확정된 작품의 한국 보조자료 확인",work),budget,Duration.ofSeconds(5));return captured.get();
    }
    @Test void duplicateMarkerSurvivesCloseAndRefusesAnotherOwner(){
        try(var guard=new ExternalIntegrationGuard(temp,()->0L)){assertThrows(ExternalIntegrationGuard.Stopped.class,()->new ExternalIntegrationGuard(temp,()->0L));}
        assertThrows(ExternalIntegrationGuard.Stopped.class,()->new ExternalIntegrationGuard(temp,()->0L));assertTrue(Files.exists(temp.resolve("run.lock")));
    }
    @Test void unreviewedModelStorageOptionsAndSizeStopBeforeReservation(){
        var scenario=ExternalIntegrationGuard.scenarios().get(0);var original=params(scenario);
        for(var bad:List.of(original.toBuilder().model("other").build(),original.toBuilder().store(true).build(),original.toBuilder().maxOutputTokens(801).build(),original.toBuilder().instructions("가".repeat(17000)).build())){
            try(var guard=new ExternalIntegrationGuard(temp.resolve(UUID.randomUUID().toString()),()->0L)){
                guard.begin(scenario,null);assertThrows(ExternalIntegrationGuard.Stopped.class,()->guard.reserve(bad));assertEquals(BigDecimal.ZERO,guard.reserved());assertEquals(0,guard.requestCount());assertThrows(ExternalIntegrationGuard.Stopped.class,guard::assertOpen);
            }
        }
    }
    @Test void questionDriftOutOfOrderAndExtraGenerationNeverReserve(){
        var a=ExternalIntegrationGuard.scenarios().get(0);
        try(var g=new ExternalIntegrationGuard(temp.resolve("order"),()->0L)){assertThrows(ExternalIntegrationGuard.Stopped.class,()->g.begin(ExternalIntegrationGuard.scenarios().get(1),null));assertEquals(0,g.requestCount());}
        try(var g=new ExternalIntegrationGuard(temp.resolve("question"),()->0L)){g.begin(a,null);assertThrows(ExternalIntegrationGuard.Stopped.class,()->g.reserve(params(a).toBuilder().input("private-other-question").build()));assertEquals(0,g.requestCount());}
        try(var g=new ExternalIntegrationGuard(temp.resolve("extra"),()->0L)){g.begin(a,null);g.reserve(params(a));g.observed(complete());assertThrows(ExternalIntegrationGuard.Stopped.class,()->g.reserve(params(a)));assertEquals(1,g.requestCount());}
    }
    @Test void incompleteOrMissingUsagePreservesReservationAndCannotContinue(){
        String good=ExternalIntegrationOfflineTest.envelope("{}",List.of());
        for(String wire:List.of(good.replace("\"status\":\"completed\"","\"status\":\"incomplete\""),good.replaceAll("\"usage\":\\{[^}]*\\}","\"usage\":null"))){
            try(var g=new ExternalIntegrationGuard(temp.resolve(UUID.randomUUID().toString()),()->0L)){
                g.begin(ExternalIntegrationGuard.scenarios().get(0),null);g.reserve(params(ExternalIntegrationGuard.scenarios().get(0)));assertThrows(ExternalIntegrationGuard.Stopped.class,()->g.observed(response(wire)));assertEquals(new BigDecimal("0.02"),g.reserved());assertThrows(ExternalIntegrationGuard.Stopped.class,g::finish);
            }
        }
    }
    @Test void webIdentityDriftAndMultipleBillableSearchesStopWithoutExtraCall(){
        var a1=ExternalIntegrationGuard.scenarios().get(0);var a2=ExternalIntegrationGuard.scenarios().get(1);var target=new WebSearchRequest.OttWork(ExternalIntegrationOfflineTest.TV,"TV","2023-10-13");
        try(var g=new ExternalIntegrationGuard(temp.resolve("billing"),()->0L)){
            g.begin(a1,null);g.reserve(params(a1));g.observed(complete());g.finish();g.begin(a2,target);g.reserve(params(a2));g.observed(complete());g.reserve(webParams(a2,target));
            var raw=ExternalIntegrationOfflineTest.webEnvelope(a2).replace("\"num_requests\":1","\"num_requests\":2");assertThrows(ExternalIntegrationGuard.Stopped.class,()->g.observed(response(raw)));assertEquals(new BigDecimal("0.27"),g.reserved());assertEquals(3,g.requestCount());
        }
        try(var g=new ExternalIntegrationGuard(temp.resolve("identity"),()->0L)){
            g.begin(a1,null);g.reserve(params(a1));g.observed(complete());g.finish();g.begin(a2,new WebSearchRequest.OttWork("다른 작품","TV","2023-10-13"));g.reserve(params(a2));g.observed(complete());assertThrows(ExternalIntegrationGuard.Stopped.class,()->g.reserve(webParams(a2,target)));assertEquals(2,g.requestCount());
        }
    }
    @Test void sdkDeadlineAndSixPerMinuteAreFailClosed(){
        var clock=new AtomicLong();try(var g=new ExternalIntegrationGuard(temp.resolve("deadline"),clock::get)){g.begin(ExternalIntegrationGuard.scenarios().get(0),null);clock.set(Duration.ofMinutes(15).toNanos());assertThrows(ExternalIntegrationGuard.Stopped.class,()->g.reserve(params(ExternalIntegrationGuard.scenarios().get(0))));assertEquals(0,g.requestCount());}
        try(var g=new ExternalIntegrationGuard(temp.resolve("rate"),()->0L)){
            for(var s:ExternalIntegrationGuard.scenarios().subList(0,4)){
                g.begin(s,s.purpose()==null?null:new WebSearchRequest.OttWork(ExternalIntegrationOfflineTest.TV,"TV","2023-10-13"));g.reserve(params(s));g.observed(complete());
                if(s.purpose()!=null){var web=webParams(s,new WebSearchRequest.OttWork(ExternalIntegrationOfflineTest.TV,"TV","2023-10-13"));if(s.id().equals("A4")){assertThrows(ExternalIntegrationGuard.Stopped.class,()->g.reserve(web));break;}g.reserve(web);g.observed(response(ExternalIntegrationOfflineTest.webEnvelope(s)));}g.finish();
            }assertEquals(6,g.requestCount());
        }
    }
    @Test void unwritableJournalAndConcurrentDuplicatesCannotPass(){
        var s=ExternalIntegrationGuard.scenarios().get(0);var p=params(s);var g=new ExternalIntegrationGuard(temp.resolve("closed"),()->0L);g.begin(s,null);g.close();assertThrows(ExternalIntegrationGuard.Stopped.class,()->g.reserve(p));assertThrows(ExternalIntegrationGuard.Stopped.class,g::assertOpen);
        try(var concurrent=new ExternalIntegrationGuard(temp.resolve("concurrent"),()->0L)){
            concurrent.begin(s,null);var workers=Executors.newFixedThreadPool(2);try{var calls=List.of(workers.submit(()->{try{concurrent.reserve(p);return true;}catch(ExternalIntegrationGuard.Stopped e){return false;}}),workers.submit(()->{try{concurrent.reserve(p);return true;}catch(ExternalIntegrationGuard.Stopped e){return false;}}));assertNotEquals(calls.get(0).get(),calls.get(1).get());assertEquals(1,concurrent.requestCount());}catch(Exception e){throw new AssertionError(e);}finally{workers.shutdownNow();}
        }
    }
    @Test void realSdkErrorIsSingleAttemptSanitizedAndReservationIsRetained()throws Exception{
        var calls=new AtomicInteger();var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/v1/responses",e->{try{calls.incrementAndGet();byte[] bytes="{\"error\":{\"message\":\"private-upstream-marker\",\"type\":\"server_error\"}}".getBytes(StandardCharsets.UTF_8);e.getResponseHeaders().set("Content-Type","application/json");e.getResponseHeaders().set("x-should-retry","true");e.sendResponseHeaders(503,bytes.length);e.getResponseBody().write(bytes);}finally{e.close();}});server.start();
        try(var g=new ExternalIntegrationGuard(temp,()->0L);var client=new OpenAiClient(ExternalIntegrationGuard.offlineSdk(properties(),"http://127.0.0.1:"+server.getAddress().getPort()+"/v1",g),properties())){
            var s=ExternalIntegrationGuard.scenarios().get(0);g.begin(s,null);var error=assertThrows(ExternalIntegrationGuard.Stopped.class,()->client.classify(List.of(new AiMessage(AiMessage.Role.USER,s.question())),new TurnBudget(properties())));assertFalse(error.toString().contains("private-upstream-marker"));assertEquals(1,calls.get());assertEquals(new BigDecimal("0.02"),g.reserved());assertThrows(ExternalIntegrationGuard.Stopped.class,g::assertOpen);
            String journal=Files.readString(temp.resolve("journal.jsonl"));assertTrue(journal.contains("SDK_EXCEPTION_BILLING_UNKNOWN"));assertFalse(journal.contains("private-upstream-marker"));assertFalse(journal.contains("synthetic-external-integration-only"));assertFalse(journal.contains(s.question()));
        }finally{server.stop(0);}
    }
    @Test void remoteOriginAndRealKeysCannotConstructOfflineTransport(){
        try(var g=new ExternalIntegrationGuard(temp,()->0L)){assertThrows(ExternalIntegrationGuard.Stopped.class,()->ExternalIntegrationGuard.offlineSdk(properties(),"https://api.openai.com/v1",g));var p=properties();p.setApiKey("different-key");assertThrows(ExternalIntegrationGuard.Stopped.class,()->ExternalIntegrationGuard.offlineSdk(p,"http://127.0.0.1:1/v1",g));}
    }
    @Test void redirectDoesNotReachAnotherEndpoint()throws Exception{
        var reached=new AtomicInteger();var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/v1/responses",e->{try{e.getResponseHeaders().set("Location","http://127.0.0.1:"+server.getAddress().getPort()+"/escape");e.sendResponseHeaders(302,-1);}finally{e.close();}});
        server.createContext("/escape",e->{reached.incrementAndGet();e.sendResponseHeaders(500,-1);e.close();});server.start();
        try(var g=new ExternalIntegrationGuard(temp,()->0L);var client=new OpenAiClient(ExternalIntegrationGuard.offlineSdk(properties(),"http://127.0.0.1:"+server.getAddress().getPort()+"/v1",g),properties())){
            var s=ExternalIntegrationGuard.scenarios().get(0);g.begin(s,null);assertThrows(ExternalIntegrationGuard.Stopped.class,()->client.classify(List.of(new AiMessage(AiMessage.Role.USER,s.question())),new TurnBudget(properties())));assertEquals(0,reached.get());assertEquals(1,g.requestCount());
        }finally{server.stop(0);}
    }
    @Test void realSdkTimeoutRetainsReservationAndNeverRetries()throws Exception{
        var calls=new AtomicInteger();var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);var workers=Executors.newCachedThreadPool();server.setExecutor(workers);
        server.createContext("/v1/responses",e->{try{calls.incrementAndGet();Thread.sleep(1600);e.sendResponseHeaders(500,-1);}catch(Exception ignored){}finally{e.close();}});server.start();
        var p=properties();p.setTimeoutSeconds(1);
        try(var g=new ExternalIntegrationGuard(temp,()->0L);var client=new OpenAiClient(ExternalIntegrationGuard.offlineSdk(p,"http://127.0.0.1:"+server.getAddress().getPort()+"/v1",g),p)){
            var s=ExternalIntegrationGuard.scenarios().get(0);g.begin(s,null);assertThrows(ExternalIntegrationGuard.Stopped.class,()->client.classify(List.of(new AiMessage(AiMessage.Role.USER,s.question())),new TurnBudget(p)));assertEquals(1,calls.get());assertEquals(new BigDecimal("0.02"),g.reserved());assertThrows(ExternalIntegrationGuard.Stopped.class,g::assertOpen);
        }finally{server.stop(0);workers.shutdownNow();}
    }
}
