package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import static org.junit.jupiter.api.Assertions.*;

/** Actual application/SDK/JWT/HTTP/H2 with the closed synthetic broker, no service DB or provider. */
class FollowupClassifierSessionTest {
    static final String SCOPE = "FOLLOWUP_CLASSIFIER_SESSION_OFFLINE_V1";
    static final String BASE = "target/followup-classifier-session-offline-v1";

    @Test void normalElevenTurnsKeepStorageOwnershipAndUnchangedSdkCounts() throws Exception { run(false); }
    @Test void a4ClassifierRejectionRecordsObjectRouteOnceThenStops() throws Exception { run(true); }

    private void run(boolean reject) throws Exception {
        Path root = Path.of("").toAbsolutePath();
        Path canonical = ExternalResearchDiagnosticV4Check.CANONICAL;
        var oldPaid = canonical.resolve("target/external-research-diagnostic-v4-approved-v1");
        var registry = canonical.resolve("target/external-integration-paid-registry-v2");
        var oldBefore = ExternalIntegrationV2DriverTest.hashes(oldPaid);
        var registryBefore = ExternalIntegrationV2DriverTest.hashes(registry);
        Path out = root.resolve(BASE + "/" + UUID.randomUUID().toString().replace("-", ""));
        assertFalse(Files.exists(out));
        var builder = new ProcessBuilder("python", "-B", root.resolve("scripts/followup_classifier_session.py").toString(),
                "--offline-bridge", out.toString(), "--synthetic-fault", reject ? "A4_UNSUPPORTED" : "NONE")
                .directory(root.toFile()).redirectError(ProcessBuilder.Redirect.DISCARD);
        for (String key : List.of("OPENAI_API_KEY", "APP_TMDB_READACCESSTOKEN", "JWT_SECRET", "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS")) builder.environment().remove(key);
        builder.environment().keySet().removeIf(key -> key.startsWith("INTEGRATION_V2_"));
        var child = builder.start();
        try {
            String line; var reader = Executors.newSingleThreadExecutor();
            var stream = new BufferedReader(new InputStreamReader(child.getInputStream(), StandardCharsets.UTF_8));
            try { line = reader.submit(stream::readLine).get(20, TimeUnit.SECONDS); }
            finally { reader.shutdownNow(); }
            assertNotNull(line, "Synthetic broker must start");
            var hello = ExternalResearchDiagnosticV4Check.JSON.readTree(line);
            var binding = ExternalResearchDiagnosticV4Check.JSON.readTree(Files.readString(out.resolve("offline-binding.json")));
            assertEquals(SCOPE, binding.path("scope").asString());
            assertEquals("EXTERNAL_RESEARCH_DIAGNOSTIC_V4", binding.path("wireProtocol").asString());
            assertEquals("OFFLINE", binding.path("mode").asString()); assertTrue(binding.path("syntheticOnly").asBoolean());
            assertFalse(binding.path("paidExecutionApproved").asBoolean()); assertFalse(binding.path("liveReady").asBoolean());
            var bridge = new ExternalResearchDiagnosticV4Check.Bridge(hello.path("uri").asString(), hello.path("credential").asString(), true);
            if (reject) assertThrows(Throwable.class, () -> ExternalResearchDiagnosticV4Check.run(bridge, out));
            else ExternalResearchDiagnosticV4Check.run(bridge, out);

            var json = ExternalResearchDiagnosticV4Check.JSON;
            var storage = json.readTree(Files.readString(out.resolve("java-observed-storage.json")));
            assertTrue(storage.path("syntheticOnly").asBoolean()); assertEquals(4, storage.path("roomsCreated").asInt());
            assertEquals(reject ? 4 : 22, storage.path("messageCount").asInt());
            assertEquals(reject ? 4 : 10, storage.at("/messagesByRoom/A").asInt());
            assertEquals(reject ? 0 : 8, storage.at("/messagesByRoom/B").asInt());
            assertEquals(reject ? 0 : 2, storage.at("/messagesByRoom/C").asInt());
            assertEquals(reject ? 0 : 2, storage.at("/messagesByRoom/D").asInt());
            var rows = new ArrayList<tools.jackson.databind.JsonNode>();
            String journal = Files.readString(out.resolve("journal.jsonl"));
            for (String row : journal.split("\\R")) rows.add(json.readTree(row));
            for (var row : rows) { assertEquals(SCOPE, row.path("protocolScope").asString()); assertTrue(row.path("syntheticOnly").asBoolean()); }
            assertEquals(reject ? 4 : 16, rows.stream().filter(r -> r.path("stage").asString().equals("DISPATCHED")).count());
            assertEquals(reject ? 4 : 16, rows.stream().filter(r -> r.path("stage").asString().equals("RECEIVED")).count());
            assertEquals(reject ? 2 : 11, rows.stream().filter(r -> r.path("stage").asString().equals("TURN_FINISHED")).count());
            assertEquals(reject ? "0.29" : "1.37", rows.get(rows.size() - 1).path("reservedUsd").asString());
            var diagnostics = rows.stream().filter(r -> r.path("stage").asString().equals("FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2")).toList();
            assertEquals(reject ? 1 : 0, diagnostics.size());
            assertEquals(reject ? 4 : 16, rows.stream().filter(r -> r.path("stage").asString().equals("SAFE_TRANSPORT_DIAGNOSTIC")).count());
            if (reject) {
                var diagnostic = diagnostics.get(0); int index = rows.indexOf(diagnostic);
                assertEquals("RECEIVED", rows.get(index - 1).path("stage").asString());
                assertEquals("STOPPED_REVIEW_REQUIRED", rows.get(index + 1).path("stage").asString());
                assertEquals(index + 2, rows.size()); assertEquals("A4", diagnostic.path("scenario").asString());
                assertEquals("OPERATION_FIELDS", diagnostic.path("reason").asString()); assertEquals("OBJECT", diagnostic.path("operationType").asString());
                assertEquals("UNSUPPORTED", diagnostic.path("operationRoute").asString());
                assertEquals(6, diagnostic.path("missingDetailFields").asInt()); assertEquals(0, diagnostic.path("extraDetailFields").asInt());
                assertTrue(Files.exists(out.resolve("A1-saved.json"))); assertTrue(Files.exists(out.resolve("A3-saved.json")));
                for (String id : List.of("A4", "A2", "A5", "B1", "B3", "B2", "B4", "C1", "D1")) assertFalse(Files.exists(out.resolve(id + "-saved.json")));
                assertFalse(Files.exists(out.resolve("java-complete.json")));
                byte[] before = Files.readAllBytes(out.resolve("journal.jsonl"));
                assertThrows(Exception.class, () -> bridge.post("/counts", Map.of()));
                assertArrayEquals(before, Files.readAllBytes(out.resolve("journal.jsonl")));
            } else {
                assertTrue(Files.exists(out.resolve("java-complete.json")));
                assertEquals(5, rows.stream().filter(r -> r.path("stage").asString().equals("SOURCE_REVIEWED")).count());
            }
        } finally {
            child.destroy(); if (!child.waitFor(5, TimeUnit.SECONDS)) child.destroyForcibly();
            assertEquals(oldBefore, ExternalIntegrationV2DriverTest.hashes(oldPaid));
            assertEquals(registryBefore, ExternalIntegrationV2DriverTest.hashes(registry));
        }
    }
}
