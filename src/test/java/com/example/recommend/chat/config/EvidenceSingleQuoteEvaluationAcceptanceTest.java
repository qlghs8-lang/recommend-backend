package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.nio.file.*;
import java.time.Instant;
import static com.example.recommend.chat.config.EvidenceSingleQuoteEvaluation.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static com.example.recommend.chat.config.EvidenceEvaluationRunnerTest.object;
import static org.junit.jupiter.api.Assertions.*;

/** Default invocation only prepares public inputs. A distinct explicit opt-in is required to read the evaluation key. */
class EvidenceSingleQuoteEvaluationAcceptanceTest {
    @Test void preflightAndExplicitLiveEvaluation() throws Exception {
        boolean run=Boolean.getBoolean("evidenceSingleQuoteV1");
        Path cwd=Path.of("").toAbsolutePath().normalize();
        assertTrue(cwd.equals(SOURCE)||cwd.equals(EXECUTION),"Use a reviewed checkout");
        Path out=cwd.resolve("target/evidence-single-quote-20261127");Files.createDirectories(out);
        Prepared prepared;
        try {
            prepared=preflight(SOURCE,EXECUTION,Instant.now(),"LIVE");
            if(Files.exists(CANONICAL_JOURNAL.resolve("journal.jsonl")))throw new Stop("ALREADY_STARTED_REVIEW_REQUIRED");
            if(run&&!"EVIDENCE_SINGLE_QUOTE_V1_EXPLICIT".equals(System.getenv("EVIDENCE_EVAL_LIVE_LAUNCH")))throw new Stop("EXPLICIT_LAUNCH_REQUIRED");
        }catch(Stop e) {
            Files.writeString(out.resolve("readiness.json"),JSON.writeValueAsString(object("protocol","EVIDENCE_SINGLE_QUOTE_V1","status",e.code,
                    "liveRequested",run,"providerCalls",0,"keyRead",false,"qualityAccepted",false)));
            if(run)fail("Live preflight blocked: "+e.code);return;
        }
        Files.writeString(out.resolve("readiness.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(object(
                "protocol","EVIDENCE_SINGLE_QUOTE_V1","status","READY_FOR_EXPLICIT_RUN","liveRequested",run,"keyRead",false,"providerCalls",0,
                "header",prepared.header(),"actualBilledUsd","UNKNOWN","qualityAccepted",false)));
        if(!run)return;
        prepared=withCeiling(prepared,System.getenv("CHAT_EVAL_MAX_USD"));
        String key=System.getenv("CHAT_EVAL_OPENAI_API_KEY");
        assertTrue(key!=null&&!key.isBlank(),"Set a dedicated evaluation key in a private terminal; never paste it into chat");
        var result=EvidenceSingleQuoteEvaluation.run(prepared,CANONICAL_JOURNAL,Gateway.provider(key),EvidenceSingleQuoteEvaluation.Limits.defaults());
        Files.writeString(CANONICAL_JOURNAL.resolve("result.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(result),StandardOpenOption.CREATE_NEW);
        assertEquals("EVALUATION_COMPLETE_CONTRACT_ONLY",result.status(),"Preserve journal/results and review; never retry automatically");
        assertFalse(result.applicationEligible());assertFalse(result.meaningCertified());
    }
}
