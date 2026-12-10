package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.Executors;
import static org.junit.jupiter.api.Assertions.*;

class ExternalIntegrationV2DriverTest {
    @Test void mysqlGuardPreservesExistingConnectionOptionsAndRejectsAnotherDatabase(){
        assertDoesNotThrow(()->ExternalIntegrationV2DriverCheck.validateMysql("jdbc:mysql://localhost:3306/myproject?characterEncoding=UTF-8&allowPublicKeyRetrieval=true"));
        for(String url:List.of("jdbc:mysql://remote:3306/myproject","jdbc:mysql://localhost:3306/other","jdbc:h2:mem:other"))
            assertThrows(IllegalStateException.class,()->ExternalIntegrationV2DriverCheck.validateMysql(url));
    }
    static Map<String,String> hashes(Path folder)throws Exception{
        var result=new TreeMap<String,String>();result.put("directoryExists",String.valueOf(Files.exists(folder)));
        if(Files.exists(folder))try(var paths=Files.walk(folder)){
            for(var p:paths.filter(Files::isRegularFile).toList())result.put(folder.relativize(p).toString(),HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(p))));
        }
        return result;
    }
    @Test void realSdkProductHttpJwtAndH2UseTheSameSharedLedgerBridgeWithoutPaidTransport()throws Exception{
        Path root=Path.of("").toAbsolutePath();Path out=root.resolve("target/external-v2-driver-offline/"+UUID.randomUUID());Files.createDirectories(out);
        var paidBefore=hashes(root.resolve("target/external-integration-authorized-v1"));
        var child=new ProcessBuilder("python","-B",root.resolve("scripts/external_integration_v2_driver.py").toString(),"--offline-bridge",out.toString())
                .directory(root.toFile()).redirectError(ProcessBuilder.Redirect.DISCARD).start();
        try{
            var stream=new BufferedReader(new InputStreamReader(child.getInputStream(),java.nio.charset.StandardCharsets.UTF_8));String line;
            var reader=Executors.newSingleThreadExecutor();try{line=reader.submit(stream::readLine).get(20,TimeUnit.SECONDS);}finally{reader.shutdownNow();}assertNotNull(line,"Synthetic bridge must start");
            var hello=ExternalIntegrationV2DriverCheck.JSON.readTree(line);var b=new ExternalIntegrationV2DriverCheck.Bridge(hello.path("uri").asString(),hello.path("credential").asString(),true);
            ExternalIntegrationV2DriverCheck.run(b,out);
            var lines=Files.readAllLines(out.resolve("journal.jsonl"));assertEquals(16,lines.stream().filter(v->v.contains("\"stage\":\"RESERVED_BEFORE_DISPATCH\"")).count());
            assertEquals(11,lines.stream().filter(v->v.contains("\"stage\":\"TURN_FINISHED\"")).count());
            assertTrue(lines.get(lines.size()-1).contains("\"reservedUsd\":\"1.37\""));assertTrue(Files.exists(out.resolve("java-complete.json")));
            assertEquals(paidBefore,hashes(root.resolve("target/external-integration-authorized-v1")));
        }finally{child.destroy();if(!child.waitFor(5,TimeUnit.SECONDS))child.destroyForcibly();}
    }
}
