package com.example.recommend.chat.config;

import java.io.*;
import java.net.*;
import java.net.http.*;
import java.nio.file.*;
import java.sql.*;
import java.time.*;
import java.util.*;
import javax.sql.DataSource;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class ExternalResearchUsageV9ReadAppTest {
    static Map<String,String> settings(){return Map.of("SPRING_DATASOURCE_URL","jdbc:mysql://localhost:3306/myproject","SPRING_DATASOURCE_USERNAME","synthetic","SPRING_DATASOURCE_PASSWORD","PRIVATE_CANARY_NEVER_PERSIST","APP_TMDB_READACCESSTOKEN","PRIVATE_CANARY_NEVER_PERSIST","JWT_SECRET","synthetic-bootstrap-jwt-secret-2026-only","INTEGRATION_V2_OWNER_EMAIL","read-owner@example.invalid","INTEGRATION_V2_OWNER_PASSWORD","synthetic-password","INTEGRATION_V2_OTHER_EMAIL","read-other@example.invalid","INTEGRATION_V2_OTHER_PASSWORD","synthetic-password");}
    static Map<String,Object> input()throws Exception{
        var root=Path.of("").toAbsolutePath().resolve("target/external-research-usage-v9-contract-offline/"+UUID.randomUUID().toString().replace("-",""));Files.createDirectories(root);
        Files.writeString(root.resolve("semantic-fixture.json"),"{\"syntheticOnly\":true,\"purpose\":\"V9_SEMANTIC_CONSUMPTION_ONLY\"}",StandardOpenOption.CREATE_NEW);
        return new HashMap<>(Map.of("scope",ExternalResearchUsageV9ReadApp.SCOPE,"owner","a".repeat(32),"claimSha256","b".repeat(64),"nonce","c".repeat(64),"syntheticOnly",true,
            "approvedAt",Instant.now().minusSeconds(1).toString(),"expiresAt",Instant.now().plusSeconds(1790).toString(),"root",root.toString(),"settings",settings()));
    }
    static ExternalResearchUsageV9ReadApp.Access access(Map<String,Object> value)throws Exception{return new ExternalResearchUsageV9ReadApp.Access(ExternalResearchUsageV9ReadApp.JSON.valueToTree(value),true);}
    @Test void defaultDoesNotReadInput()throws Exception{
        var in=System.in;var out=System.out;var bytes=new ByteArrayOutputStream();var old=System.getProperty(ExternalResearchUsageV9ReadApp.PROPERTY);
        try{System.clearProperty(ExternalResearchUsageV9ReadApp.PROPERTY);System.setIn(new InputStream(){public int read(){throw new AssertionError();}});System.setOut(new PrintStream(bytes));ExternalResearchUsageV9ReadApp.main(new String[0]);}
        finally{System.setIn(in);System.setOut(out);if(old!=null)System.setProperty(ExternalResearchUsageV9ReadApp.PROPERTY,old);}
        assertTrue(bytes.toString().contains("DISABLED"));
    }
    @Test void missingNullExtraModeAndFixedDatabaseRejected()throws Exception{
        var good=input();for(String key:good.keySet()){
            var missing=new HashMap<>(good);missing.remove(key);assertThrows(Exception.class,()->access(missing));
            var nil=new HashMap<>(good);nil.put(key,null);assertThrows(Exception.class,()->access(nil));
        }
        for(Object mode:List.of(false,1,"true")){var b=new HashMap<>(good);b.put("syntheticOnly",mode);assertThrows(Exception.class,()->access(b));}
        var b=new HashMap<>(good);b.put("CANARY","PRIVATE");assertThrows(Exception.class,()->access(b));
        var p=new HashMap<>(settings());p.put("SPRING_DATASOURCE_URL","jdbc:mysql://remote/myproject");var bad=new HashMap<>(good);bad.put("settings",p);assertThrows(Exception.class,()->access(bad));
    }
    @Test void duplicateKeysAndBoundedAscii()throws Exception{
        assertThrows(Exception.class,()->ExternalResearchUsageV9ReadApp.JSON.readTree("{\"x\":1,\"x\":2}"));
        assertEquals("{}",ExternalResearchUsageV9ReadApp.line(new StringReader("{}\n")));
        for(String v:List.of("{}","{}\r\n","한글\n","x".repeat(65536)+"\n"))assertThrows(Exception.class,()->ExternalResearchUsageV9ReadApp.line(new StringReader(v)));
    }
    @Test void sqlRejectsMutationEscapeAndMultipleStatements()throws Exception{
        assertDoesNotThrow(()->ExternalResearchUsageV9ReadApp.sql("select id from users where email=?"));
        for(String s:List.of("delete from users","select 1; delete from users","select * from users for update","select 1 into outfile 'x'","select sleep(1)","select /*x*/ 1","call x()"))assertThrows(SQLException.class,()->ExternalResearchUsageV9ReadApp.sql(s));
    }
    @Test void h2ActualProductAuthenticationReadOnlyAndRouteIsolation()throws Exception{
        var a=access(input());try(var app=ExternalResearchUsageV9ReadApp.start(a)){
            assertEquals("none",app.getEnvironment().getProperty("spring.jpa.hibernate.ddl-auto"));assertEquals("never",app.getEnvironment().getProperty("spring.sql.init.mode"));
            assertEquals("false",app.getEnvironment().getProperty("app.ai.enabled"));assertEquals("false",app.getEnvironment().getProperty("app.tmdb.enabled"));
            int port=app.getEnvironment().getRequiredProperty("local.server.port",Integer.class);
            var http=HttpClient.newBuilder().followRedirects(HttpClient.Redirect.NEVER).connectTimeout(Duration.ofSeconds(2)).build();
            var base="http://127.0.0.1:"+port;
            assertEquals(401,http.send(HttpRequest.newBuilder(URI.create(base+"/api/chat/rooms/0/messages")).GET().build(),HttpResponse.BodyHandlers.discarding()).statusCode());
            for(String prefix:List.of("OWNER","OTHER")){
                var body=Map.of("email",settings().get("INTEGRATION_V2_"+prefix+"_EMAIL"),"password",settings().get("INTEGRATION_V2_"+prefix+"_PASSWORD"));
                var response=http.send(HttpRequest.newBuilder(URI.create(base+"/login")).header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofString(ExternalResearchUsageV9ReadApp.JSON.writeValueAsString(body))).build(),HttpResponse.BodyHandlers.ofString());
                assertEquals(200,response.statusCode());var token=ExternalResearchUsageV9ReadApp.JSON.readTree(response.body()).path("token").asString();
                var claims=app.getBean(com.example.recommend.config.JwtUtil.class).validateAndGetClaims(token);assertEquals(prefix.equals("OWNER")?16L:17L,((Number)claims.get("uid")).longValue());
                assertEquals(404,http.send(HttpRequest.newBuilder(URI.create(base+"/api/chat/rooms/0/messages")).header("Authorization","Bearer "+token).GET().build(),HttpResponse.BodyHandlers.discarding()).statusCode());
            }
            for(String path:List.of("/users","/api/chat/rooms","/logout"))assertEquals(403,http.send(HttpRequest.newBuilder(URI.create(base+path)).POST(HttpRequest.BodyPublishers.noBody()).build(),HttpResponse.BodyHandlers.discarding()).statusCode());
            var ds=app.getBean(DataSource.class);try(var c=ds.getConnection();var s=c.createStatement();var rs=s.executeQuery("select count(*) from users")){
                assertTrue(rs.next());assertEquals(2,rs.getInt(1));assertThrows(SQLException.class,()->s.execute("delete from users"));
                assertThrows(SQLException.class,()->c.prepareStatement("insert into users(id) values(99)"));assertThrows(SQLException.class,()->c.setReadOnly(false));
                assertThrows(SQLException.class,()->c.unwrap(Connection.class));assertThrows(SQLException.class,()->c.getMetaData().getConnection().createStatement().execute("drop table users"));
                assertThrows(SQLException.class,()->rs.getStatement().getConnection().createStatement().execute("delete from users"));
            }
            assertEquals("V9_READ_APP_READY",a.ready(port).get("status"));assertFalse(a.ready(port).toString().contains("PRIVATE_CANARY"));
        }
    }
}
