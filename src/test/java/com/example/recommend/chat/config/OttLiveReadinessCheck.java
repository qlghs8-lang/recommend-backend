package com.example.recommend.chat.config;

import com.example.recommend.chat.client.OpenAiClient;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import java.nio.file.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

/** Explicit launcher only; excluded from ordinary test naming and gated by a process marker. */
@EnabledIfEnvironmentVariable(named="OTT_PILOT_RUN",matches="OTT_TWO_PUBLIC_WORKS_V1")
class OttLiveReadinessCheck {
    @Test void twoPublicWorksNoRetry()throws Exception{
        Path folder=Path.of(System.getenv("OTT_PILOT_FOLDER")).toAbsolutePath().normalize();
        assertEquals(Path.of("target/ott-live-20261130").toAbsolutePath().normalize(),folder);
        assertFalse(Files.isSymbolicLink(folder));assertTrue(Files.exists(folder.resolve("run.lock")));
        Path planPath=folder.resolve("prepared-v1/plan.json");assertTrue(Files.size(planPath)<30000);
        var plan=OttLiveProbe.JSON.readTree(planPath.toFile());assertEquals(OttLiveProbe.MODEL,plan.path("model").asString());
        assertEquals(2,plan.path("maxRequests").asInt());assertEquals("0.25",plan.path("internalReservationCapUsd").asString());
        var properties=new AiProperties();properties.setEnabled(true);properties.setModel(plan.path("model").asString());
        properties.setApiKey(System.getenv("OTT_PILOT_API_KEY"));properties.setMaxOutputTokens(800);properties.setTimeoutSeconds(20);
        properties.setWebSearchEnabled(true);properties.setWebSearchAllowedDomains(List.of("netflix.com","tv.apple.com","namu.wiki"));properties.validate();
        var works=Arrays.asList(OttLiveProbe.JSON.treeToValue(plan.path("works"),OttLiveProbe.Work[].class));
        var journal=new OttLiveProbe.Journal(folder.resolve("run-v1"));
        var sdk=AiConfig.createSdk(properties,"https://api.openai.com/v1");
        try(var client=new OpenAiClient(OttLiveProbe.observe(sdk,journal),properties)){
            var report=OttLiveProbe.check(works,properties,client,journal);
            assertEquals("PASS",report.get("status"),"Web pilot stopped; preserve journal, no automatic retry");
        }
    }
}
