package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import static org.junit.jupiter.api.Assertions.*;

/** Real SDK/application/loopback HTTP/JWT/H2, synthetic provider only; no service DB or paid entry. */
class ExternalResearchDiagnosticV4Test {
    @Test void normalElevenTurnsKeepLimitsStorageAndOwnership() throws Exception { run(false); }
    @Test void a3WebFailureRetainsReservationAndStopsBeforeLaterTurns() throws Exception { run(true); }

    @Test void readOnlyAccountHelperUsesFiveHttpRequestsWithoutChatWrites()throws Exception{
        Path root=Path.of("").toAbsolutePath();Path out=root.resolve("target/external-research-diagnostic-v4-account-offline/"+UUID.randomUUID());
        Files.createDirectories(out);var env=new org.springframework.web.context.support.StandardServletEnvironment();
        env.getPropertySources().remove("systemEnvironment");env.getPropertySources().remove("systemProperties");
        var values=new LinkedHashMap<String,Object>();
        values.put("spring.datasource.url","jdbc:h2:mem:auth_"+UUID.randomUUID()+";DB_CLOSE_DELAY=0");values.put("spring.datasource.username","sa");values.put("spring.datasource.password","");values.put("spring.datasource.driver-class-name","org.h2.Driver");values.put("spring.jpa.database-platform","org.hibernate.dialect.H2Dialect");
        values.put("spring.jpa.hibernate.ddl-auto","create-drop");values.put("spring.jpa.show-sql","false");values.put("logging.level.root","OFF");values.put("spring.main.banner-mode","off");values.put("server.port","0");values.put("server.address","127.0.0.1");
        values.put("JWT_SECRET","synthetic-activation-auth-only-key-2026");values.put("app.ai.enabled","false");values.put("app.tmdb.enabled","false");values.put("app.phone.store","memory");values.put("app.upload-dir",out.resolve("uploads").toString());values.put("spring.security.user.password","synthetic-unused-password");
        env.getPropertySources().addFirst(new org.springframework.core.env.MapPropertySource("syntheticAuth",values));
        try(var app=new org.springframework.boot.builder.SpringApplicationBuilder(com.example.recommend.RecommendApplication.class).environment(env).run()){
            var users=app.getBean(com.example.recommend.repository.UserRepository.class);var encoder=app.getBean(org.springframework.security.crypto.password.PasswordEncoder.class);
            for(String email:List.of("activation-owner@example.invalid","activation-other@example.invalid"))users.saveAndFlush(com.example.recommend.domain.User.builder().email(email).nickname(email.split("@")[0]).password(encoder.encode(OttDetailAcceptanceTest.PASSWORD)).onboardingDone(true).build());
            var settings=Map.of("INTEGRATION_V2_OWNER_EMAIL","activation-owner@example.invalid","INTEGRATION_V2_OTHER_EMAIL","activation-other@example.invalid","INTEGRATION_V2_OWNER_PASSWORD",OttDetailAcceptanceTest.PASSWORD,"INTEGRATION_V2_OTHER_PASSWORD",OttDetailAcceptanceTest.PASSWORD);
            var report=ExternalResearchDiagnosticV4Check.inspectAccounts(app,out,List.of(1L,2L),settings::get);
            assertEquals(5,report.get("httpRequests"));assertEquals(true,report.get("jwtSignatureVerified"));
            var jdbc=app.getBean(org.springframework.jdbc.core.JdbcTemplate.class);
            assertEquals(0,jdbc.queryForObject("select count(*) from chat_rooms",Integer.class));assertEquals(0,jdbc.queryForObject("select count(*) from chat_messages",Integer.class));
            try(var files=Files.list(out)){assertEquals(5,files.filter(p->p.getFileName().toString().startsWith("account-attempt-")).count());}
            Files.writeString(out.resolve("account-offline-report.json"),ExternalResearchDiagnosticV4Check.JSON.writeValueAsString(report),StandardOpenOption.CREATE_NEW);
        }
    }

