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
class ExternalResearchRecheckV3Test {
    @Test void positionOneCompletesReorderedTurnsWithOwnerIsolation() throws Exception { run(false,1); }
    @Test void positionZeroCompletesReorderedTurnsWithOwnerIsolation() throws Exception { run(false,0); }
    @Test void syntheticA3MismatchRecordsKnownUsageThenDiagnosticAndStops() throws Exception { run(true,1); }

    private void run(boolean reject,int position) throws Exception {
        Path root = Path.of("").toAbsolutePath();
        Path paid = ExternalResearchRecheckV3Check.CANONICAL.resolve("target/external-integration-authorized-v1");
        var paidBefore = ExternalIntegrationV2DriverTest.hashes(paid);
        Path out = root.resolve("target/external-research-recheck-v3-offline-v1/" + UUID.randomUUID().toString().replace("-", ""));
        Files.createDirectories(out);
        var args = new ArrayList<>(List.of("python", "-B", root.resolve("scripts/external_research_recheck_v3.py").toString(), "--offline-bridge", out.toString()));
        args.addAll(List.of("--synthetic-position",String.valueOf(position)));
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
            var hello = ExternalResearchRecheckV3Check.JSON.readTree(line);
            var binding = ExternalResearchRecheckV3Check.JSON.readTree(Files.readString(out.resolve("offline-binding.json")));
            assertEquals("EXTERNAL_RESEARCH_RECHECK_V3", binding.path("scope").asString());
            assertFalse(binding.path("paidExecutionImplemented").asBoolean());
            var bridge = new ExternalResearchRecheckV3Check.Bridge(hello.path("uri").asString(), hello.path("credential").asString(), true);
            if (reject) assertThrows(Throwable.class, () -> ExternalResearchRecheckV3Check.run(bridge, out));
            else ExternalResearchRecheckV3Check.run(bridge, out);
            var rows = new ArrayList<tools.jackson.databind.JsonNode>();
            for (String row : Files.readAllLines(out.resolve("journal.jsonl"), StandardCharsets.UTF_8)) rows.add(ExternalResearchRecheckV3Check.JSON.readTree(row));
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
                assertEquals(22, ExternalResearchRecheckV3Check.JSON.readTree(Files.readString(out.resolve("java-complete.json"))).path("messages").asInt());
            }
            var summary = Map.of("status", "PASS_SYNTHETIC_ONLY", "syntheticA3Rejection", reject,
                    "completedTurns", reject ? 1 : 11, "syntheticSdkRequests", reject ? 2 : 16,
                    "syntheticReservationUsd", reject ? "0.04" : "1.37", "actualProviderCalls", 0, "serviceDatabaseCalls", 0);
            Files.writeString(out.resolve("offline-summary.json"), ExternalResearchRecheckV3Check.JSON.writeValueAsString(summary), StandardOpenOption.CREATE_NEW);
        } finally {
            child.destroy(); if (!child.waitFor(5, TimeUnit.SECONDS)) child.destroyForcibly();
            assertEquals(paidBefore, ExternalIntegrationV2DriverTest.hashes(paid));
        }
    }
}
