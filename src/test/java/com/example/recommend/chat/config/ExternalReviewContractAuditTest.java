package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.service.*;
import com.example.recommend.chat.tmdb.TmdbMetadata;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.ObjectProvider;
import tools.jackson.databind.json.JsonMapper;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.LocalDate;
import java.util.*;
import java.util.concurrent.atomic.AtomicReference;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

/** Synthetic response contract audit. Only the owned loopback SDK endpoint is contacted. */
class ExternalReviewContractAuditTest {
    static final JsonMapper JSON = JsonMapper.builder().build();
    static final Path OUT = Path.of("target/external-review-contract-audit-20261202");
    static final ExternalWorkReference WORK = new ExternalWorkReference(TmdbMetadata.Media.TV, 77,
            "계약 검사 작품", LocalDate.of(2020, 1, 2));
    static final ExternalWorkReference OTHER = new ExternalWorkReference(TmdbMetadata.Media.TV, 78,
            "다른 계약 검사 작품", LocalDate.of(2021, 1, 2));

    static Map<String, Object> detail(Object turn, Object position) {
        var op = new LinkedHashMap<String, Object>();
        op.put("route", "DETAIL"); op.put("media", "ANY"); op.put("title", null);
        op.put("contentId", null); op.put("releaseYear", null);
        op.put("referenceTurn", turn); op.put("referencePosition", position);
        return op;
    }
    static Map<String, Object> plan(Map<String, Object> op) {
        var composition = new LinkedHashMap<String, Object>();
        composition.put("requests", List.of(op)); composition.put("comparison", false); composition.put("splitAfter", null);
        return Map.of("composition", composition, "constraints", List.of());
    }
    static Map<String, Object> envelope(Map<String, Object> plan) {
        return Map.of("id", "resp_synthetic_contract", "object", "response", "created_at", 1,
                "model", "synthetic-contract-model", "status", "completed", "output", List.of(Map.of(
                "id", "msg_synthetic_contract", "type", "message", "role", "assistant", "status", "completed",
                "content", List.of(Map.of("type", "output_text", "text", JSON.writeValueAsString(plan), "annotations", List.of())))),
                "usage", Map.of("input_tokens", 10, "output_tokens", 3, "total_tokens", 13,
                "input_tokens_details", Map.of("cached_tokens", 0), "output_tokens_details", Map.of("reasoning_tokens", 0)));
    }
    static List<AiMessage> context(String mode, String question) {
        var refs = mode.equals("TEXT_ONLY") ? List.<ExternalWorkReference>of()
                : mode.equals("MULTI") ? List.of(WORK, OTHER) : List.of(WORK);
        var messages = new ArrayList<>(List.of(new AiMessage(AiMessage.Role.USER, "합성 공개 작품 조회"),
                new AiMessage(AiMessage.Role.ASSISTANT, "합성 본문 ID 999 는 서버 참조가 아님", List.of(), refs)));
        if (mode.equals("OLDER")) {
            messages.add(new AiMessage(AiMessage.Role.USER, "감사"));
            messages.add(new AiMessage(AiMessage.Role.ASSISTANT, "안내"));
        }
        messages.add(new AiMessage(AiMessage.Role.USER, question));
        return messages;
    }
    record Case(String id, String scenario, Map<String, Object> operation, String context,
                boolean schemaAccepted, boolean parsed, boolean dispatched, String guardReason) { }

    static String question(String scenario) throws Exception {
        tools.jackson.databind.JsonNode fixture;
        try (var stream = ExternalReviewContractAuditTest.class.getResourceAsStream("/chat/external-integration-v2.json")) {
            if (stream == null) throw new IllegalStateException("Missing fixed external integration fixture");
            fixture = JSON.readTree(stream);
        }
        for (var item : fixture.get("scenarios"))
            if (item.get("id").asString().equals(scenario)) return item.get("question").asString();
        throw new AssertionError("Missing fixed scenario: " + scenario);
    }

