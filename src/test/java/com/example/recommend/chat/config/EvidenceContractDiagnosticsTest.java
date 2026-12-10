package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.util.*;
import java.util.function.Consumer;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototypeTest.*;
import static com.example.recommend.chat.config.EvidenceContractDiagnostics.*;
import static org.junit.jupiter.api.Assertions.*;

class EvidenceContractDiagnosticsTest {
    static Result mutated(Consumer<Map<String,Object>> change){
        var c=sample();var body=response(c,Decision.SUPPORTED);change.accept(body);
        var result=inspect(c,JSON.writeValueAsString(body),catalog(c.request().candidates().toArray(com.example.recommend.chat.client.CatalogCandidate[]::new)));
        assertNotNull(result.failure());assertNull(result.checked());return result;
    }
    @Test void acceptedResponsesStillPassTheFrozenValidatorWithoutCertifyingMeaning(){
        var c=sample();var current=catalog(c.request().candidates().toArray(com.example.recommend.chat.client.CatalogCandidate[]::new));
        for(var d:List.of(Decision.SUPPORTED,Decision.UNKNOWN,Decision.INSUFFICIENT_EVIDENCE)){
            var raw=JSON.writeValueAsString(response(c,d));var r=inspect(c,raw,current);
            assertNull(r.failure());assertEquals(check(c,raw,current),r.checked());assertFalse(r.checked().meaningCertified());
        }
    }
    @Test void reportsQuoteAndDuplicateFieldLocationsWithoutEchoingUntrustedValues(){
        var r=mutated(b->rows(b).get(0).put("evidence",List.of(Map.of("field","OVERVIEW","quote","PRIVATE_SENTINEL"))));
        assertEquals(new Failure(Code.QUOTE_NOT_VISIBLE,"$.judgments[0].evidence[0].quote"),r.failure());
        assertFalse(JSON.writeValueAsString(r).contains("PRIVATE_SENTINEL"));
        assertEquals(Code.EVIDENCE_FIELD_DUPLICATE,mutated(b->rows(b).get(0).put("evidence",List.of(
                Map.of("field","TITLE","quote","해양"),Map.of("field","TITLE","quote","탐험")))).failure().code());
    }
    @Test void diagnosesRelationshipScopeAndGroupFailuresWithoutRelaxingSupport(){
        assertEquals(Code.GROUP_SUPPORT,mutated(b->group(b).put("relationship","UNKNOWN")).failure().code());
        assertEquals(Code.REQUEST_SUPPORT,mutated(b->rows(b).get(0).put("scope","UNCERTAIN")).failure().code());
        assertEquals(Code.GROUP_COUNT,mutated(b->rows(b).get(0).put("groups",List.of())).failure().code());
        assertEquals(Code.GROUP_INDEX,mutated(b->group(b).put("index",12)).failure().code());
    }
    @Test void diagnosesShapeFingerprintIdsAndUtf16Bounds(){
        assertEquals(Code.SHAPE,mutated(b->b.put("untrusted_field","PRIVATE_SENTINEL")).failure().code());
        assertEquals(Code.FINGERPRINT,mutated(b->b.put("fingerprint","0".repeat(64))).failure().code());
        assertEquals(Code.CANDIDATE_ID,mutated(b->rows(b).get(0).put("id",987654)).failure().code());
        assertEquals(Code.TEXT_BOUND,mutated(b->rows(b).get(0).put("reason","😀".repeat(201))).failure().code());
        assertEquals(Code.ENUM_VALUE,mutated(b->group(b).put("centrality","PRIVATE_SENTINEL")).failure().code());
    }
    @Test void malformedJsonAndChangedSnapshotAreDistinct(){
        var c=sample();var current=catalog(c.request().candidates().toArray(com.example.recommend.chat.client.CatalogCandidate[]::new));
        assertEquals(Code.JSON_INVALID,inspect(c,"{",current).failure().code());
        assertEquals(Code.JSON_INVALID,inspect(c,"{\"fingerprint\":\"x\",\"fingerprint\":\"y\"}",current).failure().code());
        assertEquals(Code.SNAPSHOT,inspect(c,JSON.writeValueAsString(response(c,Decision.UNKNOWN)),Map.of()).failure().code());
        assertEquals(Code.RESPONSE_SIZE,inspect(c,"x".repeat(65537),current).failure().code());
    }
}
