package com.example.recommend.chat.tmdb;

import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.config.AiProperties;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import tools.jackson.databind.json.JsonMapper;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import static org.mockito.Mockito.*;

/** Manual public identity reads only. Not matched by ordinary *Test runs. No Spring/MySQL/OpenAI. */
@EnabledIfEnvironmentVariable(named="EXTERNAL_IDENTITY_RUN",matches="PUBLIC_IDENTITIES_NO_OPENAI_V1")
class ExternalIdentityReadinessCheck {
    static final JsonMapper JSON=JsonMapper.builder().build();
    static final Path CANONICAL=Path.of("C:/Users/jaehyeon/recommend-backend").toAbsolutePath().normalize();
    static Map<String,Object> inspect(TmdbCatalogTool tool){
        var rows=new ArrayList<Map<String,Object>>();
        for(String query:List.of("amazing digital circus","대도시의 사랑법")){
            var result=tool.findTitle(query,new TurnBudget(new AiProperties()),Duration.ofSeconds(5));
            var candidates=result.candidates().stream().filter(d->TmdbTitleQuery.matches(query,d))
                    .filter(d->d.releaseDate()!=null&&d.fetchedAt()!=null)
                    .map(d->Map.<String,Object>of("media",d.media().name(),"tmdbId",d.tmdbId(),"title",d.title(),"originalTitle",d.originalTitle(),"releaseDate",d.releaseDate().toString(),"sourceUrl",d.sourceUrl(),"fetchedAt",d.fetchedAt().toString())).toList();
            rows.add(Map.of("query",query,"status",result.status().name(),"candidates",candidates));
            if(result.status()!=TmdbHttpClient.Status.FOUND)break;
        }
        return Map.of("queries",rows,"maxTmdbGets",6,"openAiCalls",0,"databaseCalls",0,"classification","fixed public locator / no model");
    }
    @Test void inspectTwoFixedPublicTitlesWithoutPaidRequests()throws Exception{
        if(!Path.of("").toRealPath().equals(CANONICAL.toRealPath()))throw new IllegalStateException("Working checkout required");
        Path folder=CANONICAL.resolve("target/external-integration-readiness-20261201/tmdb-v1");Files.createDirectories(folder);
        try(var lock=FileChannel.open(folder.resolve("run.lock"),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
            lock.write(java.nio.ByteBuffer.wrap("public identities / max6 GET / no retries".getBytes(java.nio.charset.StandardCharsets.UTF_8)));lock.force(true);
        }
        var p=new TmdbProperties();p.setEnabled(true);p.setReadAccessToken(System.getenv("APP_TMDB_READACCESSTOKEN"));p.validate();
        var calls=new java.util.concurrent.atomic.AtomicInteger();
        var transport=new TmdbHttpClient(p){
            private void count(){if(calls.incrementAndGet()>6)throw new IllegalStateException("Identity HTTP limit");}
            @Override Search search(String q,Duration remaining){count();return super.search(q,remaining);}
            @Override Fetch fetch(TmdbMetadata.Media m,long id,Duration remaining){count();return super.fetch(m,id,remaining);}
        };
        var sources=mock(TmdbSourceRepository.class);var tool=new TmdbCatalogTool(p,transport,sources);
        var report=new LinkedHashMap<String,Object>();report.put("status","STARTED");report.put("actualBilling","NOT_OPENAI");
        try{report.putAll(inspect(tool));report.put("status","OBSERVED_PUBLIC_IDENTITIES");verifyNoInteractions(sources);}
        catch(RuntimeException e){report.put("status","STOPPED_REVIEW_REQUIRED");report.put("reason","IDENTITY_PROBE_FAILED_DETAILS_WITHHELD");throw new IllegalStateException("Public identity check stopped; inspect sanitized report");}
        finally{report.put("tmdbGets",calls.get());report.put("finishedAt",Instant.now().toString());JSON.writerWithDefaultPrettyPrinter().writeValue(folder.resolve("report.json").toFile(),report);}
    }
}
