package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import static org.junit.jupiter.api.Assertions.*;

/** V3 product/SDK/HTTP/JWT/H2 with synthetic-only trusted-slot Session; no service DB or live entry. */
class ExternalResearchActivationTest {
    @Test void positionOneCompletesReorderedTurnsWithOwnerIsolation() throws Exception { run(false,1); }
    @Test void syntheticA3MismatchRecordsKnownUsageThenDiagnosticAndStops() throws Exception { run(true,1); }

    @Test void readOnlyAccountHelperUsesFiveHttpRequestsWithoutChatWrites()throws Exception{
        Path root=Path.of("").toAbsolutePath();Path out=root.resolve("target/external-research-activation-account-offline/"+UUID.randomUUID());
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
            var report=ExternalResearchActivationCheck.inspectAccounts(app,out,List.of(1L,2L),settings::get);
            assertEquals(5,report.get("httpRequests"));assertEquals(true,report.get("jwtSignatureVerified"));
            var jdbc=app.getBean(org.springframework.jdbc.core.JdbcTemplate.class);
            assertEquals(0,jdbc.queryForObject("select count(*) from chat_rooms",Integer.class));assertEquals(0,jdbc.queryForObject("select count(*) from chat_messages",Integer.class));
            try(var files=Files.list(out)){assertEquals(5,files.filter(p->p.getFileName().toString().startsWith("account-attempt-")).count());}
            Files.writeString(out.resolve("account-offline-report.json"),ExternalResearchActivationCheck.JSON.writeValueAsString(report),StandardOpenOption.CREATE_NEW);
        }
    }

    private void run(boolean reject,int position) throws Exception {
        Path root = Path.of("").toAbsolutePath();
        Path paid = ExternalResearchActivationCheck.CANONICAL.resolve("target/external-integration-authorized-v1");
        var paidBefore = ExternalIntegrationV2DriverTest.hashes(paid);
        Path out = root.resolve("target/external-research-activation-offline-v1/" + UUID.randomUUID().toString().replace("-", ""));
        Files.createDirectories(out);
        var args = new ArrayList<>(List.of("python", "-B", root.resolve("scripts/external_research_activation.py").toString(), "--offline-bridge", out.toString()));
        if (reject) args.add("--synthetic-a3-rejection");
        var builder = new ProcessBuilder(args).directory(root.toFile()).redirectError(ProcessBuilder.Redirect.DISCARD);
        for (String name : List.of("OPENAI_API_KEY", "APP_TMDB_READACCESSTOKEN", "JWT_SECRET", "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS")) builder.environment().remove(name);
        builder.environment().keySet().removeIf(name -> name.startsWith("INTEGRATION_V2_"));
        var child = builder.start();
        try {
            String line; var reader = Executors.newSingleThreadExecutor();
            var stream = new BufferedReader(new InputStreamReader(child.getInputStream(), StandardCharsets.UTF_8));
            try { line = reader.submit(stream::readLine).get(20, TimeUnit.SECONDS); }
            finally { reader.shutdownNow(); }
            assertNotNull(line, "Offline bridge must start");
            var hello = ExternalResearchActivationCheck.JSON.readTree(line);
            var binding = ExternalResearchActivationCheck.JSON.readTree(Files.readString(out.resolve("offline-binding.json")));
            assertEquals("EXTERNAL_RESEARCH_RECHECK_V3", binding.path("scope").asString());
            assertTrue(binding.path("paidExecutionImplemented").asBoolean());
            assertFalse(binding.path("paidExecutionApproved").asBoolean());
            var bridge = new ExternalResearchActivationCheck.Bridge(hello.path("uri").asString(), hello.path("credential").asString(), true);
            if (reject) assertThrows(Throwable.class, () -> ExternalResearchActivationCheck.run(bridge, out));
            else ExternalResearchActivationCheck.run(bridge, out);
            var rows = new ArrayList<tools.jackson.databind.JsonNode>();
            for (String row : Files.readAllLines(out.resolve("journal.jsonl"), StandardCharsets.UTF_8)) rows.add(ExternalResearchActivationCheck.JSON.readTree(row));
            assertEquals(reject ? 2 : 16, rows.stream().filter(v -> v.path("stage").asString().equals("DISPATCHED")).count());
            assertEquals(reject ? 2 : 16, rows.stream().filter(v -> v.path("stage").asString().equals("RECEIVED")).count());
            assertEquals(reject ? 1 : 11, rows.stream().filter(v -> v.path("stage").asString().equals("TURN_FINISHED")).count());
            assertEquals(reject ? "0.04" : "1.37", rows.get(rows.size() - 1).path("reservedUsd").asString());
            var diagnostics = rows.stream().filter(v -> v.path("stage").asString().equals("CLASSIFIER_CONTRACT_DIAGNOSTIC")).toList();
            if (reject) {
                assertEquals(1, diagnostics.size()); var diagnostic = diagnostics.get(0);
                assertEquals("A3", diagnostic.path("scenario").asString());
                assertEquals("REFERENCE_TURN", diagnostic.path("reason").asString());
                int index = rows.indexOf(diagnostic);
                assertEquals("RECEIVED", rows.get(index - 1).path("stage").asString());
                assertEquals("STOPPED_REVIEW_REQUIRED", rows.get(index + 1).path("stage").asString());
                assertTrue(Files.exists(out.resolve("A1-saved.json"))); assertFalse(Files.exists(out.resolve("A2-saved.json")));
                assertFalse(Files.exists(out.resolve("A3-saved.json"))); assertFalse(Files.exists(out.resolve("java-complete.json")));
            } else {
                assertTrue(diagnostics.isEmpty());
                assertEquals(List.of("A1","A3","A4","A2","A5","B1","B3","B2","B4","C1","D1"),rows.stream().filter(v->v.path("stage").asString().equals("TURN_FINISHED")).map(v->v.path("scenario").asString()).toList());
                assertEquals(22, ExternalResearchActivationCheck.JSON.readTree(Files.readString(out.resolve("java-complete.json"))).path("messages").asInt());
            }
            var summary = Map.of("status", "PASS_SYNTHETIC_ONLY", "syntheticA3Rejection", reject,
                    "completedTurns", reject ? 1 : 11, "syntheticSdkRequests", reject ? 2 : 16,
                    "syntheticReservationUsd", reject ? "0.04" : "1.37", "actualProviderCalls", 0, "serviceDatabaseCalls", 0);
            Files.writeString(out.resolve("offline-summary.json"), ExternalResearchActivationCheck.JSON.writeValueAsString(summary), StandardOpenOption.CREATE_NEW);
        } finally {
            child.destroy(); if (!child.waitFor(5, TimeUnit.SECONDS)) child.destroyForcibly();
            assertEquals(paidBefore, ExternalIntegrationV2DriverTest.hashes(paid));
        }
    }
}
