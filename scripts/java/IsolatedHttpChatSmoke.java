import com.example.recommend.chat.controller.*;
import com.example.recommend.chat.client.AiClient;
import com.example.recommend.config.*;
import com.example.recommend.domain.*;
import com.example.recommend.repository.*;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.SignatureAlgorithm;
import io.jsonwebtoken.security.Keys;
import java.io.*;
import java.net.*;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.SecureRandom;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import org.springframework.boot.tomcat.servlet.TomcatServletWebServerFactory;
import org.springframework.boot.web.server.servlet.context.AnnotationConfigServletWebServerApplicationContext;
import org.springframework.boot.web.servlet.*;
import org.springframework.boot.webmvc.autoconfigure.DispatcherServletRegistrationBean;
import org.springframework.context.annotation.*;
import org.springframework.web.context.*;
import org.springframework.web.context.support.StandardServletEnvironment;
import org.springframework.web.servlet.DispatcherServlet;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/** Loopback HTTP only; reuses the previous explicit H2/fake-AI configuration. */
public final class IsolatedHttpChatSmoke {
    private static final JsonMapper JSON=JsonMapper.builder().build();
    private static final String SECRET=secret();
    private static String stage="CONTEXT",base;
    private static int requests;
    private static HttpClient http;
    private static final ExecutorService EXECUTOR=Executors.newFixedThreadPool(2,r->{
        var thread=new Thread(r,"isolated-http-client");thread.setDaemon(true);return thread;
    });
    private static String secret() {
        var raw=new byte[32];new SecureRandom().nextBytes(raw);return Base64.getEncoder().encodeToString(raw);
    }

    @Configuration(proxyBeanMethods=false) @EnableWebMvc
    @Import({IsolatedChatSmoke.Config.class,SecurityConfig.class,JwtFilter.class,
             ConversationController.class,ChatExceptionHandler.class})
    static class Config {
        @Bean JwtUtil jwtUtil() { return new JwtUtil(SECRET); }
        @Bean TomcatServletWebServerFactory webServerFactory() throws Exception {
            var f=new TomcatServletWebServerFactory(0);f.setAddress(InetAddress.getByName("127.0.0.1"));
            f.setBaseDirectory(Path.of("tomcat").toAbsolutePath().toFile());return f;
        }
        @Bean DispatcherServlet dispatcherServlet(WebApplicationContext context) { return new DispatcherServlet(context); }
        @Bean DispatcherServletRegistrationBean dispatcherRegistration(DispatcherServlet servlet) {
            var r=new DispatcherServletRegistrationBean(servlet,"/");r.setLoadOnStartup(1);return r;
        }
        @Bean DelegatingFilterProxyRegistrationBean securityRegistration() {
            var r=new DelegatingFilterProxyRegistrationBean("springSecurityFilterChain");r.setOrder(-100);return r;
        }
        @Bean FilterRegistrationBean<JwtFilter> disableDuplicateJwt(JwtFilter filter) {
            var r=new FilterRegistrationBean<>(filter);r.setEnabled(false);return r;
        }
    }

