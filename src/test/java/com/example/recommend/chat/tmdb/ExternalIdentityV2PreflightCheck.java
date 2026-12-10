package com.example.recommend.chat.tmdb;

import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.config.AiProperties;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import tools.jackson.databind.json.JsonMapper;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import static org.mockito.Mockito.*;

/** Explicit manual public read, not an ordinary *Test. No Spring, MySQL or OpenAI. */
@EnabledIfSystemProperty(named="external.identity.v2.run",matches="PUBLIC_READONLY_V2")
class ExternalIdentityV2PreflightCheck {
    static final JsonMapper JSON=JsonMapper.builder().build();
    static final Path ROOT=Path.of("C:/Users/jaehyeon/recommend-backend").toAbsolutePath().normalize();
    static final String BASE="target/external-integration-v2-preflight-20261201/tmdb";
    static void writeNew(Path file,Object value)throws Exception{
        Files.createDirectories(file.getParent());byte[] bytes=JSON.writeValueAsString(value).getBytes(StandardCharsets.UTF_8);
        try(var channel=FileChannel.open(file,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
            var buffer=ByteBuffer.wrap(bytes);while(buffer.hasRemaining())channel.write(buffer);channel.force(true);
        }
    }
    static final class Attempts {
        private final Path folder;private int count;
        Attempts(Path folder){this.folder=folder;}
        synchronized void before(String kind){
            if(count>=6)throw new IllegalStateException("Public GET limit consumed");
            try{writeNew(folder.resolve("attempt-"+(++count)+".lock"),Map.of("sequence",count,"kind",kind,"reservedAt",Instant.now().toString()));}
            catch(Exception e){throw new IllegalStateException("Public attempt receipt failed; no retry");}
        }
        int count(){return count;}
    }
    static Map<String,Object> project(TmdbMetadata d){
        return Map.of("media",d.media().name(),"tmdbId",d.tmdbId(),"title",d.title(),"originalTitle",d.originalTitle(),
                "releaseDate",d.releaseDate().toString(),"sourceUrl",d.sourceUrl(),"fetchedAt",d.fetchedAt().toString());
    }
    static Map<String,Object> inspect(TmdbCatalogTool tool,TmdbHttpClient transport){
        var result=tool.findTitle("amazing digital circus",new TurnBudget(new AiProperties()),Duration.ofSeconds(5));
        var matches=result.candidates().stream().filter(d->TmdbTitleQuery.matches("amazing digital circus",d)).toList();
        if(result.status()!=TmdbHttpClient.Status.FOUND||matches.size()!=1)throw new IllegalStateException("External TV not uniquely confirmed");
        var tv=matches.get(0);
        if(tv.media()!=TmdbMetadata.Media.TV||tv.tmdbId()!=261145||!"어메이징 디지털 서커스".equals(tv.title())
                ||!"The Amazing Digital Circus".equals(tv.originalTitle())||!LocalDate.of(2023,10,13).equals(tv.releaseDate()))throw new IllegalStateException("External TV identity changed");
        var fetched=transport.fetch(TmdbMetadata.Media.MOVIE,1154154,Duration.ofSeconds(5));var movie=fetched.metadata();
        if(fetched.status()!=TmdbHttpClient.Status.FOUND||movie==null||movie.media()!=TmdbMetadata.Media.MOVIE||movie.tmdbId()!=1154154
                ||!"대도시의 사랑법".equals(movie.title())||!LocalDate.of(2024,10,1).equals(movie.releaseDate()))throw new IllegalStateException("Catalog movie identity changed");
        return Map.of("tvCandidates",List.of(project(tv)),"movie",project(movie));
    }
    @Test void boundedPublicPreflightWithoutPaidRequests()throws Exception{
        if(!Path.of("").toRealPath().equals(ROOT.toRealPath()))throw new IllegalStateException("Working checkout required");
        // The manual Java entry also verifies all pinned sources before reading the private TMDB token.
        var precheck=new ProcessBuilder("python","-B",ROOT.resolve("scripts/external_integration_v2_preflight.py").toString(),"--tmdb-prerequisites")
                .directory(ROOT.toFile()).redirectOutput(ProcessBuilder.Redirect.DISCARD).redirectError(ProcessBuilder.Redirect.DISCARD).start();
        if(!precheck.waitFor(10,TimeUnit.SECONDS)){precheck.destroyForcibly();throw new IllegalStateException("Pinned source check timed out");}
        if(precheck.exitValue()!=0)throw new IllegalStateException("Pinned sources/local preflight not ready");
        Path folder=ROOT.resolve(BASE);writeNew(folder.resolve("run.lock"),Map.of("maxTmdbGets",6,"startedAt",Instant.now().toString()));
        var attempts=new Attempts(folder);var report=new LinkedHashMap<String,Object>();
        report.put("status","STARTED");report.put("openAiCalls",0);report.put("databaseCalls",0);
        try{
            var p=new TmdbProperties();p.setEnabled(true);p.setReadAccessToken(System.getenv("APP_TMDB_READACCESSTOKEN"));p.validate();
            var transport=new TmdbHttpClient(p){
                @Override Search search(String query,Duration remaining){
                    attempts.before("SEARCH");var r=super.search(query,remaining);
                    if(r.status()!=Status.FOUND)throw new IllegalStateException("Public search stopped");return r;
                }
                @Override Fetch fetch(TmdbMetadata.Media media,long id,Duration remaining){
                    attempts.before(media.name()+":"+id);var r=super.fetch(media,id,remaining);
                    if(r.status()!=Status.FOUND)throw new IllegalStateException("Public detail stopped");return r;
                }
            };
            var sources=mock(TmdbSourceRepository.class);var tool=new TmdbCatalogTool(p,transport,sources);
            report.putAll(inspect(tool,transport));verifyNoInteractions(sources);report.put("status","OBSERVED_V2_PUBLIC_IDENTITIES");
        }catch(RuntimeException e){report.put("status","STOPPED_REVIEW_REQUIRED");report.put("reason","V2_PUBLIC_CHECK_FAILED_DETAILS_WITHHELD");throw new IllegalStateException("Public preflight stopped; preserve receipts");}
        finally{report.put("tmdbGets",attempts.count());report.put("maxTmdbGets",6);report.put("finishedAt",Instant.now().toString());writeNew(folder.resolve("report.json"),report);}
    }
}