    static List<Case> cases() {
        var media = detail(1, 0); media.put("media", "TV");
        var mixed = detail(1, 0); mixed.put("title", "계약 검사 작품");
        var clarify = new LinkedHashMap<String, Object>();
        clarify.put("route", "CLARIFY"); clarify.put("reason", null); clarify.put("source", null);
        return List.of(
                new Case("canonical_review", "A3", detail(1, 0), "SINGLE", true, true, true, "PASS"),
                new Case("explicit_single_position", "A3", detail(1, 1), "SINGLE", true, true, true, "REFERENCE_POSITION"),
                new Case("older_valid_reference", "A3", detail(2, 0), "OLDER", true, true, true, "REFERENCE_TURN"),
                new Case("missing_reference_turn", "A3", detail(2, 0), "SINGLE", true, true, false, "REFERENCE_TURN"),
                new Case("reference_media_tv", "A3", media, "SINGLE", true, false, false, "FOLLOWUP_MEDIA"),
                new Case("boolean_turn", "A3", detail(true, 0), "SINGLE", false, false, false, "REFERENCE_TURN"),
                new Case("mixed_title_reference", "A3", mixed, "SINGLE", true, false, false, "FOLLOWUP_TITLE"),
                new Case("unsupported", "A3", Map.of("route", "UNSUPPORTED"), "SINGLE", true, true, false, "OPERATION_FIELDS"),
                new Case("external_rationale", "A3", Map.of("route", "RATIONALE", "referenceTurn", 1, "referencePosition", 0), "SINGLE", true, true, false, "OPERATION_FIELDS"),
                new Case("clarify", "A3", clarify, "SINGLE", true, true, false, "OPERATION_FIELDS"),
                new Case("ambiguous_multi_context", "A3", detail(1, 0), "MULTI", true, true, false, "PASS"),
                new Case("out_of_range_position", "A3", detail(1, 3), "SINGLE", true, true, false, "REFERENCE_POSITION"),
                new Case("canonical_trend", "A4", detail(1, 0), "SINGLE", true, true, true, "PASS"),
                new Case("text_without_server_reference", "A3", detail(1, 0), "TEXT_ONLY", true, true, false, "PASS"));
    }

