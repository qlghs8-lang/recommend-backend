package com.example.recommend.chat.tmdb;

import com.example.recommend.chat.client.ProductionStudio;
import com.example.recommend.chat.domain.FranchiseContext;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.*;
import tools.jackson.databind.json.JsonMapper;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static org.junit.jupiter.api.Assertions.*;
import static com.example.recommend.chat.tmdb.TmdbMetadata.Media.*;
import static com.example.recommend.chat.tmdb.TmdbHttpClient.Status.*;

class TmdbHttpClientTest {
    static final JsonMapper JSON = JsonMapper.builder().build();
    HttpServer server; ExecutorService workers; TmdbHttpClient client;
    AtomicInteger calls = new AtomicInteger(); AtomicReference<String> path = new AtomicReference<>();
    AtomicReference<String> authorization = new AtomicReference<>();
    volatile String body = movie(); volatile int status = 200; volatile String contentType = "application/json";
    volatile boolean slowBody; CountDownLatch sent = new CountDownLatch(1);

    @BeforeEach void start() throws Exception {
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        workers = Executors.newCachedThreadPool(); server.setExecutor(workers);
        server.createContext("/3/", exchange -> {
            calls.incrementAndGet(); path.set(exchange.getRequestURI().toString());
            authorization.set(exchange.getRequestHeaders().getFirst("Authorization"));
            try {
                byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().set("Content-Type", contentType);
                exchange.getResponseHeaders().set("Location", "http://127.0.0.1:" + server.getAddress().getPort() + "/3/stolen");
                exchange.sendResponseHeaders(status, slowBody ? 0 : bytes.length);
                if (slowBody) { exchange.getResponseBody().write(bytes, 0, 1); exchange.getResponseBody().flush(); sent.countDown(); Thread.sleep(2000); }
                exchange.getResponseBody().write(bytes);
            } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
            catch (java.io.IOException ignored) { }
            finally { exchange.close(); }
        });
        server.start();
        var properties = new TmdbProperties(); properties.setEnabled(true);
        properties.setReadAccessToken("synthetic-tmdb-test-token"); properties.validate();
        client = new TmdbHttpClient(properties, URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/3/"));
    }
    @AfterEach void stop() { server.stop(0); workers.shutdownNow(); }

    @Test void collectionSearchAndDetailsAcceptOnlyDatedMovieMembersFromTheRequestedCollection() {
        var wait = Duration.ofSeconds(3);
        body = """
                {"results":[{"id":1241,"name":"Harry Potter Collection"},{"id":1241,"name":"Harry Potter Collection"}]}
                """;
        var search = client.searchCollections("Harry Potter", wait);
        assertEquals(FOUND, search.status());
        assertEquals(List.of(new FranchiseContext.Choice(1241, "Harry Potter Collection")), search.entries());
        assertEquals("/3/search/collection?language=en-US&page=1&query=Harry+Potter", path.get());
        body = """
                {"id":1241,"parts":[{"id":671,"title":"첫 작품","release_date":"2001-01-02","poster_path":"/one.jpg"},
                {"id":672,"title":"날짜 없음","release_date":""},
                {"id":675,"title":"날짜 필드 누락"},
                {"id":676,"title":"예정작","release_date":"2199-01-02"},
                {"id":677,"title":"잘못된 날짜","release_date":"2199-02-31"},
                {"id":673,"title":"다른 매체","release_date":"2004-01-01","media_type":"tv"},
                {"id":674,"title":"성인 작품","release_date":"2001-01-01","adult":true}]}
                """;
        var parts = client.collectionParts(1241, wait);
        assertEquals(FOUND, parts.status());
        assertEquals(List.of(671L, 676L), parts.entries().stream().map(part -> part.reference().tmdbId()).toList());
        assertEquals("/3/collection/1241?language=ko-KR", path.get());
        assertEquals(INVALID_RESPONSE, client.collectionParts(999, wait).status());
    }

    @Test void companySearchUsesEncodedNameAndRejectsUnsafeQueriesBeforeDispatch() {
        body = """
                {"results":[{"id":34,"name":"Sony Pictures"},{"id":71,"name":"Sony Pictures Animation"}]}
                """;
        var response = client.searchCompanies("Sony Pictures", Duration.ofSeconds(3));
        assertEquals(FOUND, response.status());
        assertEquals(List.of(new TmdbHttpClient.Company(34, "Sony Pictures"),
                new TmdbHttpClient.Company(71, "Sony Pictures Animation")), response.entries());
        assertEquals("/3/search/company?page=1&query=Sony+Pictures", path.get());
        assertEquals(NOT_ALLOWED, client.searchCompanies("x/?query=https://invalid.example", Duration.ofSeconds(3)).status());
        assertEquals(1, calls.get());
    }

    @Test void studioDiscoveryUsesCompanyAndAnimationFiltersAndReadsOnlyNumericProductionCredits() {
        body = """
                {"results":[{"id":7,"title":"테스트 영화","adult":false},{"id":8,"title":"성인 작품","adult":true}]}
                """;
        var disney = client.discoverStudio(ProductionStudio.DISNEY, MOVIE, true, Duration.ofSeconds(3));
        assertEquals(FOUND, disney.status());
        assertEquals(List.of(new TmdbHttpClient.Reference(MOVIE, 7, "테스트 영화")), disney.references());
        assertEquals("/3/discover/movie?language=ko-KR&include_adult=false&page=1&sort_by=popularity.desc"
                + "&with_companies=2%7C3475%7C6125&with_genres=16", path.get());
        body = """
                {"results":[{"id":7,"name":"테스트 시리즈","adult":false}]}
                """;
        var marvel = client.discoverStudio(ProductionStudio.MARVEL, TV, false, Duration.ofSeconds(3));
        assertEquals(List.of(new TmdbHttpClient.Reference(TV, 7, "테스트 시리즈")), marvel.references());
        assertTrue(path.get().startsWith("/3/discover/tv?"));
        assertTrue(path.get().endsWith("&with_companies=420"));
        body = """
                {"id":7,"title":"작품","production_companies":[{"id":420},{"id":420},{"id":"6125"}],"networks":[{"id":6125}]}
                """;
        assertEquals(Set.of(420), client.fetch(MOVIE, 7, Duration.ofSeconds(3)).metadata().productionCompanyIds());
    }

    @Test void readsMovieWithFixedLanguageCreditsAndHeaderOnlyToken() {
        var result = client.fetch(MOVIE, 7, Duration.ofSeconds(3));
        assertEquals(FOUND, result.status()); var data = result.metadata();
        assertEquals("/3/movie/7?language=ko-KR&append_to_response=credits", path.get());
        assertEquals("Bearer synthetic-tmdb-test-token", authorization.get());
        assertFalse(path.get().contains("token"));
        assertEquals("테스트 영화", data.title()); assertEquals(100, data.runtimeMinutes());
        assertEquals("참여 감독", data.directors().get(0).name());
        assertEquals("FEATURE", data.directorScope()); assertTrue(data.creditsAvailable());
        assertEquals("/poster.jpg", data.posterPath()); assertEquals("https://www.themoviedb.org/movie/7", data.sourceUrl());
        assertThrows(UnsupportedOperationException.class, () -> data.cast().clear());
        assertFalse(JSON.writeValueAsString(result).contains("synthetic-tmdb-test-token"));
        assertEquals(1, calls.get());
    }

    @Test void usesSeriesAggregateCreditsAndSeparatesCreatorsFromEpisodeDirectors() {
        body = """
                {"id":7,"name":"시리즈","original_name":"Series","first_air_date":"2020-02-01",
                 "episode_run_time":[0,45,50],"created_by":[{"id":8,"name":"기획자"}],
                 "aggregate_credits":{"cast":[{"id":1,"name":"배우","roles":[]}],
                  "crew":[{"id":2,"name":"회차 참여 감독","jobs":[{"job":"Director"}]},
                          {"id":3,"name":"제작자","jobs":[{"job":"Producer"}]}]}}
                """;
        var result = client.fetch(TV, 7, Duration.ofSeconds(3)); assertEquals(FOUND, result.status());
        assertEquals("/3/tv/7?language=ko-KR&append_to_response=aggregate_credits", path.get());
        var data = result.metadata(); assertEquals(List.of(45,50), data.episodeRuntimeMinutes());
        assertNull(data.runtimeMinutes()); assertEquals("EPISODE_PARTICIPANTS", data.directorScope());
        assertEquals("기획자", data.creators().get(0).name()); assertEquals(1, data.directors().size());
    }

    @Test void absentOptionalFieldsStayUnknownAndFailedCreditsAreNotInferred() {
        body = "{\"id\":7,\"title\":\"작품\",\"runtime\":0,\"credits\":{\"success\":false}}";
        var data = client.fetch(MOVIE,7,Duration.ofSeconds(3)).metadata();
        assertNotNull(data); assertNull(data.releaseDate()); assertNull(data.runtimeMinutes());
        assertNull(data.posterPath()); assertTrue(data.overview().isEmpty()); assertFalse(data.creditsAvailable());
        assertTrue(data.cast().isEmpty()); assertTrue(data.directors().isEmpty());
    }

    @Test void rejectsWrongIdentityTypesDuplicateKeysTrailingJsonAndUnsafePoster() {
        for (var invalid : List.of(movie().replace("\"id\":7", "\"id\":8"),
                "{\"id\":7,\"title\":\"A\",\"id\":7}", "{\"id\":7,\"title\":\"A\"} {}",
                "{\"id\":\"7\",\"title\":\"A\"}", "{\"id\":7,\"title\":12}",
                "{\"id\":7,\"title\":\"A\",\"poster_path\":\"https://evil.example/poster.jpg\"}",
                "{\"id\":7,\"title\":\"A\",\"release_date\":\"2020-01-01ignored\"}",
                "{\"id\":7,\"title\":\"A\",\"credits\":\"bad\"}")) {
            body = invalid; var result = client.fetch(MOVIE,7,Duration.ofSeconds(3));
            assertEquals(INVALID_RESPONSE,result.status(),invalid); assertNull(result.metadata());
        }
    }

    @Test void bodySizeAndContentTypeAreBoundedBeforeMetadataIsReturned() {
        body = " ".repeat(TmdbHttpClient.MAX_BYTES + 5);
        assertEquals(INVALID_RESPONSE, client.fetch(MOVIE,7,Duration.ofSeconds(3)).status());
        body = movie();
        for (var type : List.of("text/html", "application/jsonp")) {
            contentType = type;
            assertEquals(INVALID_RESPONSE, client.fetch(MOVIE,7,Duration.ofSeconds(3)).status());
        }
    }

    @Test void boundsOutputAndMarksClippedOverview() {
        body = movie().replace("줄거리", "가".repeat(2500));
        var data = client.fetch(MOVIE,7,Duration.ofSeconds(3)).metadata();
        assertEquals(2000,data.overview().length()); assertTrue(data.overviewTruncated());
    }

    @Test void redirectsErrorsAndRateLimitsDoNotTriggerApplicationRetries() {
        for (var code : new int[]{302,404,429,401,500}) {
            status = code; body = "{\"message\":\"private upstream data\"}";
            var result = client.fetch(MOVIE,7,Duration.ofSeconds(3));
            assertEquals(code==404?NOT_FOUND:code==429?BUSY:UNAVAILABLE,result.status());
            assertNull(result.metadata()); assertFalse(JSON.writeValueAsString(result).contains("private upstream"));
        }
        assertEquals(5,calls.get());
    }

    @Test void remainingTimeIncludesSlowBodyReception() throws Exception {
        assertEquals(FOUND,client.fetch(MOVIE,7,Duration.ofSeconds(3)).status()); // Warm connection.
        slowBody=true;
        var result=CompletableFuture.supplyAsync(() -> client.fetch(MOVIE,7,Duration.ofMillis(500)));
        assertTrue(sent.await(1,TimeUnit.SECONDS));
        assertEquals(TIMEOUT,result.get(1500,TimeUnit.MILLISECONDS).status());
        assertEquals(2,calls.get());
    }

    @Test void invalidExternalIdsAndExhaustedTimeNeverDispatch() {
        for (long id : new long[]{0,-1,2147483648L}) assertEquals(NOT_ALLOWED,client.fetch(MOVIE,id,Duration.ofSeconds(1)).status());
        assertEquals(TIMEOUT,client.fetch(MOVIE,7,Duration.ZERO).status());
        assertEquals(0,calls.get());
    }

    @Test void externalSearchUsesFixedPublicQueryAndFiltersPeopleAndAdultResults(){
        body="{\"results\":[{\"media_type\":\"person\",\"id\":1,\"name\":\"person\"},{\"media_type\":\"movie\",\"id\":7,\"title\":\"테스트 영화\",\"adult\":false},{\"media_type\":\"movie\",\"id\":8,\"title\":\"adult\",\"adult\":true}]}";
        var result=client.search("요리",Duration.ofSeconds(3));assertEquals(FOUND,result.status());assertEquals(1,result.references().size());assertEquals(7,result.references().get(0).id());
        assertEquals("/3/search/multi?language=ko-KR&include_adult=false&page=1&query=%EC%9A%94%EB%A6%AC",path.get());assertEquals("Bearer synthetic-tmdb-test-token",authorization.get());
        assertEquals(NOT_ALLOWED,client.search("요리&api_key=secret",Duration.ofSeconds(1)).status());assertEquals(1,calls.get());
    }
    @Test void malformedSearchResultsAndRedirectsNeverProduceCandidates(){
        for(String invalid:List.of("{}","{\"results\":{}}","{\"results\":[],\"results\":[]}","{\"results\":[]} {}")){
            body=invalid;assertEquals(INVALID_RESPONSE,client.search("요리",Duration.ofSeconds(3)).status());
        }
        status=302;assertEquals(UNAVAILABLE,client.search("요리",Duration.ofSeconds(3)).status());assertEquals(5,calls.get());
    }
    @Test void titleSearchEncodesPunctuationAndLongTitlesWithoutAddingParameters(){
        body="{\"results\":[]}";
        assertEquals(FOUND,client.search("Spider-Man: Across the Spider-Verse & 2",Duration.ofSeconds(3)).status());
        assertEquals("/3/search/multi?language=ko-KR&include_adult=false&page=1&query=Spider-Man%3A+Across+the+Spider-Verse+%26+2",path.get());assertEquals(1,calls.get());
    }
    @Test void trendingUsesOnlyEnumeratedMediaWindowAndKoreanDisplayLanguage(){
        for(var media:com.example.recommend.chat.client.ChatIntent.Media.values())for(var window:com.example.recommend.chat.client.TrendingDiscovery.Window.values()){
            String type=media==com.example.recommend.chat.client.ChatIntent.Media.TV?"tv":"movie";
            body="{\"results\":[{\"id\":7,\"media_type\":\""+type+"\",\"adult\":false,\"title\":\"영화\",\"name\":\"시리즈\"}]}";
            var result=client.trending(media,window,Duration.ofSeconds(3));assertEquals(FOUND,result.status());assertNotNull(result.fetchedAt());assertEquals(1,result.references().size());
            String segment=media==com.example.recommend.chat.client.ChatIntent.Media.ANY?"all":type;
            assertEquals("/3/trending/"+segment+"/"+window.name().toLowerCase(Locale.ROOT)+"?language=ko-KR",path.get());
        }
        assertEquals(6,calls.get());
    }
    @Test void trendingRejectsUnsafeShapeAndSkipsPeopleAdultAndDuplicateReferences(){
        var media=com.example.recommend.chat.client.ChatIntent.Media.ANY;var window=com.example.recommend.chat.client.TrendingDiscovery.Window.WEEK;
        body="{\"results\":[{\"media_type\":\"person\"},{\"media_type\":\"movie\",\"adult\":true},{\"media_type\":\"movie\",\"adult\":false,\"id\":7,\"title\":\"영화\"},{\"media_type\":\"movie\",\"adult\":false,\"id\":7,\"title\":\"영화\"}]}";
        assertEquals(1,client.trending(media,window,Duration.ofSeconds(3)).references().size());
        for(String invalid:List.of("{\"results\":[] ,\"results\":[]}","{\"results\":[]} {}","{\"results\":[{\"media_type\":\"movie\",\"id\":7,\"title\":\"영화\",\"adult\":\"false\"}]}","{\"results\":[{\"media_type\":\"movie\",\"id\":-1,\"title\":\"영화\",\"adult\":false}]}","{\"results\":[{\"media_type\":\"unknown\"}]}"," ".repeat(TmdbHttpClient.MAX_BYTES+1))){
            body=invalid;assertEquals(INVALID_RESPONSE,client.trending(media,window,Duration.ofSeconds(3)).status());
        }
    }
    @Test void trendingDoesNotFollowRedirectsRetryErrorsOrWaitBeyondRemainingTime(){
        var media=com.example.recommend.chat.client.ChatIntent.Media.MOVIE;var window=com.example.recommend.chat.client.TrendingDiscovery.Window.DAY;
        for(int code:new int[]{302,401,429,500}){status=code;assertEquals(code==429?BUSY:UNAVAILABLE,client.trending(media,window,Duration.ofSeconds(3)).status());}
        assertEquals(4,calls.get());status=200;body="{\"results\":[]}";contentType="text/html";
        assertEquals(INVALID_RESPONSE,client.trending(media,window,Duration.ofSeconds(3)).status());
        contentType="application/json";slowBody=true;
        assertEquals(TIMEOUT,client.trending(media,window,Duration.ofMillis(100)).status());
        assertEquals(TIMEOUT,client.trending(media,window,Duration.ZERO).status());assertEquals(6,calls.get());
    }
    private static String movie() { return """
            {"id":7,"title":"테스트 영화","original_title":"Example","overview":"줄거리","release_date":"2020-01-01",
             "genres":[{"id":1,"name":"드라마"}],"runtime":100,"poster_path":"/poster.jpg",
             "credits":{"cast":[{"id":1,"name":"배우"}],"crew":[{"id":2,"name":"참여 감독","job":"Director"}]}}
            """; }
}
