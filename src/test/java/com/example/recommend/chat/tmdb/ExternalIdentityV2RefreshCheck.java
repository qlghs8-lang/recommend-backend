package com.example.recommend.chat.tmdb;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import static org.mockito.Mockito.*;

/** Manual read-only entry; ordinary *Test never enables this method. */
@EnabledIfSystemProperty(named="external.identity.v2.refresh.run",matches="PUBLIC_READONLY_REFRESH_V1")
class ExternalIdentityV2RefreshCheck {
    static final Path ROOT=ExternalIdentityV2PreflightCheck.ROOT;
    static final String BASE="target/external-integration-v2-preflight-refresh-20261201/tmdb";
    static final class Scope {
        final ExternalIdentityV2PreflightCheck.Attempts attempts;
        final Set<String> allowed=new HashSet<>(),used=new HashSet<>();
        boolean searched,received;
        Scope(Path folder){attempts=new ExternalIdentityV2PreflightCheck.Attempts(folder);}
        synchronized void search(String query){
            if(searched||!"amazing digital circus".equals(query))throw new IllegalStateException("Fixed single search required");
            searched=true;attempts.before("SEARCH");
        }
        synchronized void found(TmdbHttpClient.Search result){
            if(!searched||received||result.status()!=TmdbHttpClient.Status.FOUND)throw new IllegalStateException("Search unavailable");
            received=true;
            for(var ref:result.references().stream().limit(2).toList()){
                if(ref.media()==null||ref.id()<1||ref.id()>Integer.MAX_VALUE)throw new IllegalStateException("Invalid public reference");
                allowed.add(ref.media().name()+":"+ref.id());
            }
            allowed.add("MOVIE:1154154");
        }
        synchronized void detail(TmdbMetadata.Media media,long id){
            String key=media+":"+id;
            if(!received||!allowed.contains(key)||!used.add(key))throw new IllegalStateException("Public detail outside fixed scope");
            attempts.before(key);
        }
    }
    @Test void refreshPublicIdentitiesOnceWithoutPaidOrDatabaseCalls()throws Exception{
        if(!Path.of("").toRealPath().equals(ROOT.toRealPath()))throw new IllegalStateException("Working checkout required");
        var process=new ProcessBuilder("python","-B",ROOT.resolve("scripts/external_integration_v2_refresh.py").toString(),"--tmdb-prerequisites")
                .directory(ROOT.toFile()).redirectOutput(ProcessBuilder.Redirect.DISCARD).redirectError(ProcessBuilder.Redirect.DISCARD).start();
        if(!process.waitFor(10,TimeUnit.SECONDS)){process.destroyForcibly();throw new IllegalStateException("Pinned check timed out");}
        if(process.exitValue()!=0)throw new IllegalStateException("Read-only approval/local preflight required");
        Path folder=ROOT.resolve(BASE);
        ExternalIdentityV2PreflightCheck.writeNew(folder.resolve("run.lock"),Map.of("maxTmdbGets",6,"startedAt",Instant.now().toString()));
        var scope=new Scope(folder);var report=new LinkedHashMap<String,Object>();
        report.put("openAiCalls",0);report.put("databaseCalls",0);
        try{
            var p=new TmdbProperties();p.setEnabled(true);p.setReadAccessToken(System.getenv("APP_TMDB_READACCESSTOKEN"));p.validate();
            var transport=new TmdbHttpClient(p){
                @Override Search search(String query,Duration remaining){
                    scope.search(query);var result=super.search(query,remaining);scope.found(result);return result;
                }
                @Override Fetch fetch(TmdbMetadata.Media media,long id,Duration remaining){
                    scope.detail(media,id);var result=super.fetch(media,id,remaining);
                    if(result.status()!=Status.FOUND)throw new IllegalStateException("Public detail unavailable");return result;
                }
            };
            var sources=mock(TmdbSourceRepository.class);var tool=new TmdbCatalogTool(p,transport,sources);
            report.putAll(ExternalIdentityV2PreflightCheck.inspect(tool,transport));verifyNoInteractions(sources);
            report.put("status","OBSERVED_V2_PUBLIC_IDENTITIES");
        }catch(RuntimeException e){
            report.put("status","STOPPED_REVIEW_REQUIRED");report.put("reason","REFRESH_PUBLIC_CHECK_FAILED_DETAILS_WITHHELD");
            throw new IllegalStateException("Public refresh stopped; preserve receipts");
        }finally{
            report.put("tmdbGets",scope.attempts.count());report.put("maxTmdbGets",6);report.put("finishedAt",Instant.now().toString());
            ExternalIdentityV2PreflightCheck.writeNew(folder.resolve("report.json"),report);
        }
    }
}
