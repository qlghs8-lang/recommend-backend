package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import static org.junit.jupiter.api.Assertions.*;

/** Real SDK/application/loopback HTTP/JWT/H2, synthetic provider only; no service DB or paid entry. */
class ExternalTransportDiagnosticsTest {
    @Test void normalElevenTurnsKeepLimitsStorageAndOwnership() throws Exception { run(false); }
    @Test void a3WebFailureRetainsReservationAndStopsBeforeLaterTurns() throws Exception { run(true); }

    private void run(boolean failWeb) throws Exception {
        Path root=Path.of("").toAbsolutePath();
        Path canonical=ExternalResearchActivationCheck.CANONICAL;
        Path oldPaid=canonical.resolve("target/external-integration-authorized-v1");
        Path stoppedPaid=canonical.resolve("target/external-research-recheck-v3-approved-v1");
        var oldBefore=ExternalIntegrationV2DriverTest.hashes(oldPaid);
        var stoppedBefore=ExternalIntegrationV2DriverTest.hashes(stoppedPaid);
        Path out=root.resolve("target/external-transport-diagnostics-offline-v1/"+UUID.randomUUID().toString().replace("-",""));
        Files.createDirectories(out);
        var args=new ArrayList<>(List.of("python","-B",root.resolve("scripts/external_transport_diagnostics.py").toString(),"--offline-bridge",out.toString()));
        if(failWeb)args.add("--synthetic-a3-web-failure");
        var builder=new ProcessBuilder(args).directory(root.toFile()).redirectError(ProcessBuilder.Redirect.DISCARD);
        for(String name:List.of("OPENAI_API_KEY","APP_TMDB_READACCESSTOKEN","JWT_SECRET","JAVA_TOOL_OPTIONS","JDK_JAVA_OPTIONS","_JAVA_OPTIONS"))builder.environment().remove(name);
        builder.environment().keySet().removeIf(name->name.startsWith("INTEGRATION_V2_"));
        var child=builder.start();
        try{
            String line;var reader=Executors.newSingleThreadExecutor();
            var stream=new BufferedReader(new InputStreamReader(child.getInputStream(),StandardCharsets.UTF_8));
            try{line=reader.submit(stream::readLine).get(20,TimeUnit.SECONDS);}finally{reader.shutdownNow();}
            assertNotNull(line,"Offline bridge must start");
            var hello=ExternalResearchActivationCheck.JSON.readTree(line);
            var binding=ExternalResearchActivationCheck.JSON.readTree(Files.readString(out.resolve("offline-binding.json")));
            assertEquals("EXTERNAL_TRANSPORT_DIAGNOSTICS_OFFLINE_V1",binding.path("scope").asString());
            assertFalse(binding.path("paidExecutionApproved").asBoolean());assertFalse(binding.path("liveReady").asBoolean());
            var bridge=new ExternalResearchActivationCheck.Bridge(hello.path("uri").asString(),hello.path("credential").asString(),true);
            if(failWeb)assertThrows(Throwable.class,()->ExternalResearchActivationCheck.run(bridge,out));
            else ExternalResearchActivationCheck.run(bridge,out);
            var rows=new ArrayList<tools.jackson.databind.JsonNode>();
            String journal=Files.readString(out.resolve("journal.jsonl"),StandardCharsets.UTF_8);
            for(String row:journal.split("\\R"))rows.add(ExternalResearchActivationCheck.JSON.readTree(row));
            assertFalse(journal.contains("private synthetic exception canary"));
            assertEquals(failWeb?3:16,rows.stream().filter(v->v.path("stage").asString().equals("DISPATCHED")).count());
            assertEquals(failWeb?2:16,rows.stream().filter(v->v.path("stage").asString().equals("RECEIVED")).count());
            assertEquals(failWeb?1:11,rows.stream().filter(v->v.path("stage").asString().equals("TURN_FINISHED")).count());
            assertEquals(failWeb?"0.27":"1.37",rows.get(rows.size()-1).path("reservedUsd").asString());
            var diagnostics=rows.stream().filter(v->v.path("stage").asString().equals("SAFE_TRANSPORT_DIAGNOSTIC")).toList();
            assertEquals(failWeb?3:16,diagnostics.size());
            if(failWeb){
                var diagnostic=diagnostics.get(2);int index=rows.indexOf(diagnostic);
                assertEquals("A3",diagnostic.path("scenario").asString());
                assertEquals("TIMEOUT",diagnostic.path("error").asString());
                assertEquals("UNOBSERVED",diagnostic.path("phase").asString());assertTrue(diagnostic.path("httpStatus").isNull());
                assertEquals("DISPATCHED",rows.get(index-1).path("stage").asString());
                assertEquals("REMOTE_OUTCOME_UNKNOWN",rows.get(index+1).path("stage").asString());
                assertEquals(index+2,rows.size());assertTrue(Files.exists(out.resolve("A1-saved.json")));
                for(String id:List.of("A3","A4","A2","A5","B1","B3","B2","B4","C1","D1"))assertFalse(Files.exists(out.resolve(id+"-saved.json")));
                assertFalse(Files.exists(out.resolve("java-complete.json")));
            }else{
                for(var diagnostic:diagnostics){assertEquals("NONE",diagnostic.path("error").asString());assertEquals("RETURNED",diagnostic.path("outcome").asString());}
                assertTrue(Files.exists(out.resolve("java-complete.json")));
                assertEquals(0,rows.stream().filter(v->v.path("stage").asString().equals("REMOTE_OUTCOME_UNKNOWN")).count());
            }
        }finally{
            child.destroy();if(!child.waitFor(5,TimeUnit.SECONDS))child.destroyForcibly();
            assertEquals(oldBefore,ExternalIntegrationV2DriverTest.hashes(oldPaid));
            assertEquals(stoppedBefore,ExternalIntegrationV2DriverTest.hashes(stoppedPaid));
        }
    }
}