    static final class DirectProxy extends ProxySelector {
        public List<Proxy> select(URI uri) {
            check(uri.getScheme().equals("http") && uri.getHost().equals("127.0.0.1"));return List.of(Proxy.NO_PROXY);
        }
        public void connectFailed(URI uri,SocketAddress address,IOException error) { throw new IllegalStateException(); }
    }
    private static void check(boolean value) { if(!value)throw new AssertionError(); }
    private static JsonNode send(String method,String path,String token,String body,int status) throws Exception {
        check(path.startsWith("/api/chat/rooms") && !path.contains("..") && ++requests<=32);
        var b=HttpRequest.newBuilder(URI.create(base+path)).timeout(Duration.ofSeconds(5));
        if(token!=null)b.header("Authorization","Bearer "+token);
        if(body!=null)b.header("Content-Type","application/json");
        b.method(method,body==null?HttpRequest.BodyPublishers.noBody():HttpRequest.BodyPublishers.ofString(body,StandardCharsets.UTF_8));
        var response=http.send(b.build(),HttpResponse.BodyHandlers.ofInputStream());
        try(var stream=response.body()) {
            byte[] bytes=stream.readNBytes(65537);check(bytes.length<=65536 && response.statusCode()==status);
            return bytes.length==0?null:status>=400?null:JSON.readTree(new String(bytes,StandardCharsets.UTF_8));
        }
    }
    private static void exercise(Path output) throws Exception {
        try(var context=new AnnotationConfigServletWebServerApplicationContext()) {
            var env=new StandardServletEnvironment();env.getPropertySources().remove("systemEnvironment");env.getPropertySources().remove("systemProperties");
            context.setEnvironment(env);context.register(Config.class);context.refresh();
            int port=context.getWebServer().getPort();check(port>0);base="http://127.0.0.1:"+port;
            http=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).followRedirects(HttpClient.Redirect.NEVER)
                .proxy(new DirectProxy()).executor(EXECUTOR).build();
            check(context.getBeansOfType(AiClient.class).size()==1);
            var users=context.getBean(UserRepository.class);var contents=context.getBean(ContentRepository.class);
            var fake=context.getBean(IsolatedChatSmoke.ScriptedAi.class);var jwt=context.getBean(JwtUtil.class);
            stage="SEED";
            var owner=users.saveAndFlush(User.builder().email("owner@example.invalid").nickname("owner").password("fixture-only").build());
            var other=users.saveAndFlush(User.builder().email("other@example.invalid").nickname("other").password("fixture-only").build());
            fake.content=contents.saveAndFlush(Content.builder().title("우주 탐험").type("MOVIE").genres("Science Fiction")
                .overview("우주를 탐험하는 공개 합성 이야기").build()).getId();
            String ownerToken=jwt.generateToken(owner.getEmail(),owner.getId(),owner.getTokenVersion());
            String otherToken=jwt.generateToken(other.getEmail(),other.getId(),other.getTokenVersion());
            String expired=Jwts.builder().claim("uid",owner.getId()).claim("ver",owner.getTokenVersion()).setSubject(owner.getEmail())
                .setExpiration(new Date(System.currentTimeMillis()-60000)).signWith(Keys.hmacShaKeyFor(SECRET.getBytes(StandardCharsets.UTF_8)),SignatureAlgorithm.HS256).compact();
            stage="AUTH";
            send("GET","/api/chat/rooms",null,null,401);
            send("GET","/api/chat/rooms","malformed-fixture",null,401);
            send("GET","/api/chat/rooms",expired,null,401);
            send("GET","/api/chat/rooms",jwt.generateToken(owner.getEmail(),other.getId(),owner.getTokenVersion()),null,401);
            send("GET","/api/chat/rooms",jwt.generateToken(owner.getEmail(),owner.getId(),owner.getTokenVersion()+1),null,401);
            send("GET","/api/chat/rooms",new JwtUtil(secret()).generateToken(owner.getEmail(),owner.getId(),owner.getTokenVersion()),null,401);
            stage="CREATE";
            long room=send("POST","/api/chat/rooms",ownerToken,null,201).get("id").asLong();check(room>0);
            check(send("GET","/api/chat/rooms",ownerToken,null,200).get("rooms").size()==1);
            check(send("GET","/api/chat/rooms",otherToken,null,200).get("rooms").size()==0);
            String messages="/api/chat/rooms/"+room+"/messages",roomPath="/api/chat/rooms/"+room;
            stage="OWNERSHIP";
            send("GET",messages,otherToken,null,404);send("POST",messages,otherToken,"{\"message\":\"SF 영화 추천해줘\"}",404);
            send("DELETE",roomPath,otherToken,null,404);check(fake.classifications==0);
            stage="INPUT";
            send("POST",messages,ownerToken,"{\"message\":\"SF 영화 추천해줘\",\"userId\":"+other.getId()+"}",400);
            check(fake.classifications==0);
            stage="TURN";
            var turn=send("POST",messages,ownerToken,"{\"message\":\"SF 영화 추천해줘\"}",200);
            check(turn.get("catalogGrounded").asBoolean());check(turn.get("messages").size()==2);
            check(turn.get("messages").get(1).get("contents").get(0).get("id").asLong()==fake.content);
            check(send("GET",messages,ownerToken,null,200).get("messages").size()==2);
            send("POST",messages,ownerToken,"{\"message\":\"다른 SF 영화 추천해줘\"}",200);check(fake.lastContext==3);
            check(send("GET",messages,ownerToken,null,200).get("messages").size()==4);
            stage="FAILURE_ATOMIC";
            send("POST",messages,ownerToken,"{\"message\":\" \"}",400);
            send("POST",messages,ownerToken,"{broken",400);
            fake.mode="ERROR";send("POST",messages,ownerToken,"{\"message\":\"SF 영화 추천해줘\"}",503);
            check(send("GET",messages,ownerToken,null,200).get("messages").size()==4);
            fake.mode="FABRICATE";send("POST",messages,ownerToken,"{\"message\":\"SF 영화 추천해줘\"}",502);
            check(send("GET",messages,ownerToken,null,200).get("messages").size()==4);
            stage="DELETE";
            send("DELETE",roomPath,ownerToken,null,204);send("GET",messages,ownerToken,null,404);
            check(send("GET","/api/chat/rooms",ownerToken,null,200).get("rooms").size()==0);
            check(users.count()==2 && contents.count()==1);check(requests==26);
        }
        stage="RESULT";
        Files.writeString(output,"{\"schemaVersion\":1,\"status\":\"ISOLATED_HTTP_JWT_H2_FAKE_ONLY\",\"httpRequests\":26,"
            +"\"authenticationCases\":6,\"ownership\":true,\"identityOverrideRejected\":true,\"grounding\":true,"
            +"\"history\":true,\"followup\":true,\"failureAtomic\":true,\"delete\":true,\"loopbackOnly\":true,"
            +"\"serverClosed\":true,\"credentialsPersisted\":false,\"externalCalls\":0}",StandardCharsets.UTF_8,StandardOpenOption.CREATE_NEW);
    }
    public static void main(String[] args) throws Exception {
        if(args.length!=1)throw new IllegalArgumentException();
        try { exercise(Path.of(args[0])); }
        catch(Throwable error) {
            var types=new ArrayList<String>();Throwable current=error;
            while(current!=null && types.size()<8) {types.add(current.getClass().getSimpleName());current=current.getCause();}
            Files.writeString(Path.of("failure.txt"),stage+"\n"+String.join("\n",types),StandardCharsets.UTF_8,StandardOpenOption.CREATE_NEW);
            System.exit(2);
        } finally { EXECUTOR.shutdownNow(); }
    }
}