    private void run(boolean failWeb) throws Exception {
        Path root=Path.of("").toAbsolutePath();
        Path canonical=ExternalResearchDiagnosticV4Check.CANONICAL;
        Path oldPaid=canonical.resolve("target/external-integration-authorized-v1");
        Path stoppedPaid=canonical.resolve("target/external-research-recheck-v3-approved-v1");
        var oldBefore=ExternalIntegrationV2DriverTest.hashes(oldPaid);
        var stoppedBefore=ExternalIntegrationV2DriverTest.hashes(stoppedPaid);
        Path out=root.resolve("target/external-research-diagnostic-v4-offline-v1/"+UUID.randomUUID().toString().replace("-",""));
        Files.createDirectories(out);
        var args=new ArrayList<>(List.of("python","-B",root.resolve("scripts/external_research_diagnostic_v4.py").toString(),"--offline-bridge",out.toString()));
        if(failWeb)args.add("--synthetic-a3-web-failure");
        var builder=new ProcessBuilder(args).directory(root.toFile()).redirectError(ProcessBuilder.Redirect.DISCARD);
        for(String name:List.of("OPENAI_API_KEY","APP_TMDB_READACCESSTOKEN","JWT_SECRET","JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","_JAVA_OPTIONS"))builder.environment().remove(name);
        builder.environment().keySet().removeIf(name->name.startsWith("INTEGRATION_V2_"));
        var child=builder.start();
        try{
            String line;var reader=Executors.newSingleThreadExecutor();
            var stream=new BufferedReader(new InputStreamReader(child.getInputStream(),StandardCharsets.UTF_8));
            try{line=reader.submit(stream::readLine).get(20,TimeUnit.SECONDS);}finally{reader.shutdownNow();}
            assertNotNull(line,"Offline bridge must start");
            var hello=ExternalResearchDiagnosticV4Check.JSON.readTree(line);
            var binding=ExternalResearchDiagnosticV4Check.JSON.readTree(Files.readString(out.resolve("offline-binding.json")));
            assertEquals("EXTERNAL_RESEARCH_DIAGNOSTIC_V4",binding.path("scope").asString());
            assertFalse(binding.path("paidExecutionApproved").asBoolean());assertFalse(binding.path("liveReady").asBoolean());
            var bridge=new ExternalResearchDiagnosticV4Check.Bridge(hello.path("uri").asString(),hello.path("credential").asString(),true);
            if(failWeb)assertThrows(Throwable.class,()->ExternalResearchDiagnosticV4Check.run(bridge,out));
            else ExternalResearchDiagnosticV4Check.run(bridge,out);
            var storage=ExternalResearchDiagnosticV4Check.JSON.readTree(Files.readString(out.resolve("java-observed-storage.json")));
            assertTrue(storage.path("syntheticOnly").asBoolean());assertEquals(4,storage.path("roomsCreated").asInt());
            if(failWeb){
                assertTrue(Set.of(2,4).contains(storage.path("messagesByRoom").path("A").asInt()));
                for(String room:List.of("B","C","D"))assertEquals(0,storage.path("messagesByRoom").path(room).asInt());
            }else assertEquals(22,storage.path("messageCount").asInt());
            var rows=new ArrayList<tools.jackson.databind.JsonNode>();
            String journal=Files.readString(out.resolve("journal.jsonl"),StandardCharsets.UTF_8);
            for(String row:journal.split("\\R"))rows.add(ExternalResearchDiagnosticV4Check.JSON.readTree(row));
            assertFalse(journal.contains("private synthetic exception canary"));
            assertEquals(failWeb?3:16,rows.stream().filter(v->v.path("stage").asString().equals("DISPATCHED")).count());
            assertEquals(failWeb?2:16,rows.stream().filter(v->v.path("stage").asString().equals("RECEIVED")).count());
            assertEquals(failWeb?1:11,rows.stream().filter(v->v.path("stage").asString().equals("TURN_FINISHED")).count());
            assertEquals(failWeb?"0.27":"1.37",rows.get(rows.size()-1).path("reservedUsd").asString());
            var diagnostics=rows.stream().filter(v->v.path("stage").asString().equals("SAFE_TRANSPORT_DIAGNOSTIC")).toList();
            assertEquals(failWeb?3:16,diagnostics.size());
            if(failWeb){
                var diagnostic=diagnostics.get(2);int index=rows.indexOf(diagnostic);
                assertEquals("A3",diagnostic.path("scenario").asString());
                assertEquals("TIMEOUT",diagnostic.path("error").asString());
                assertEquals("BODY",diagnostic.path("phase").asString());assertEquals(200,diagnostic.path("httpStatus").asInt());
                assertEquals("DISPATCHED",rows.get(index-1).path("stage").asString());
                assertEquals("REMOTE_OUTCOME_UNKNOWN",rows.get(index+1).path("stage").asString());
                assertEquals(index+2,rows.size());assertTrue(Files.exists(out.resolve("A1-saved.json")));
                for(String id:List.of("A3","A4","A2","A5","B1","B3","B2","B4","C1","D1"))assertFalse(Files.exists(out.resolve(id+"-saved.json")));
                assertFalse(Files.exists(out.resolve("java-complete.json")));
            }else{
                for(var diagnostic:diagnostics){assertEquals("NONE",diagnostic.path("error").asString());assertEquals("RETURNED",diagnostic.path("outcome").asString());assertEquals(200,diagnostic.path("httpStatus").asInt());}
                assertTrue(Files.exists(out.resolve("java-complete.json")));
                assertEquals(0,rows.stream().filter(v->v.path("stage").asString().equals("REMOTE_OUTCOME_UNKNOWN")).count());
            }
        }finally{
            child.destroy();if(!child.waitFor(5,TimeUnit.SECONDS))child.destroyForcibly();
            assertEquals(oldBefore,ExternalIntegrationV2DriverTest.hashes(oldPaid));
            assertEquals(stoppedBefore,ExternalIntegrationV2DriverTest.hashes(stoppedPaid));
        }
    }
}