    @Test void sdkWireParserAndRouterMatrixExportsOnlySyntheticCases() throws Exception {
        Files.createDirectories(OUT);
        var body = new AtomicReference<String>(); var wire = new AtomicReference<String>();
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/v1/responses", exchange -> {
            wire.set(new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8));
            byte[] bytes = body.get().getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, bytes.length); exchange.getResponseBody().write(bytes); exchange.close();
        });
        server.start();
        var p = properties(List.of("namu.wiki", "netflix.com"));
        var rows = new ArrayList<Map<String, Object>>();
        try (var client = new OpenAiClient(AiConfig.createSdk(p,
                "http://127.0.0.1:" + server.getAddress().getPort() + "/v1"), p)) {
            for (var c : cases()) {
                String question = question(c.scenario());
                var context = context(c.context(), question); var response = envelope(plan(c.operation()));
                body.set(JSON.writeValueAsString(response));
                ChatPlan parsed = null;
                try { parsed = client.classify(context, new TurnBudget(p)); }
                catch (ChatException e) { assertFalse(c.parsed(), c.id()); assertEquals(502, e.status()); }
                assertEquals(c.parsed(), parsed != null, c.id());
                var request = JSON.readTree(wire.get());
                assertFalse(request.get("store").asBoolean());
                assertTrue(request.at("/text/format/strict").asBoolean());
                assertTrue(request.get("instructions").asString().contains("untrusted"));
                assertTrue(request.get("max_output_tokens").asInt() <= 800);
                boolean dispatched = parsed != null && dispatch(parsed, context);
                assertEquals(c.dispatched(), dispatched, c.id());
                var row = new LinkedHashMap<String, Object>();
                row.put("id", c.id()); row.put("scenario", c.scenario()); row.put("syntheticContext", c.context());
                row.put("response", response); row.put("schema", request.at("/text/format/schema"));
                row.put("expectedSchemaAccepted", c.schemaAccepted()); row.put("productParsed", parsed != null);
                row.put("externalDetailDispatched", dispatched); row.put("expectedGuardReason", c.guardReason());
                rows.add(row);
            }
        } finally { server.stop(0); }
        JSON.writerWithDefaultPrettyPrinter().writeValue(OUT.resolve("java-matrix.json").toFile(),
                Map.of("syntheticOnly", true, "actualProviderCalls", 0, "serviceDatabaseCalls", 0, "rows", rows));
    }

    @SuppressWarnings("unchecked")
    static boolean dispatch(ChatPlan plan, List<AiMessage> context) {
        var client = mock(AiClient.class); var rec = mock(CatalogRecommendations.class);
        var privateReader = mock(ChatInteractionReader.class); var catalog = mock(CatalogDetails.class);
        var external = mock(ExternalDiscoveryEnrichment.class);
        ObjectProvider<ExternalDiscoveryEnrichment> provider = mock(ObjectProvider.class);
        when(provider.getIfAvailable()).thenReturn(external);
        when(client.classify(anyList(), any())).thenReturn(plan);
        when(external.detail(any(), anyString(), any())).thenReturn(
                new ChatResponse("합성 외부 상세", null, false, List.of(), null, List.of(WORK)));
        new ChatRouter(client, rec, privateReader, catalog, properties(List.of("namu.wiki")),
                null, null, null, provider).reply(7, context);
        boolean called = !mockingDetails(external).getInvocations().isEmpty();
        if (called) verify(external).detail(eq(WORK), eq(context.get(context.size() - 1).text()), any());
        verifyNoInteractions(rec, privateReader, catalog);
        return called;
    }

    static AiProperties properties(List<String> domains) {
        var p = new AiProperties(); p.setApiKey("synthetic-contract-only"); p.setModel("synthetic-contract-model");
        p.setEnabled(true); p.setWebSearchEnabled(true); p.setWebSearchAllowedDomains(domains);
        p.setMaxOutputTokens(800); p.setTimeoutSeconds(20); return p;
    }

    @Test void domainDependentInstructionsAreCapturedWithoutModelJudgments() throws Exception {
        Files.createDirectories(OUT);
        var response = JSON.writeValueAsString(envelope(plan(detail(1, 0))));
        var wire = new AtomicReference<String>();
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/v1/responses", exchange -> {
            wire.set(new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8));
            var bytes = response.getBytes(StandardCharsets.UTF_8); exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, bytes.length); exchange.getResponseBody().write(bytes); exchange.close();
        });
        server.start(); var rows = new ArrayList<Map<String, Object>>();
        try {
            for (var domains : List.of(List.of("namu.wiki"), List.of("pedia.watcha.com"), List.of("kobis.or.kr"), List.of("example.invalid"))) {
                var p = properties(domains);
                try (var client = new OpenAiClient(AiConfig.createSdk(p,
                        "http://127.0.0.1:" + server.getAddress().getPort() + "/v1"), p)) {
                    client.classify(context("SINGLE", question("A3")), new TurnBudget(p));
                    var instructions = JSON.readTree(wire.get()).get("instructions").asString();
                    assertTrue(instructions.contains("turn=1 positions=1..1 source=TMDB_EXTERNAL"));
                    var row = new LinkedHashMap<String, Object>(); row.put("domains", domains);
                    row.put("researchExceptionPresent", instructions.contains("box-office/attention or review-keyword"));
                    row.put("catalogWordRestrictionPresent", instructions.contains("ONE identifiable catalog work"));
                    row.put("externalGuidanceMetadataOnlyWording", instructions.contains("support DETAIL follow-up metadata"));
                    row.put("reviewDomainsAvailable", !ResearchSources.domains(WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR, domains).isEmpty());
                    row.put("trendDomainsAvailable", !ResearchSources.domains(WebSearchRequest.Purpose.TREND_KR, domains).isEmpty());
                    rows.add(row);
                }
            }
        } finally { server.stop(0); }
        JSON.writerWithDefaultPrettyPrinter().writeValue(OUT.resolve("instruction-observations.json").toFile(),
                Map.of("syntheticOnly", true, "actualProviderCalls", 0, "rows", rows));
    }
}
