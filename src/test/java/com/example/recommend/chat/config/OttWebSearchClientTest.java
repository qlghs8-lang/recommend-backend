package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.service.ChatException;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.*;
import tools.jackson.databind.json.JsonMapper;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static org.junit.jupiter.api.Assertions.*;

class OttWebSearchClientTest {
    static final JsonMapper JSON=JsonMapper.builder().build();
    static final String URL="https://namu.wiki/w/example";
    HttpServer server;ExecutorService workers;AiProperties properties;OpenAiClient client;
    AtomicReference<String> request=new AtomicReference<>();AtomicInteger calls=new AtomicInteger();
    volatile String responseOverride;
    @BeforeEach void start()throws Exception {
        server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);workers=Executors.newCachedThreadPool();server.setExecutor(workers);
        server.createContext("/v1/responses",exchange->{try{
            calls.incrementAndGet();request.set(new String(exchange.getRequestBody().readAllBytes(),StandardCharsets.UTF_8));
            byte[] bytes=(responseOverride==null?envelope(URL):responseOverride).getBytes(StandardCharsets.UTF_8);exchange.getResponseHeaders().set("Content-Type","application/json");
            exchange.sendResponseHeaders(200,bytes.length);exchange.getResponseBody().write(bytes);
        }finally{exchange.close();}});server.start();
        properties=new AiProperties();properties.setEnabled(true);properties.setApiKey("synthetic-ott-test-key");properties.setModel("synthetic");
        properties.setWebSearchEnabled(true);properties.setWebSearchAllowedDomains(List.of("netflix.com","tv.apple.com","namu.wiki","kbs.co.kr"));
        client=new OpenAiClient(AiConfig.createSdk(properties,"http://127.0.0.1:"+server.getAddress().getPort()+"/v1"),properties);
    }
    @AfterEach void stop(){client.close();server.stop(0);workers.shutdownNow();}
    static String envelope(String url){
        return JSON.writeValueAsString(Map.of("id","resp_ott","object","response","created_at",1,"model","synthetic","status","completed",
                "output",List.of(Map.of("id","ws_ott","type","web_search_call","status","completed","action",Map.of("type","search","query","public","sources",List.of(Map.of("type","url","url",url)))),
                    Map.of("id","msg_ott","type","message","status","completed","role","assistant","content",List.of(Map.of("type","output_text","text","공개 자료","annotations",List.of(Map.of("type","url_citation","url",url,"title","확인 작품 - 나무위키","start_index",0,"end_index",2)))))),
                "usage",Map.of("input_tokens",10,"output_tokens",3,"total_tokens",13,"input_tokens_details",Map.of("cached_tokens",0),"output_tokens_details",Map.of("reasoning_tokens",0))));
    }
    WebSearchRequest target(){return new WebSearchRequest(WebSearchRequest.Purpose.OTT_KR,"공개 작품 자료",new WebSearchRequest.OttWork("확인 작품","MOVIE","2020-01-02"));}
    @Test void sdkClassifiesExternalOrdinalWithOnlyServerSlotCountsAndNoStructuredExternalId(){
        String output="{\"composition\":{\"requests\":[{\"route\":\"DETAIL\",\"media\":\"ANY\",\"title\":null,\"contentId\":null,\"releaseYear\":null,\"referenceTurn\":1,\"referencePosition\":1}],\"comparison\":false,\"splitAfter\":null},\"constraints\":[]}";
        responseOverride=JSON.writeValueAsString(Map.of("id","resp_external","object","response","created_at",1,"model","synthetic","status","completed","output",List.of(Map.of("id","msg_external","type","message","status","completed","role","assistant","content",List.of(Map.of("type","output_text","text",output,"annotations",List.of())))),"usage",Map.of("input_tokens",10,"output_tokens",3,"total_tokens",13)));
        var ref=new com.example.recommend.chat.domain.ExternalWorkReference(com.example.recommend.chat.tmdb.TmdbMetadata.Media.TV,777,"공개 외부",java.time.LocalDate.of(2020,1,1));
        var context=List.of(new AiMessage(AiMessage.Role.USER,"검색"),new AiMessage(AiMessage.Role.ASSISTANT,"외부 결과",List.of(),List.of(ref)),new AiMessage(AiMessage.Role.USER,"첫 번째 상세"));
        var result=client.classify(context,new TurnBudget(properties));assertEquals(1,result.requests().get(0).referencePosition());assertNull(result.requests().get(0).contentId());
        var wire=JSON.readTree(request.get());assertTrue(wire.path("instructions").asString().contains("positions=1..1 source=TMDB_EXTERNAL"));assertFalse(request.get().contains("tmdbId"));assertFalse(request.get().contains("777"));assertFalse(request.get().contains("공개 외부"));
    }
    @Test void sdkCarriesPublicWorkAndNarrowsDomainsIncludingExplicitNamuApproval(){
        var budget=new TurnBudget(properties);var result=client.searchWebEvidence(target(),budget,Duration.ofSeconds(5));
        assertEquals(13,budget.usage().totalTokens());assertEquals(WebSearchRequest.Purpose.OTT_KR,result.purpose());
        var wire=JSON.readTree(request.get());var input=JSON.readTree(wire.get("input").asString());
        assertEquals("확인 작품",input.get("work").get("title").asString());assertEquals("2020-01-02",input.get("work").get("releaseDate").asString());
        String domains=wire.get("tools").get(0).get("filters").get("allowed_domains").toString();
        assertTrue(domains.contains("namu.wiki"));assertTrue(domains.contains("netflix.com"));assertFalse(domains.contains("kbs.co.kr"));
        assertEquals(1,wire.get("max_tool_calls").asInt());assertFalse(wire.get("store").asBoolean());
        assertTrue(wire.get("instructions").asString().contains("community-edited secondary reference"));
        assertThrows(ChatException.class,()->client.searchWebEvidence(target(),budget,Duration.ofSeconds(5)));assertEquals(1,calls.get());
    }
    @Test void shortBudgetAndUnapprovedSourceSetNeverDispatch(){
        properties.setTimeoutSeconds(3);assertThrows(ChatException.class,()->client.searchWebEvidence(target(),new TurnBudget(properties),Duration.ofSeconds(5)));
        properties.setTimeoutSeconds(20);properties.setWebSearchAllowedDomains(List.of("kbs.co.kr"));
        assertThrows(ChatException.class,()->client.searchWebEvidence(target(),new TurnBudget(properties),Duration.ZERO));assertEquals(0,calls.get());
    }
    @Test void researchRequestCarriesOnlyPublicWorkStructuredSchemaAndPurposeSpecificDomains(){
        var research=new WebSearchRequest(WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR,"확정된 작품의 한국 보조자료 확인",target().work());
        var result=client.searchWebEvidence(research,new TurnBudget(properties),Duration.ofSeconds(5));assertEquals(WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR,result.purpose());
        var wire=JSON.readTree(request.get());var input=JSON.readTree(wire.path("input").asString());
        assertEquals(java.time.LocalDate.now(java.time.ZoneId.of("Asia/Seoul")).toString(),input.path("asOfDate").asString());
        String domains=wire.path("tools").get(0).path("filters").path("allowed_domains").toString();assertTrue(domains.contains("namu.wiki"));assertFalse(domains.contains("netflix.com"));
        assertTrue(wire.path("instructions").asString().contains("periodStart"));assertEquals(1,wire.path("max_tool_calls").asInt());assertFalse(wire.path("store").asBoolean());
    }
    @Test void classifierGainsNarrowDetailExceptionOnlyWhenApprovedWebModeIsEnabled(){
        assertThrows(ChatException.class,()->client.classify(List.of(new AiMessage(AiMessage.Role.USER,"ID 42 어디서 볼 수 있어?")),new TurnBudget(properties)));
        String prompt=JSON.readTree(request.get()).get("instructions").asString();
        assertTrue(prompt.contains("Enabled exception to live-data UNSUPPORTED"));
        assertFalse(prompt.contains("UNSUPPORTED: mutation/deletion, live news, current streaming availability"));
        properties.setWebSearchEnabled(false);
        assertThrows(ChatException.class,()->client.classify(List.of(new AiMessage(AiMessage.Role.USER,"ID 42 OTT")),new TurnBudget(properties)));
        prompt=JSON.readTree(request.get()).get("instructions").asString();
        assertTrue(prompt.contains("UNSUPPORTED: mutation/deletion, live news, current streaming availability"));
        assertFalse(prompt.contains("Enabled exception"));
    }
}
