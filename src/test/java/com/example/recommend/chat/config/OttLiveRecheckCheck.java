package com.example.recommend.chat.config;

import com.example.recommend.chat.client.OpenAiClient;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

/** Explicit second pilot; the first plan/lock/results are immutable. Not an ordinary test target. */
@EnabledIfEnvironmentVariable(named="OTT_PILOT_RUN",matches="OTT_NORMALIZED_RECHECK_V1")
class OttLiveRecheckCheck {
    @Test void twoReviewedPublicWorksNoRetry()throws Exception{
        Path root=Path.of("").toAbsolutePath().normalize();
        assertEquals(Path.of("C:/Users/jaehyeon/recommend-backend").toAbsolutePath().normalize(),root);
        Path folder=Path.of(System.getenv("OTT_PILOT_FOLDER")).toAbsolutePath().normalize();
        assertEquals(root.resolve("target/ott-recheck-20261201"),folder);
        assertFalse(Files.isSymbolicLink(folder));
        Path planPath=folder.resolve("prepared-v1/plan.json");assertTrue(Files.size(planPath)<65536);
        byte[] bytes=Files.readAllBytes(planPath);
        assertEquals(OttLiveProbe.sha(bytes),Files.readString(folder.resolve("run.lock")));
        var plan=OttLiveProbe.JSON.readTree(bytes);
        assertEquals("OTT_NORMALIZED_RECHECK_V1",plan.path("protocol").asString());
        assertEquals(OttLiveProbe.MODEL,plan.path("model").asString());
        assertEquals(2,plan.path("maxRequests").asInt());assertEquals("0.25",plan.path("internalReservationCapUsd").asString());
        assertFalse(plan.path("enableBackend").asBoolean());
        for(String field:List.of("sourceSha256","priorArtifactsSha256")){
            var entries=plan.path(field).properties();assertFalse(entries.isEmpty());
            for(var entry:entries){
                Path path=root.resolve(entry.getKey()).normalize();assertTrue(path.startsWith(root));
                assertEquals(entry.getValue().asString(),OttLiveProbe.sha(Files.readAllBytes(path)));
            }
        }
        // A direct repeated JUnit invocation must not open another SDK journal despite the outer lock.
        Path sdkLock=folder.resolve("run-v1/sdk.lock");
        Files.writeString(sdkLock,OttLiveProbe.sha(bytes),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);
        try(var channel=FileChannel.open(sdkLock,StandardOpenOption.WRITE)){channel.force(true);}
        var properties=new AiProperties();properties.setEnabled(true);properties.setModel(OttLiveProbe.MODEL);
        properties.setApiKey(System.getenv("OTT_PILOT_API_KEY"));properties.setMaxOutputTokens(800);properties.setTimeoutSeconds(20);
        properties.setWebSearchEnabled(true);properties.setWebSearchAllowedDomains(List.of("netflix.com","tv.apple.com","namu.wiki"));properties.validate();
        var works=Arrays.asList(OttLiveProbe.JSON.treeToValue(plan.path("works"),OttLiveProbe.Work[].class));
        var journal=new OttLiveProbe.Journal(folder.resolve("run-v1"));
        var sdk=AiConfig.createSdk(properties,"https://api.openai.com/v1");
        try(var client=new OpenAiClient(OttLiveProbe.observe(sdk,journal),properties)){
            var report=OttLiveProbe.check(works,properties,client,journal);
            assertEquals("PASS",report.get("status"),"Recheck stopped; preserve journals, no automatic retry");
        }
    }
}
