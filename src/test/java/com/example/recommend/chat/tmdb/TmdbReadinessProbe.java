package com.example.recommend.chat.tmdb;

import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.repository.CatalogSnapshotRepository;
import com.example.recommend.chat.service.CatalogDetailEnrichment;
import com.example.recommend.domain.Content;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import java.time.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;

/** Test-source-only diagnostic: replay two public snapshots in isolated H2, never boot the app. */
final class TmdbReadinessProbe {
    record Work(long content_id, String media, long tmdb_id, String title, String overview, String genres,
                String release_date, Integer runtime_minutes, Integer episode_runtime_minutes) {
        Content content() {
            return Content.builder().id(content_id).type(media).title(title).overview(overview).genres(genres)
                    .releaseDate(LocalDate.parse(release_date)).runtimeMinutes(runtime_minutes)
                    .episodeRuntimeMinutes(episode_runtime_minutes).build();
        }
    }

    static Map<String,Object> check(List<Work> works, TmdbProperties properties, TmdbHttpClient transport) {
        validate(works); properties.validate();
        var observations = new ArrayList<Map<String,Object>>();
        var report = new LinkedHashMap<String,Object>();
        report.put("status", "FAIL"); report.put("scope", "isolated public snapshot replay; not running chat/production DB/JWT");
        report.put("cases", observations); report.put("maxRemoteCalls", 2);
        var calls = new AtomicInteger();
        var client = new TmdbHttpClient(new TmdbProperties()) {
            @Override Fetch fetch(TmdbMetadata.Media media, long id, Duration remaining) {
                if (calls.incrementAndGet() > 2) throw new IllegalStateException("Probe call limit exceeded");
                return transport.fetch(media, id, remaining);
            }
        };
        var source = new DriverManagerDataSource("jdbc:h2:mem:tmdb_readiness_"+UUID.randomUUID()+";DB_CLOSE_DELAY=-1", "sa", "");
        var jdbc = new JdbcTemplate(source);
        try {
            jdbc.execute("create table contents(id bigint primary key,type varchar(10),title varchar(255),release_date date)");
            jdbc.execute("create table catalog_import_sources(content_id bigint unique,media_type varchar(10),tmdb_id bigint,primary key(media_type,tmdb_id))");
            var catalog = new LinkedHashMap<Long,Content>();
            for (var work : works) {
                catalog.put(work.content_id(), work.content());
                jdbc.update("insert into contents values(?,?,?,?)", work.content_id(),work.media(),work.title(),work.release_date());
                jdbc.update("insert into catalog_import_sources values(?,?,?)",work.content_id(),work.media(),work.tmdb_id());
            }
            CatalogSnapshotRepository snapshots = ids -> ids.stream().map(catalog::get).filter(Objects::nonNull).toList();
            var tool = new TmdbCatalogTool(properties, client, new TmdbSourceRepository(source));
            var enrichment = new CatalogDetailEnrichment(properties, tool, snapshots);
            var supplements = new ArrayList<CatalogDetailEnrichment.Supplement>();
            for (var work : works) {
                var budget = budget(); var row = new LinkedHashMap<String,Object>(); observations.add(row);
                row.put("contentId",work.content_id()); row.put("media",work.media()); row.put("tmdbId",work.tmdb_id());
                var fetched = tool.session(List.of(work.content_id()),budget).getMetadata(work.content_id());
                row.put("fetchStatus",fetched.status().name());
                if (fetched.status()!=TmdbHttpClient.Status.FOUND) { row.put("status","FETCH_FAILED"); break; }
                var base = new ChatResponse("공개 카탈로그 진단: "+work.title(), new ChatResponse.Usage(0,0,0), true,List.of(work.content_id()));
                var one = enrichment.supplement(base,"감독과 배우 정보",budget);
                row.put("identityMatched",one.metadata()!=null);
                if (one.metadata()==null) { row.put("status","IDENTITY_NOT_CONFIRMED"); continue; }
                enrichment.verify(one,budget); supplements.add(one);
                var cached = tool.session(List.of(work.content_id()),budget).getMetadata(work.content_id());
                var two = enrichment.supplement(base,"감독과 배우 정보",budget);
                enrichment.verify(two,budget);
                boolean cacheOk = cached.cacheHit() && one.answer().message().equals(two.answer().message());
                boolean grounded = !one.answer().catalogGrounded() && one.answer().contentIds().equals(List.of(work.content_id()));
                String url = "https://www.themoviedb.org/"+(work.media().equals("MOVIE")?"movie/":"tv/")+work.tmdb_id();
                boolean sourced = one.answer().message().contains(url) && one.answer().message().contains("KST");
                row.put("cacheAndRepeatStable",cacheOk); row.put("source",url);
                row.put("fetchedAt",one.metadata().fetchedAt().toString());row.put("castCount",one.metadata().cast().size());
                row.put("directorCount",one.metadata().directors().size());row.put("creatorCount",one.metadata().creators().size());
                row.put("detailPreview",one.answer().message());
                row.put("status",cacheOk && grounded && sourced ? "PASS" : "CHECK_FAILED");
            }
            for (var supplement : supplements) enrichment.verify(supplement,budget());
            if (observations.size()==2 && observations.stream().allMatch(row -> "PASS".equals(row.get("status"))) && calls.get()==2)
                report.put("status","PASS");
        } catch (RuntimeException error) {
            report.put("status","NOT_COMPLETED");report.put("error","Probe stopped; internal details withheld");
        } finally {
            jdbc.execute("SHUTDOWN"); report.put("remoteCalls",calls.get());
        }
        return report;
    }

    static void validate(List<Work> works) {
        if (works==null || works.size()!=2 || !Set.of("MOVIE","TV").equals(new HashSet<>(works.stream().map(Work::media).toList()))
                || works.get(0).content_id()==works.get(1).content_id()) throw new IllegalArgumentException("Invalid public probe scope");
        for (var work : works) {
            if(work.content_id()<1 || work.tmdb_id()<1 || work.tmdb_id()>Integer.MAX_VALUE || work.title()==null
                    || work.title().isBlank() || work.title().length()>255 || (work.overview()!=null && work.overview().length()>2000)
                    || (work.genres()!=null && work.genres().length()>200)) throw new IllegalArgumentException("Invalid public probe work");
            LocalDate.parse(work.release_date());
        }
    }
    private static TurnBudget budget() { return new TurnBudget(new AiProperties()); }
}
