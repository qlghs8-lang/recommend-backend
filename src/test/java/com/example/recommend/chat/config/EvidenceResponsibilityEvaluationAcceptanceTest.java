package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.nio.file.*;
import java.time.Instant;
import static com.example.recommend.chat.config.EvidenceResponsibilityEvaluation.*;
import static com.example.recommend.chat.config.EvidenceResponsibilityJournal.PROTOCOL;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static com.example.recommend.chat.config.EvidenceEvaluationRunnerTest.object;
import static org.junit.jupiter.api.Assertions.*;

/** Default is a read-only plan/price/history check. Key access and dispatch require a separate explicit launcher. */
class EvidenceResponsibilityEvaluationAcceptanceTest {
    @Test void prepareOnlyUnlessExplicitlyLaunched() throws Exception {
        boolean run=Boolean.getBoolean("evidenceResponsibilityV1");var cwd=Path.of("").toAbsolutePath().normalize();
        assertTrue(cwd.equals(SOURCE)||cwd.equals(EXECUTION));var out=cwd.resolve("target/evidence-responsibility-live-20261129");Files.createDirectories(out);
        Prepared p;
        try {
            p=withCeiling(preflight(SOURCE,EXECUTION,Instant.now(),"LIVE"),System.getenv("CHAT_EVAL_MAX_USD"));
            if(Files.exists(CANONICAL_JOURNAL.resolve("journal.jsonl")))throw new Stop("ALREADY_STARTED_REVIEW_REQUIRED");
            if(run&&!"EVIDENCE_RESPONSIBILITY_V1_EXPLICIT".equals(System.getenv("EVIDENCE_EVAL_LIVE_LAUNCH")))throw new Stop("EXPLICIT_LAUNCH_REQUIRED");
        }catch(Stop e) {
            Files.writeString(out.resolve("readiness.json"),JSON.writeValueAsString(object("protocol",PROTOCOL,"status",e.code,"liveRequested",run,"keyRead",false,"providerCalls",0,"qualityAccepted",false)));
            if(run)fail("Live preparation blocked: "+e.code);return;
        }
        Files.writeString(out.resolve("readiness.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(object("protocol",PROTOCOL,
                "status","READY_FOR_EXPLICIT_RUN","liveRequested",run,"keyRead",false,"providerCalls",0,"header",p.header(),"qualityAccepted",false)));
        if(!run)return;
        String key=System.getenv("CHAT_EVAL_OPENAI_API_KEY");assertTrue(key!=null&&!key.isBlank(),"Use a dedicated key in a private terminal, never chat");
        var r=EvidenceResponsibilityEvaluation.run(p,CANONICAL_JOURNAL,Gateway.provider(key),Limits.defaults());
        Files.writeString(CANONICAL_JOURNAL.resolve("result.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(r),StandardOpenOption.CREATE_NEW);
        assertEquals("EVALUATION_COMPLETE_CONTRACT_ONLY",r.status(),"Preserve the new journal/result; never retry automatically");
        assertFalse(r.meaningCertified());assertFalse(r.applicationEligible());
    }
}
