package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import static org.junit.jupiter.api.Assertions.*;

/** Actual app/SDK/JWT/loopback/H2 with a separate synthetic-only usage journal. */
class ExternalResearchUsageV6ConnectedTest {
    static final String SCOPE = "EXTERNAL_RESEARCH_USAGE_V6";
    static final String BASE = "target/external-research-usage-v6-operational-offline-v1";
    static final String EVENT = "USAGE_CONTRACT_DIAGNOSTIC_V1";

    @Test void normalElevenTurnsKeepHistoryOwnershipAndSixteenSdkCalls() throws Exception { run("OFFLINE", "NONE", "A1"); }
    @Test void a1IncompleteRecordsOneReasonAndZeroMessages() throws Exception { run("OFFLINE", "INCOMPLETE", "A1"); }
    @Test void a4IncompletePreservesPrefixAndStopsBeforeReceived() throws Exception { run("OFFLINE", "INCOMPLETE", "A4"); }
    @Test void a4ClassifierFailureRemainsAfterReceivedWithoutUsageDiagnostic() throws Exception { run("OFFLINE", "A4_UNSUPPORTED", "A4"); }
    @Test void nullUsageProjectionFailureDoesNotInventUsageReason() throws Exception { run("OFFLINE", "NULL_USAGE", "A1"); }

    @Test void fakeApprovedNormal() throws Exception { run("APPROVED", "NONE", "A1"); }
    @Test void fakeApprovedA1Incomplete() throws Exception { run("APPROVED", "INCOMPLETE", "A1"); }
    @Test void fakeApprovedA4Incomplete() throws Exception { run("APPROVED", "INCOMPLETE", "A4"); }
    @Test void fakeApprovedClassifierReject() throws Exception { run("APPROVED", "A4_UNSUPPORTED", "A4"); }
    @Test void fakeApprovedNullUsage() throws Exception { run("APPROVED", "NULL_USAGE", "A1"); }

    @Test void applicationClassesLoadOnlyFromIsolatedDirectory() throws Exception {
        Path expected=Path.of("").toAbsolutePath().resolve("target/external-research-usage-v6-completion-20261203/isolated-app");
        assertEquals(expected.toRealPath(),Path.of(com.example.recommend.chat.client.OpenAiClient.class.getProtectionDomain().getCodeSource().getLocation().toURI()).toRealPath());
        assertFalse(Files.exists(expected.resolve("application.properties")));
    }
    @Test void historicalTestDependenciesLoadOnlyFromIsolatedDirectory() throws Exception {
        Path expected=Path.of("").toAbsolutePath().resolve("target/external-research-usage-v6-completion-20261203/isolated-tests");
        assertEquals(expected.toRealPath(),Path.of(ExternalIntegrationV2Guard.class.getProtectionDomain().getCodeSource().getLocation().toURI()).toRealPath());
    }

    @Test void defaultDriverEntryRemainsInert() throws Exception {
        assertNull(System.getProperty("external.research.usage.v6.run"));
        var before=new java.io.ByteArrayOutputStream();var old=System.out;
        try{System.setOut(new java.io.PrintStream(before));ExternalResearchUsageV6ConnectedCheck.main(new String[0]);}
        finally{System.setOut(old);}
        assertTrue(before.toString(StandardCharsets.UTF_8).contains("V6_DRIVER_DISABLED"));
    }
    @Test void invalidSyntheticBridgeUriFailsBeforeConnecting() {
        assertThrows(Exception.class,()->new ExternalResearchUsageV6ConnectedCheck.Bridge("https://example.invalid","a".repeat(64),"APPROVED"));
    }

