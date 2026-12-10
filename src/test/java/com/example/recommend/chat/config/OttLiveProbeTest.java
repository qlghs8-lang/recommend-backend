package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.service.ChatException;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.*;
import org.junit.jupiter.api.io.TempDir;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static org.junit.jupiter.api.Assertions.*;

class OttLiveProbeTest {
    @TempDir Path folder;
    HttpServer server;ExecutorService workers;AiProperties properties;com.openai.client.OpenAIClient sdk;
    OpenAiClient client;OttLiveProbe.Journal journal;AtomicInteger calls=new AtomicInteger();boolean fail;
    String sourceUrl,sourceTitle;
    Long billedSearches;boolean pendingPage;
    @BeforeEach void start()throws Exception{
        server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);workers=Executors.newCachedThreadPool();server.setExecutor(workers);
        server.createContext("/v1/responses",exchange->{try{
            calls.incrementAndGet();String request=new String(exchange.getRequestBody().readAllBytes(),StandardCharsets.UTF_8);
            var root=OttLiveProbe.JSON.readTree(request);var work=OttLiveProbe.JSON.readTree(root.path("input").asString()).path("work");
            String title=work.path("title").asString();String url=sourceUrl==null?"https://www.netflix.com/kr/title/123":sourceUrl;
            String text=OttWebSearchClientTest.envelope(url).replace("확인 작품 - 나무위키",sourceTitle==null?title+" | 넷플릭스":sourceTitle).replace("\"model\":\"synthetic\"","\"model\":\"gpt-6-luna\"");
            if(billedSearches!=null || pendingPage){
                var node=(tools.jackson.databind.node.ObjectNode)OttLiveProbe.JSON.readTree(text);
                if(billedSearches!=null)node.putPOJO("tool_usage",Map.of("web_search",Map.of("num_requests",billedSearches)));
                if(pendingPage)((tools.jackson.databind.node.ArrayNode)node.path("output")).insertPOJO(1,Map.of("type","web_search_call","id","ws_pending","status","searching","action",Map.of("type","open_page","url",url)));
                text=node.toString();
            }
            int status=fail?429:200;if(fail)text="{\"error\":{\"message\":\"private-pilot-key\",\"type\":\"rate_limit_exceeded\"}}";
            byte[] body=text.getBytes(StandardCharsets.UTF_8);exchange.getResponseHeaders().set("Content-Type","application/json");exchange.sendResponseHeaders(status,body.length);exchange.getResponseBody().write(body);
        }finally{exchange.close();}});server.start();
        properties=new AiProperties();properties.setEnabled(true);properties.setModel(OttLiveProbe.MODEL);properties.setApiKey("synthetic-pilot-key");
        properties.setWebSearchEnabled(true);properties.setWebSearchAllowedDomains(List.of("netflix.com","tv.apple.com","namu.wiki"));
        sdk=AiConfig.createSdk(properties,"http://127.0.0.1:"+server.getAddress().getPort()+"/v1");journal=new OttLiveProbe.Journal(folder);
        client=new OpenAiClient(OttLiveProbe.observe(sdk,journal),properties);
    }
    @AfterEach void stop(){sdk.close();server.stop(0);workers.shutdownNow();}
    List<OttLiveProbe.Work> works(){return List.of(new OttLiveProbe.Work(1,"MOVIE",11,"공개 영화","공개 줄거리","drama","2020-01-02",90,null),
            new OttLiveProbe.Work(2,"TV",12,"공개 시리즈","공개 줄거리","drama","2020-01-02",null,40));}
    @Test void twoProductSearchesRecordMetadataAndBoundedReservationsWithoutKeys()throws Exception{
        var report=OttLiveProbe.check(works(),properties,client,journal);assertEquals("PASS",report.get("status"));assertEquals(2,calls.get());
        String text=Files.readString(folder.resolve("attempts.json"));assertTrue(text.contains("0.20"));assertTrue(text.contains("inputTokens"));assertTrue(text.contains("responseId"));
        assertFalse(text.contains("synthetic-pilot-key"));assertFalse(text.contains("Authorization"));assertEquals(2,journal.attempts.size());
    }
    @Test void thirdRequestFailsBeforeNetworkAndNeverReleasesPriorReservations(){
        var request=new WebSearchRequest(WebSearchRequest.Purpose.OTT_KR,"공개 자료",new WebSearchRequest.OttWork("공개 영화","MOVIE","2020-01-02"));
        client.searchWebEvidence(request,new TurnBudget(properties));client.searchWebEvidence(request,new TurnBudget(properties));
        assertThrows(IllegalStateException.class,()->client.searchWebEvidence(request,new TurnBudget(properties)));assertEquals(2,calls.get());assertEquals(2,journal.attempts.size());
    }
    @Test void providerErrorStopsSecondWorkAndPreservesUnknownBillingWithoutDetails()throws Exception{
        fail=true;var report=OttLiveProbe.check(works(),properties,client,journal);assertEquals("STOPPED_REVIEW_REQUIRED",report.get("status"));assertEquals(1,calls.get());
        String text=Files.readString(folder.resolve("attempts.json"));assertTrue(text.contains("UNKNOWN"));assertTrue(text.contains("429"));assertFalse(text.contains("private-pilot-key"));
    }
    @Test void malformedPublicScopeCannotDispatch(){
        assertThrows(IllegalArgumentException.class,()->OttLiveProbe.check(List.of(works().get(0)),properties,client,journal));assertEquals(0,calls.get());
    }
    @Test void rejectedCitationProducesSafeReasonEvenWhenMetadataCannotBeRetained()throws Exception{
        sourceUrl="https://www.netflix.com/kr/title/123?token=private-query-secret";
        var report=OttLiveProbe.check(works(),properties,client,journal);
        assertEquals("STOPPED_REVIEW_REQUIRED",report.get("status"));assertEquals(1,calls.get());
        var saved=OttLiveProbe.JSON.readTree(folder.resolve("attempts.json").toFile());var attempt=saved.path("attempts").get(0);
        assertEquals(1,attempt.path("citationCount").asInt());assertEquals(1,attempt.path("citationDecisions").path("QUERY_NOT_ALLOWED").asInt());
        String text=Files.readString(folder.resolve("attempts.json"));assertFalse(text.contains("private-query-secret"));
        assertFalse(text.contains(sourceUrl));assertFalse(text.contains("공개 영화"));assertFalse(text.contains("citationMetadata"));
    }
    @Test void sdkAndObserverAgreeOnNormalizedAppleCitationWithoutSavingItsRawFields()throws Exception{
        sourceUrl="https://tv.apple.com/kr/movie/example/umc.cmc.abc123?action=play&utm_source=private-marker";
        sourceTitle="\u200e공개 영화 - Apple\u00a0TV";
        var request=new WebSearchRequest(WebSearchRequest.Purpose.OTT_KR,"공개 자료",new WebSearchRequest.OttWork("공개 영화","MOVIE","2020-01-02"));
        var evidence=client.searchWebEvidence(request,new TurnBudget(properties));
        var result=KoreanOttSources.assess(evidence.passages().get(0).citations().get(0),request.work(),Set.of("tv.apple.com"));
        assertEquals(KoreanOttSources.Reason.ACCEPTED,result.reason());assertFalse(result.candidate().orElseThrow().url().contains("?"));
        var saved=OttLiveProbe.JSON.readTree(folder.resolve("attempts.json").toFile()).path("attempts").get(0);
        assertEquals(1,saved.path("citationDecisions").path("ACCEPTED").asInt());assertEquals(1,calls.get());
        String text=Files.readString(folder.resolve("attempts.json"));assertFalse(text.contains("private-marker"));
        assertFalse(text.contains("tv.apple.com"));assertFalse(text.contains("공개 영화"));assertFalse(text.contains("synthetic-pilot-key"));
    }
    @Test void providerBillableZeroAndIgnoredPendingActionAreRecordedWithoutChargingAnExtraToolProxy()throws Exception{
        billedSearches=0L;pendingPage=true;
        var report=OttLiveProbe.check(works(),properties,client,journal);assertEquals("PASS",report.get("status"));
        var saved=OttLiveProbe.JSON.readTree(folder.resolve("attempts.json").toFile()).path("attempts").get(0);
        assertEquals(0,saved.path("reportedBillableSearches").asLong());assertEquals("PROVIDER_TOOL_USAGE",saved.path("billingBasis").asString());
        assertEquals("0.000007975",saved.path("conservativeUsageProxyUsd").asString());
        assertEquals("ACCEPTED",saved.path("evidenceDecision").asString());assertEquals(1,saved.path("pendingActionsIgnored").asInt());
        assertEquals(2,calls.get());
    }
}
