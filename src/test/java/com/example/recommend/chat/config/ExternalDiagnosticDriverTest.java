package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import static org.junit.jupiter.api.Assertions.*;

/** Real SDK/HTTP/JWT/H2 with the new Python DiagnosticSession and exclusively synthetic transport. */
class ExternalDiagnosticDriverTest {
    @Test void diagnosticSessionCompletesElevenSyntheticTurns()throws Exception{run(false);}
    @Test void syntheticA3MismatchKeepsUsageAndStopsWithSpecificDiagnostic()throws Exception{run(true);}

    private void run(boolean reject)throws Exception{
        Path root=Path.of("").toAbsolutePath();
        Path paid=ExternalIntegrationV2DriverCheck.CANONICAL.resolve("target/external-integration-authorized-v1");
        var before=ExternalIntegrationV2DriverTest.hashes(paid);
        Path out=root.resolve("target/external-diagnostic-offline-v1/"+UUID.randomUUID());Files.createDirectories(out);
        var args=new ArrayList<>(List.of("python","-B",root.resolve("scripts/external_integration_v2_diagnostic_driver.py").toString(),"--offline-bridge",out.toString()));
        if(reject)args.add("--synthetic-a3-rejection");
        var builder=new ProcessBuilder(args).directory(root.toFile()).redirectError(ProcessBuilder.Redirect.DISCARD);
        for(String name:List.of("OPENAI_API_KEY","APP_TMDB_READACCESSTOKEN","JWT_SECRET","JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","_JAVA_OPTIONS"))builder.environment().remove(name);
        builder.environment().keySet().removeIf(name->name.startsWith("INTEGRATION_V2_"));
        var child=builder.start();
        try{
            String line;var reader=Executors.newSingleThreadExecutor();
            var stream=new BufferedReader(new InputStreamReader(child.getInputStream(),StandardCharsets.UTF_8));
            try{line=reader.submit(stream::readLine).get(20,TimeUnit.SECONDS);}finally{reader.shutdownNow();}
            assertNotNull(line,"Synthetic diagnostic bridge must start");
            var hello=ExternalIntegrationV2DriverCheck.JSON.readTree(line);
            var bridge=new ExternalIntegrationV2DriverCheck.Bridge(hello.path("uri").asString(),hello.path("credential").asString(),true);
            if(reject)assertThrows(Throwable.class,()->ExternalIntegrationV2DriverCheck.run(bridge,out));
            else ExternalIntegrationV2DriverCheck.run(bridge,out);
            var rows=new ArrayList<tools.jackson.databind.JsonNode>();
            for(String row:Files.readAllLines(out.resolve("journal.jsonl"),StandardCharsets.UTF_8))rows.add(ExternalIntegrationV2DriverCheck.JSON.readTree(row));
            assertEquals(reject?4:16,rows.stream().filter(v->v.path("stage").asString().equals("DISPATCHED")).count());
            assertEquals(reject?2:11,rows.stream().filter(v->v.path("stage").asString().equals("TURN_FINISHED")).count());
            assertEquals(reject?"0.29":"1.37",rows.get(rows.size()-1).path("reservedUsd").asString());
            var diagnostics=rows.stream().filter(v->v.path("stage").asString().equals("CLASSIFIER_CONTRACT_DIAGNOSTIC")).toList();
            if(reject){
                assertEquals(1,diagnostics.size());var diagnostic=diagnostics.get(0);
                assertEquals("A3",diagnostic.path("scenario").asString());assertEquals("REFERENCE_TURN",diagnostic.path("reason").asString());
                assertEquals("INTEGER",diagnostic.path("observedType").asString());
                assertTrue(Files.exists(out.resolve("A1-saved.json")));assertTrue(Files.exists(out.resolve("A2-saved.json")));
                assertFalse(Files.exists(out.resolve("A3-saved.json")));assertFalse(Files.exists(out.resolve("java-complete.json")));
                assertEquals("STOPPED_REVIEW_REQUIRED",rows.get(rows.size()-1).path("stage").asString());
            }else{
                assertTrue(diagnostics.isEmpty());assertTrue(Files.exists(out.resolve("java-complete.json")));
                assertEquals(22,ExternalIntegrationV2DriverCheck.JSON.readTree(Files.readString(out.resolve("java-complete.json"))).path("messages").asInt());
            }
        }finally{
            child.destroy();if(!child.waitFor(5,TimeUnit.SECONDS))child.destroyForcibly();
            assertEquals(before,ExternalIntegrationV2DriverTest.hashes(paid));
        }
    }
}
