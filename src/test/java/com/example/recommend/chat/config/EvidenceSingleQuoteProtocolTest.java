package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototypeTest.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunnerTest.object;
import static org.junit.jupiter.api.Assertions.*;

class EvidenceSingleQuoteProtocolTest {
    @Test void strictWireNarrowsBothEvidenceArraysAndPreservesRequestModelAndSafetySettings() throws Exception {
        var c=sample();var call=new EvidenceEvaluationRunner.Call("SYNTH",c.requestJson(),4096,Duration.ofSeconds(20));
        var before=JSON.readTree(com.openai.core.ObjectMappers.jsonMapper().writeValueAsString(EvidenceSdkAdapter.parameters(call)._body()));
        var after=JSON.readTree(com.openai.core.ObjectMappers.jsonMapper().writeValueAsString(EvidenceSingleQuoteProtocol.parameters(call)._body()));
        for(var key:List.of("input","model","service_tier","store","background","stream","max_output_tokens"))assertEquals(before.get(key),after.get(key),key);
        var format=after.get("text").get("format");assertTrue(format.get("strict").asBoolean());
        var props=format.get("schema").get("properties").get("judgments").get("items").get("properties");
        assertEquals(1,props.get("evidence").get("maxItems").asInt());
        assertEquals(1,props.get("groups").get("items").get("properties").get("evidence").get("maxItems").asInt());
        assertTrue(after.get("instructions").asString().contains(EvidenceSingleQuoteProtocol.RULE));
        assertEquals(2,JSON.readTree(JSON.writeValueAsString(EvidenceSdkAdapter.schema(c.requestJson()))).get("properties").get("judgments").get("items").get("properties").get("evidence").get("maxItems").asInt());
    }
    @Test void realRejectedResponseReproducesDuplicateOverviewAndAOneQuoteWitnessPasses() throws Exception {
        var base=EvidenceRetryEvaluation.preflight(EvidenceRetryEvaluation.SOURCE,EvidenceRetryEvaluation.EXECUTION,Instant.parse("2026-11-27T14:00:00Z"),"TEST");
        var b=base.plan().batches().stream().filter(v->v.id().equals("D06-B02")).findFirst().orElseThrow();
        var report=JSON.readTree(Files.readString(EvidenceRetryEvaluation.CANONICAL_JOURNAL.resolve("result.json")));
        var failed=report.get("batches").valueStream().filter(v->v.get("batchId").asString().equals(b.id())).findFirst().orElseThrow();
        var raw=failed.get("rejectedResponse").asString();
        var replay=EvidenceSingleQuoteProtocol.inspect(b.context(),raw,b.currentCatalog().get());
        assertEquals(EvidenceContractDiagnostics.Code.EVIDENCE_FIELD_DUPLICATE,replay.failure().code());
        assertEquals("$.judgments[3].groups[1].evidence[1].field",replay.failure().path());
        // Synthetic counterfactual ONLY: production never drops, merges, or rewrites response evidence.
        @SuppressWarnings("unchecked") var body=(Map<String,Object>)JSON.readValue(raw,Map.class);
        @SuppressWarnings("unchecked") var groups=(List<Map<String,Object>>)rows(body).get(3).get("groups");
        @SuppressWarnings("unchecked") var quotes=(List<Map<String,Object>>)groups.get(1).get("evidence");
        assertEquals(2,quotes.size());assertEquals("OVERVIEW",quotes.get(0).get("field"));assertEquals("OVERVIEW",quotes.get(1).get("field"));
        groups.get(1).put("evidence",List.of(quotes.get(0)));
        var witness=EvidenceSingleQuoteProtocol.inspect(b.context(),JSON.writeValueAsString(body),b.currentCatalog().get());
        assertNull(witness.failure());assertFalse(witness.checked().meaningCertified());
    }
    @Test void evenTwoDifferentValidFieldsAreRejectedByTheNarrowerContract(){
        var c=sample();var body=response(c,Decision.SUPPORTED);
        rows(body).get(0).put("evidence",List.of(object("field","TITLE","quote","해양"),object("field","OVERVIEW","quote","주인공")));
        var current=catalog(c.request().candidates().toArray(com.example.recommend.chat.client.CatalogCandidate[]::new));
        assertNotNull(EvidenceUnionPrototype.check(c,JSON.writeValueAsString(body),current));
        var r=EvidenceSingleQuoteProtocol.inspect(c,JSON.writeValueAsString(body),current);
        assertEquals(EvidenceContractDiagnostics.Code.EVIDENCE_COUNT,r.failure().code());assertNull(r.checked());
        assertEquals(2,((List<?>)rows(body).get(0).get("evidence")).size());
    }
    @Test void singleQuoteDoesNotPermitInventedEvidenceAndZeroGroupsRemainAControl(){
        var c=sample();var body=response(c,Decision.SUPPORTED);rows(body).get(0).put("evidence",List.of(object("field","OVERVIEW","quote","INVENTED")));
        var current=catalog(c.request().candidates().toArray(com.example.recommend.chat.client.CatalogCandidate[]::new));
        assertEquals(EvidenceContractDiagnostics.Code.QUOTE_NOT_VISIBLE,EvidenceSingleQuoteProtocol.inspect(c,JSON.writeValueAsString(body),current).failure().code());
        var p=EvidenceRetryEvaluation.preflight(EvidenceRetryEvaluation.SOURCE,EvidenceRetryEvaluation.EXECUTION,Instant.parse("2026-11-27T14:00:00Z"),"TEST");
        var control=p.plan().batches().stream().filter(v->v.caseId().equals("D15")).findFirst().orElseThrow();
        var schema=JSON.readTree(JSON.writeValueAsString(EvidenceSingleQuoteProtocol.schema(control.context().requestJson())));
        assertEquals(0,schema.get("properties").get("judgments").get("items").get("properties").get("groups").get("maxItems").asInt());
    }
    @Test void extendedRunIsStillBoundedAtTwentyCallsTwentySecondsEachAnd420SecondsTotal(){
        var defaults=EvidenceSingleQuoteEvaluation.Limits.defaults();assertEquals(20,defaults.maxAttempts());
        assertEquals(Duration.ofSeconds(20),defaults.perRequestTimeout());assertEquals(Duration.ofSeconds(420),defaults.runTimeout());
        assertThrows(EvidenceSingleQuoteEvaluation.Stop.class,()->new EvidenceSingleQuoteEvaluation.Limits(20,196608,4096,2000000,Duration.ofSeconds(21),Duration.ofSeconds(420)));
        assertThrows(EvidenceSingleQuoteEvaluation.Stop.class,()->new EvidenceSingleQuoteEvaluation.Limits(20,196608,4096,2000000,Duration.ofSeconds(20),Duration.ofSeconds(421)));
    }
}
