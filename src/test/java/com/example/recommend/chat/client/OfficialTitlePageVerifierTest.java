package com.example.recommend.chat.client;

import com.example.recommend.chat.config.AiProperties;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static org.junit.jupiter.api.Assertions.*;

class OfficialTitlePageVerifierTest {
    HttpServer server;ExecutorService workers;OfficialTitlePageVerifier verifier;
    volatile String body="<html><title>\u200e확인 작품 - Apple&nbsp;TV</title></html>";volatile int status=200;volatile boolean slow;
    AtomicInteger calls=new AtomicInteger();AtomicReference<String> path=new AtomicReference<>();
    final WebSearchRequest.OttWork work=new WebSearchRequest.OttWork("확인 작품","MOVIE","2020-01-02");
    static final String BASE="https://tv.apple.com/kr/movie/example/umc.cmc.abc123";
    @BeforeEach void start()throws Exception{
        server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);workers=Executors.newCachedThreadPool();server.setExecutor(workers);
        server.createContext("/",e->{try{
            calls.incrementAndGet();path.set(e.getRequestURI().toString());assertNull(e.getRequestHeaders().getFirst("Authorization"));
            byte[] bytes=body.getBytes(StandardCharsets.UTF_8);e.getResponseHeaders().set("Content-Type","text/html; charset=utf-8");
            if(status==302)e.getResponseHeaders().set("Location","https://evil.example/private");
            e.sendResponseHeaders(status,bytes.length);if(slow)Thread.sleep(2500);e.getResponseBody().write(bytes);
        }catch(Exception ignored){}finally{e.close();}});server.start();
        verifier=new OfficialTitlePageVerifier("http://127.0.0.1:"+server.getAddress().getPort());
    }
    @AfterEach void stop(){server.stop(0);workers.shutdownNow();}
    Optional<KoreanOttSources.Candidate> verify(String url){
        return verifier.verify(new WebSearchEvidence.Citation(0,1,url,"확인 작품 - Apple TV"),work,Set.of("tv.apple.com"),new TurnBudget(new AiProperties()),Duration.ofSeconds(5));
    }
    @Test void verifiesBothTitlesAfterStrippingUnknownQueryAndCachesPublicIdentity(){
        assertEquals(BASE,verify(BASE+"?token=private-query").orElseThrow().url());
        assertEquals("/kr/movie/example/umc.cmc.abc123",path.get());assertEquals(1,calls.get());
        assertTrue(verify(BASE+"?other=another").isPresent());assertEquals(1,calls.get());
    }
    @Test void wrongTitleOrSequelCannotBePromotedFromAnUnknownQuery(){
        body="<title>확인 작품 2 - Apple TV</title>";assertTrue(verify(BASE+"?unknown=x").isEmpty());
        body="<title>다른 작품 - Apple TV</title>";assertTrue(verify(BASE+"?unknown=x").isEmpty());
    }
    @Test void redirectsAndMissingTitlesRemainUnverified(){
        status=302;assertTrue(verify(BASE+"?unknown=x").isEmpty());assertEquals(1,calls.get());
        status=200;body="<html>No title</html>";assertTrue(verify(BASE+"?unknown=x").isEmpty());
    }
    @Test void unsafeOriginalSourcesNeverOpenANetworkConnection(){
        for(String url:List.of("http://tv.apple.com/kr/movie/example/umc.cmc.abc123?x=a",BASE+"?next=https://evil.example",BASE+"?x=a&x=b",
                "https://user@tv.apple.com/kr/movie/example/umc.cmc.abc123?x=a","https://tv.apple.com/us/movie/example/umc.cmc.abc123?x=a"))
            assertTrue(verify(url).isEmpty(),url);
        assertEquals(0,calls.get());
    }
    @Test void slowBodyIsBoundedAndDoesNotConsumeCompletionReserve(){
        slow=true;long before=System.nanoTime();
        assertTrue(verify(BASE+"?unknown=x").isEmpty());assertTrue(System.nanoTime()-before<Duration.ofSeconds(3).toNanos());
    }
    @Test void oversizedTitlelessHeadIsRejectedWithoutReadingUnboundedBody(){
        body="x".repeat(140000);assertTrue(verify(BASE+"?unknown=x").isEmpty());
    }
    @Test void largePageCanStopAfterTheVerifiedHead(){
        body="<title>확인 작품 - Apple TV</title>"+"x".repeat(200000);assertTrue(verify(BASE+"?unknown=x").isPresent());
    }
}
