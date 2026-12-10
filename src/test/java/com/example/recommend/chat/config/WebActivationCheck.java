package com.example.recommend.chat.config;

import com.example.recommend.chat.client.OpenAiClient;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

/** Current user authorized bounded closure; normal test runs never select this class. */
@EnabledIfEnvironmentVariable(named="OTT_PILOT_RUN",matches="WEB_ACTIVATION_CLOSEOUT_V1")
class WebActivationCheck {
    @Test void reviewedPublicWorks()throws Exception{
        Path root=Path.of("").toAbsolutePath().normalize();assertEquals(Path.of("C:/Users/jaehyeon/recommend-backend").toAbsolutePath().normalize(),root);
        Path folder=Path.of(System.getenv("OTT_PILOT_FOLDER")).toAbsolutePath().normalize();
        assertTrue(Set.of(root.resolve("target/quality-closeout-20261201/wave-1"),root.resolve("target/quality-closeout-20261201/wave-2")).contains(folder));
        byte[] bytes=Files.readAllBytes(folder.resolve("plan.json"));assertTrue(bytes.length<65536);
        assertEquals(OttLiveProbe.sha(bytes),Files.readString(folder.resolve("run.lock")));
        var plan=OttLiveProbe.JSON.readTree(bytes);assertEquals("WEB_ACTIVATION_CLOSEOUT_V1",plan.path("protocol").asString());
        assertEquals(OttLiveProbe.MODEL,plan.path("model").asString());assertEquals(2,plan.path("maxRequests").asInt());
        assertEquals("0.40",plan.path("allWavesCapUsd").asString());assertFalse(plan.path("enableBackend").asBoolean());
        for(String field:List.of("sourceSha256","historicalSha256"))for(var entry:plan.path(field).properties()){
            Path path=root.resolve(entry.getKey()).normalize();assertTrue(path.startsWith(root));
            assertEquals(entry.getValue().asString(),OttLiveProbe.sha(Files.readAllBytes(path)));
        }
        Path sdkLock=folder.resolve("run-v1/sdk.lock");Files.writeString(sdkLock,OttLiveProbe.sha(bytes),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);
        try(var channel=FileChannel.open(sdkLock,StandardOpenOption.WRITE)){channel.force(true);}
        var properties=new AiProperties();properties.setEnabled(true);properties.setModel(OttLiveProbe.MODEL);
        properties.setApiKey(System.getenv("OTT_PILOT_API_KEY"));properties.setMaxOutputTokens(800);properties.setTimeoutSeconds(20);
        properties.setWebSearchEnabled(true);properties.setWebSearchAllowedDomains(List.of("netflix.com","tv.apple.com","namu.wiki"));properties.validate();
        var works=Arrays.asList(OttLiveProbe.JSON.treeToValue(plan.path("works"),OttLiveProbe.Work[].class));
        var journal=new OttLiveProbe.Journal(folder.resolve("run-v1"));
        try(var client=new OpenAiClient(OttLiveProbe.observe(AiConfig.createSdk(properties,"https://api.openai.com/v1"),journal),properties)){
            var report=OttLiveProbe.check(works,properties,client,journal,new com.example.recommend.chat.client.OfficialTitlePageVerifier());
            assertEquals("PASS",report.get("status"),"Preserve this wave; no automatic replay.");
        }
    }
}
