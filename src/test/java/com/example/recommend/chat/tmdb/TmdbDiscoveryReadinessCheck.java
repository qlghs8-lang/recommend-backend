package com.example.recommend.chat.tmdb;
import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.config.AiProperties;
import org.junit.jupiter.api.Test;
import tools.jackson.databind.json.JsonMapper;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.junit.jupiter.api.Assumptions.*;
import static org.mockito.Mockito.*;

/** Explicit manual check, excluded from ordinary *Test runs; fixed public query, at most three TMDB GETs. */
class TmdbDiscoveryReadinessCheck {
    @Test void fixedPublicTitleSearchOnly()throws Exception{
        assumeTrue("true".equals(System.getenv("RUN_TMDB_DISCOVERY_READINESS")));
        var properties=new TmdbProperties();properties.setEnabled(true);properties.setReadAccessToken(System.getenv("APP_TMDB_READACCESSTOKEN"));properties.validate();
        var output=Path.of("target/quality-closeout-20261201/tmdb-discovery");Files.createDirectories(output);Files.writeString(output.resolve("run.lock"),"fixed-public-query/max3-TMDB-GET/no-OpenAI/no-retry",StandardOpenOption.CREATE_NEW);
        var sources=mock(TmdbSourceRepository.class);var tool=new TmdbCatalogTool(properties,new TmdbHttpClient(properties),sources);
        var found=tool.discover("요리",new TurnBudget(new AiProperties()),Duration.ofSeconds(5));verifyNoInteractions(sources);
        var rows=found.stream().map(m->Map.of("title",m.title(),"media",m.media().name(),"releaseDate",m.releaseDate().toString(),"sourceUrl",m.sourceUrl())).toList();
        JsonMapper.builder().build().writerWithDefaultPrettyPrinter().writeValue(output.resolve("report.json").toFile(),Map.of("status",found.isEmpty()?"NO_CHECKED_HINTS":"CHECKED_HINTS","query","요리","maxTmdbGets",3,"openAiCalls",0,"databaseCalls",0,"internalContentIds",List.of(),"works",rows,"actualBilling","NO_OPENAI_CALLS"));
        assertFalse(found.isEmpty(),"No independently fetched matching public hints; keep report rather than retry");
    }
}
