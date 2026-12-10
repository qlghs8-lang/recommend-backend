package com.example.recommend.chat.tmdb;

import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.service.ExternalDiscoveryEnrichment;
import com.example.recommend.chat.client.ChatIntent;
import com.example.recommend.chat.dto.ChatResponse;
import org.junit.jupiter.api.Test;
import tools.jackson.databind.json.JsonMapper;
import java.nio.file.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.junit.jupiter.api.Assumptions.*;
import static org.mockito.Mockito.*;

/** Explicit manual fixed-public-title check, never ordinary *Test execution. No OpenAI or database. */
class TmdbTitleReadinessCheck {
    @Test void reportedPublicTitleThroughRealSearchAndMatching()throws Exception{
        assumeTrue("true".equals(System.getenv("RUN_TMDB_TITLE_READINESS")));
        var p=new TmdbProperties();p.setEnabled(true);p.setReadAccessToken(System.getenv("APP_TMDB_READACCESSTOKEN"));p.validate();
        var out=Path.of("target/title-lookup-20261201/live");Files.createDirectories(out);
        Files.writeString(out.resolve("run.lock"),"one fixed public title / max3 TMDB GET / no retry / no OpenAI or DB",StandardOpenOption.CREATE_NEW);
        var sources=mock(TmdbSourceRepository.class);var tool=new TmdbCatalogTool(p,new TmdbHttpClient(p),sources);
        var service=new ExternalDiscoveryEnrichment(tool);
        var intent=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"amazing digital circus",null,null);
        var result=service.lookupTitle(new ChatResponse("catalog fixture miss",null,false),intent,"amazing digital circus라는 애니메이션 알아?",new TurnBudget(new AiProperties()));
        verifyNoInteractions(sources);
        var rows=result.externalReferences().stream().map(r->Map.of("title",r.title(),"media",r.media().name(),"releaseDate",r.releaseDate().toString(),"sourceUrl",r.sourceUrl())).toList();
        JsonMapper.builder().build().writerWithDefaultPrettyPrinter().writeValue(out.resolve("report.json").toFile(),Map.of("status",rows.isEmpty()?"NO_VERIFIED_MATCH":"VERIFIED_MATCH","works",rows,"message",result.message(),"maxTmdbGets",3,"openAiCalls",0,"databaseCalls",0,"classification","scripted literal locator, not live model"));
        assertFalse(rows.isEmpty(),"No verified title; preserve report and do not retry automatically");assertTrue(result.contentIds().isEmpty());
    }
}