    private void run(String mode, String fault, String scenario) throws Exception {
        Path root = Path.of("").toAbsolutePath();
        Path out = root.resolve(BASE + "/" + UUID.randomUUID().toString().replace("-", ""));
        assertFalse(Files.exists(out));
        var builder = new ProcessBuilder("python", "-B", root.resolve("scripts/external_research_usage_v6_connected.py").toString(),
                "--offline-bridge", out.toString(), "--synthetic-mode", mode, "--synthetic-fault", fault, "--scenario", scenario)
                .directory(root.toFile()).redirectError(ProcessBuilder.Redirect.DISCARD);
        for (String key : List.of("OPENAI_API_KEY", "APP_TMDB_READACCESSTOKEN", "JWT_SECRET", "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS")) builder.environment().remove(key);
        builder.environment().keySet().removeIf(key -> key.startsWith("INTEGRATION_V2_"));
        var child = builder.start();
        try {
            String line;
            var executor = Executors.newSingleThreadExecutor();
            var stream = new BufferedReader(new InputStreamReader(child.getInputStream(), StandardCharsets.UTF_8));
            try { line = executor.submit(stream::readLine).get(20, TimeUnit.SECONDS); }
            finally { executor.shutdownNow(); }
            assertNotNull(line, "Synthetic-only broker must start");
            var json = ExternalResearchUsageV6ConnectedCheck.JSON;
            var hello = json.readTree(line);
            var binding = json.readTree(Files.readString(out.resolve("offline-binding.json")));
            assertEquals(SCOPE, binding.path("scope").asString());
            assertEquals(mode, binding.path("mode").asString());
            assertTrue(binding.path("syntheticOnly").asBoolean());
            assertFalse(binding.path("paidExecutionApproved").asBoolean());
            assertFalse(binding.path("liveReady").asBoolean());
            var bridge = new ExternalResearchUsageV6ConnectedCheck.Bridge(hello.path("uri").asString(), hello.path("credential").asString(), mode);
            boolean normal = fault.equals("NONE"), prefix = scenario.equals("A4");
            if (normal) ExternalResearchUsageV6ConnectedCheck.run(bridge, out);
            else assertThrows(Throwable.class, () -> ExternalResearchUsageV6ConnectedCheck.run(bridge, out));
            var storage = json.readTree(Files.readString(out.resolve("java-observed-storage.json")));
            assertTrue(storage.path("syntheticOnly").asBoolean());
            assertEquals(4, storage.path("roomsCreated").asInt());
            assertEquals(normal ? 22 : prefix ? 4 : 0, storage.path("messageCount").asInt());
            assertEquals(normal ? 10 : prefix ? 4 : 0, storage.at("/messagesByRoom/A").asInt());
            assertEquals(normal ? 8 : 0, storage.at("/messagesByRoom/B").asInt());
            assertEquals(normal ? 2 : 0, storage.at("/messagesByRoom/C").asInt());
            assertEquals(normal ? 2 : 0, storage.at("/messagesByRoom/D").asInt());
            var rows = new ArrayList<tools.jackson.databind.JsonNode>();
            String journal = Files.readString(out.resolve("journal.jsonl"));
            for (String row : journal.split("\\R")) rows.add(json.readTree(row));
            for (var row : rows) { assertEquals(SCOPE, row.path("protocolScope").asString()); assertTrue(row.path("syntheticOnly").asBoolean()); }
            long sent = rows.stream().filter(r -> r.path("stage").asString().equals("DISPATCHED")).count();
            long received = rows.stream().filter(r -> r.path("stage").asString().equals("RECEIVED")).count();
            long turns = rows.stream().filter(r -> r.path("stage").asString().equals("TURN_FINISHED")).count();
            boolean classifyReject = fault.equals("A4_UNSUPPORTED");
            assertEquals(normal ? 16 : prefix ? 4 : 1, sent);
            assertEquals(normal ? 16 : prefix ? classifyReject ? 4 : 3 : 0, received);
            assertEquals(normal ? 11 : prefix ? 2 : 0, turns);
            var diagnostics = rows.stream().filter(r -> r.path("stage").asString().equals(EVENT)).toList();
            assertEquals(fault.equals("INCOMPLETE") ? 1 : 0, diagnostics.size());
            assertEquals(classifyReject ? 1 : 0, rows.stream().filter(r -> r.path("stage").asString().equals("FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2")).count());
            if (!diagnostics.isEmpty()) {
                var diagnostic = diagnostics.get(0); int index = rows.indexOf(diagnostic);
                assertEquals("SAFE_TRANSPORT_DIAGNOSTIC", rows.get(index - 1).path("stage").asString());
                assertEquals("REMOTE_OUTCOME_UNKNOWN", rows.get(index + 1).path("stage").asString());
                assertEquals("STATUS", diagnostic.path("condition").asString());
                assertEquals("RESPONSE", diagnostic.path("contractStage").asString());
                assertEquals("INCOMPLETE", diagnostic.at("/fields/status").asString());
                assertEquals("AT", diagnostic.at("/fields/outputLimitRelation").asString());
                // This is the current synthetic SDK wire, never evidence about the historical call.
                assertEquals(544, diagnostic.at("/fields/requestMaxOutputTokens").asInt());
                assertEquals("CAPTURED_WIRE", diagnostic.at("/fields/requestMaximumOrigin").asString());
            }
            assertEquals(normal ? "1.37" : prefix ? "0.29" : "0.02", rows.get(rows.size() - 1).path("reservedUsd").asString());
            assertEquals(normal ? "TURN_FINISHED" : classifyReject ? "STOPPED_REVIEW_REQUIRED" : "REMOTE_OUTCOME_UNKNOWN",
                         rows.get(rows.size() - 1).path("stage").asString());
            if (!normal) {
                assertFalse(Files.exists(out.resolve(scenario + "-saved.json")));
                byte[] before = Files.readAllBytes(out.resolve("journal.jsonl"));
                assertThrows(Exception.class, () -> bridge.post("/counts", Map.of()));
                assertArrayEquals(before, Files.readAllBytes(out.resolve("journal.jsonl")));
            }
            assertFalse(journal.contains("synthetic-v5-only"));
            assertFalse(journal.contains(hello.path("credential").asString()));
            Files.writeString(out.resolve("offline-acceptance.json"), json.writeValueAsString(Map.of(
                    "status", "PASS_SYNTHETIC_NOT_PROVIDER", "fault", fault, "scenario", scenario,
                    "sent", sent, "received", received, "finishedTurns", turns, "messages", storage.path("messageCount").asInt(),
                    "usageDiagnostics", diagnostics.size(), "humanReview", "PENDING")), StandardOpenOption.CREATE_NEW);
        } finally {
            child.destroy();
            if (!child.waitFor(5, TimeUnit.SECONDS)) { child.destroyForcibly(); assertTrue(child.waitFor(5, TimeUnit.SECONDS)); }
        }
    }
}
