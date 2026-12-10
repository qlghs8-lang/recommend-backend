package com.example.recommend.chat.tmdb;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import tools.jackson.databind.json.JsonMapper;
import java.nio.file.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.assertEquals;

/** Only the explicit launcher invokes this class; ordinary tests never call the real provider. */
@EnabledIfEnvironmentVariable(named="TMDB_READINESS_RUN",matches="TMDB_READINESS_TWO_WORKS_V1")
class TmdbLiveReadinessCheck {
    @Test void twoPublicWorks() throws Exception {
        var json=JsonMapper.builder().build();
        var folder=Path.of(System.getenv("TMDB_READINESS_FOLDER")).toAbsolutePath().normalize();
        var allowed=Path.of("target/tmdb-readiness-20261130").toAbsolutePath().normalize();
        if(!folder.startsWith(allowed) || Files.isSymbolicLink(folder)) throw new IllegalArgumentException("Invalid probe folder");
        Path snapshot=folder.resolve("public-snapshot.json");
        if(Files.isSymbolicLink(snapshot) || Files.size(snapshot)>20000) throw new IllegalArgumentException("Invalid probe input");
        var report=new LinkedHashMap<String,Object>();report.put("status","NOT_COMPLETED");
        try {
            var works=Arrays.asList(json.readValue(snapshot.toFile(),TmdbReadinessProbe.Work[].class));
            var properties=new TmdbProperties();properties.setEnabled(true);
            properties.setReadAccessToken(System.getenv("APP_TMDB_READACCESSTOKEN"));properties.validate();
            report.putAll(TmdbReadinessProbe.check(works,properties,new TmdbHttpClient(properties)));
        } catch(RuntimeException error) {
            // Never serialize a token, exception, raw provider body, or connection detail.
            report.put("status","NOT_COMPLETED");report.put("error","Probe stopped; internal details withheld");
        } finally {
            json.writerWithDefaultPrettyPrinter().writeValue(folder.resolve("provider-report.json").toFile(),report);
        }
        assertEquals("PASS",report.get("status"),"Bounded TMDB diagnostic did not pass; see sanitized report");
    }
}
