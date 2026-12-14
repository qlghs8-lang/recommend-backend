package com.example.recommend.chat.tmdb;

import tools.jackson.core.StreamReadFeature;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;
import java.io.ByteArrayOutputStream;
import java.net.*;
import java.net.http.*;
import java.nio.ByteBuffer;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.Flow;

public class TmdbHttpClient {
    static final int MAX_BYTES = 512 * 1024;
    private static final JsonMapper JSON = JsonMapper.builder().enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).build();
    private final TmdbProperties properties;
    private final URI base;
    private final HttpClient http;
    public enum Status { FOUND, DISABLED, NO_MAPPING, NOT_ALLOWED, NOT_FOUND, BUSY, TIMEOUT, UNAVAILABLE, INVALID_RESPONSE, CHANGED, LIMIT_REACHED }
    public record Fetch(Status status, TmdbMetadata metadata) { }
    public record Reference(TmdbMetadata.Media media,long id,String title) { }
    public record Search(Status status,List<Reference> references) { public Search{references=List.copyOf(references);} }
    public record Trends(Status status,List<Reference> references,Instant fetchedAt) {
        public Trends{references=List.copyOf(references);}
    }

    public TmdbHttpClient(TmdbProperties properties) { this(properties, URI.create("https://api.themoviedb.org/3/")); }
    // Package-private base substitution for local provider tests, never a configuration or model field.
    TmdbHttpClient(TmdbProperties properties, URI base) {
        this.properties = properties; this.base = base;
        http = properties.isEnabled() ? HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(properties.getTimeoutSeconds()))
                .followRedirects(HttpClient.Redirect.NEVER).proxy(new ProxySelector() {
                    @Override public List<Proxy> select(URI uri) { return List.of(Proxy.NO_PROXY); }
                    @Override public void connectFailed(URI uri, SocketAddress address, java.io.IOException error) { }
                }).build() : null;
    }

    Fetch fetch(TmdbMetadata.Media media, long tmdbId, Duration remaining) {
        if (!properties.isEnabled() || http == null) return new Fetch(Status.DISABLED, null);
        if (media == null || tmdbId < 1 || tmdbId > Integer.MAX_VALUE) return new Fetch(Status.NOT_ALLOWED, null);
        long started = System.nanoTime();
        long nanos = Math.min(remaining.toNanos(), Duration.ofSeconds(properties.getTimeoutSeconds()).toNanos());
        if (nanos <= 0) return new Fetch(Status.TIMEOUT, null);
        String path = media == TmdbMetadata.Media.MOVIE ? "movie/" : "tv/";
        String append = media == TmdbMetadata.Media.MOVIE ? "credits" : "aggregate_credits";
        CompletableFuture<HttpResponse<byte[]>> future = null;
        try {
            var request = HttpRequest.newBuilder(base.resolve(path + tmdbId + "?language=ko-KR&append_to_response=" + append))
                    .header("Authorization", "Bearer " + properties.getReadAccessToken()).header("Accept", "application/json")
                    .header("User-Agent", "Recommend-Metadata/1.0").timeout(Duration.ofNanos(nanos)).GET().build();
            future = http.sendAsync(request, info -> new LimitedBody());
            long wait = nanos - (System.nanoTime() - started);
            if (wait <= 0) throw new TimeoutException();
            var response = future.get(wait, TimeUnit.NANOSECONDS);
            if (System.nanoTime() - started >= nanos) return new Fetch(Status.TIMEOUT, null);
            if (response.statusCode() == 404) return new Fetch(Status.NOT_FOUND, null);
            if (response.statusCode() == 429) return new Fetch(Status.BUSY, null);
            if (response.statusCode() != 200) return new Fetch(Status.UNAVAILABLE, null);
            if (!response.headers().firstValue("Content-Type").orElse("").split(";", 2)[0].strip().equalsIgnoreCase("application/json"))
                return new Fetch(Status.INVALID_RESPONSE, null);
            var data = parse(response.body(), media, tmdbId);
            if (System.nanoTime() - started >= nanos) return new Fetch(Status.TIMEOUT, null);
            return new Fetch(Status.FOUND, data);
        } catch (TimeoutException e) {
            if (future != null) future.cancel(true);
            return new Fetch(Status.TIMEOUT, null);
        } catch (InterruptedException e) {
            if (future != null) future.cancel(true);
            Thread.currentThread().interrupt(); return new Fetch(Status.UNAVAILABLE, null);
        } catch (ExecutionException e) {
            Throwable cause = e;
            for (int depth = 0; cause != null && depth < 10; depth++, cause = cause.getCause()) {
                if (cause instanceof HttpTimeoutException) return new Fetch(Status.TIMEOUT, null);
                if (cause instanceof BodyLimitException) return new Fetch(Status.INVALID_RESPONSE, null);
            }
            return new Fetch(Status.UNAVAILABLE, null);
        } catch (RuntimeException e) {
            return new Fetch(Status.INVALID_RESPONSE, null);
        }
    }

    Search search(String query,Duration remaining){
        if(!properties.isEnabled()||http==null)return new Search(Status.DISABLED,List.of());
        if(!TmdbTitleQuery.permits(query))return new Search(Status.NOT_ALLOWED,List.of());
        long started=System.nanoTime();long nanos=Math.min(remaining.toNanos(),Duration.ofSeconds(properties.getTimeoutSeconds()).toNanos());
        if(nanos<=0)return new Search(Status.TIMEOUT,List.of());CompletableFuture<HttpResponse<byte[]>> future=null;
        try{
            URI uri=base.resolve("search/multi?language=ko-KR&include_adult=false&page=1&query="+URLEncoder.encode(query,java.nio.charset.StandardCharsets.UTF_8));
            var request=HttpRequest.newBuilder(uri).header("Authorization","Bearer "+properties.getReadAccessToken()).header("Accept","application/json").timeout(Duration.ofNanos(nanos)).GET().build();
            future=http.sendAsync(request,info->new LimitedBody());long wait=nanos-(System.nanoTime()-started);if(wait<=0)throw new TimeoutException();var response=future.get(wait,TimeUnit.NANOSECONDS);
            if(response.statusCode()==429)return new Search(Status.BUSY,List.of());
            if(response.statusCode()!=200)return new Search(Status.UNAVAILABLE,List.of());
            if(!response.headers().firstValue("Content-Type").orElse("").split(";",2)[0].strip().equalsIgnoreCase("application/json"))return new Search(Status.INVALID_RESPONSE,List.of());
            var root=JSON.readTree(response.body());if(!root.isObject()||!root.path("results").isArray())return new Search(Status.INVALID_RESPONSE,List.of());var references=new ArrayList<Reference>();
            for(var item:array(root.get("results"),20)){
                String type=text(item,"media_type",20);if(!Set.of("movie","tv").contains(type)||item.path("adult").asBoolean())continue;
                long id=number(item.get("id"));if(id<1||id>Integer.MAX_VALUE)continue;
                String title=text(item,type.equals("movie")?"title":"name",200);if(title.isBlank())continue;
                references.add(new Reference(type.equals("movie")?TmdbMetadata.Media.MOVIE:TmdbMetadata.Media.TV,id,title));
            }
            if(System.nanoTime()-started>=nanos)return new Search(Status.TIMEOUT,List.of());return new Search(Status.FOUND,references);
        }catch(TimeoutException e){return new Search(Status.TIMEOUT,List.of());}
        catch(InterruptedException e){Thread.currentThread().interrupt();return new Search(Status.UNAVAILABLE,List.of());}
        catch(Exception e){return new Search(Status.INVALID_RESPONSE,List.of());}
        finally{if(future!=null&&!future.isDone())future.cancel(true);}
    }
    Trends trending(com.example.recommend.chat.client.ChatIntent.Media media,
            com.example.recommend.chat.client.TrendingDiscovery.Window window,Duration remaining){
        if(!properties.isEnabled()||http==null)return new Trends(Status.DISABLED,List.of(),null);
        if(media==null||window==null)return new Trends(Status.NOT_ALLOWED,List.of(),null);
        long started=System.nanoTime();long nanos=Math.min(remaining.toNanos(),Duration.ofSeconds(properties.getTimeoutSeconds()).toNanos());
        if(nanos<=0)return new Trends(Status.TIMEOUT,List.of(),null);
        CompletableFuture<HttpResponse<byte[]>> future=null;
        try{
            String kind=switch(media){case ANY->"all";case MOVIE->"movie";case TV->"tv";};
            var request=HttpRequest.newBuilder(base.resolve("trending/"+kind+"/"+window.name().toLowerCase(Locale.ROOT)+"?language=ko-KR"))
                    .header("Authorization","Bearer "+properties.getReadAccessToken()).header("Accept","application/json")
                    .timeout(Duration.ofNanos(nanos)).GET().build();
            future=http.sendAsync(request,info->new LimitedBody());long wait=nanos-(System.nanoTime()-started);if(wait<=0)throw new TimeoutException();
            var response=future.get(wait,TimeUnit.NANOSECONDS);
            if(response.statusCode()==429)return new Trends(Status.BUSY,List.of(),null);
            if(response.statusCode()!=200)return new Trends(Status.UNAVAILABLE,List.of(),null);
            if(!response.headers().firstValue("Content-Type").orElse("").split(";",2)[0].strip().equalsIgnoreCase("application/json"))return new Trends(Status.INVALID_RESPONSE,List.of(),null);
            var root=JSON.readTree(response.body());
            if(!root.isObject()||!root.path("results").isArray())throw new IllegalArgumentException();
            var references=new LinkedHashMap<String,Reference>();
            for(var item:array(root.get("results"),20)){
                if(!item.isObject())throw new IllegalArgumentException();
                String type=text(item,"media_type",20);
                if(type.equals("person"))continue;
                if(type.isBlank()&&media!=com.example.recommend.chat.client.ChatIntent.Media.ANY)type=kind;
                if(!Set.of("movie","tv").contains(type)||!kind.equals("all")&&!kind.equals(type))throw new IllegalArgumentException();
                if(!item.path("adult").isBoolean())throw new IllegalArgumentException();
                if(item.get("adult").asBoolean())continue;
                long id=number(item.get("id"));if(id<1||id>Integer.MAX_VALUE)throw new IllegalArgumentException();
                String title=checkedText(item,type.equals("movie")?"title":"name",200);if(title.isBlank())throw new IllegalArgumentException();
                var reference=new Reference(type.equals("movie")?TmdbMetadata.Media.MOVIE:TmdbMetadata.Media.TV,id,title);
                String key=type+":"+id;
                if(references.containsKey(key)&&!references.get(key).equals(reference))throw new IllegalArgumentException();
                references.putIfAbsent(key,reference);
            }
            if(System.nanoTime()-started>=nanos)return new Trends(Status.TIMEOUT,List.of(),null);
            return new Trends(Status.FOUND,new ArrayList<>(references.values()),Instant.now());
        }catch(TimeoutException e){return new Trends(Status.TIMEOUT,List.of(),null);}
        catch(InterruptedException e){Thread.currentThread().interrupt();return new Trends(Status.UNAVAILABLE,List.of(),null);}
        catch(Exception e){
            for(Throwable cause=e;cause!=null;cause=cause.getCause())if(cause instanceof HttpTimeoutException)return new Trends(Status.TIMEOUT,List.of(),null);
            return new Trends(Status.INVALID_RESPONSE,List.of(),null);
        }finally{if(future!=null&&!future.isDone())future.cancel(true);}
    }
    private static final class BodyLimitException extends RuntimeException { }

    /** Limit bytes during receipt, not after constructing an unbounded byte array. */
    private static final class LimitedBody implements HttpResponse.BodySubscriber<byte[]> {
        final CompletableFuture<byte[]> body = new CompletableFuture<>();
        final ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        Flow.Subscription subscription;
        public CompletionStage<byte[]> getBody() { return body; }
        public void onSubscribe(Flow.Subscription value) { subscription = value; value.request(1); }
        public void onNext(List<ByteBuffer> buffers) {
            for (var buffer : buffers) {
                if (buffer.remaining() > MAX_BYTES - bytes.size()) {
                    subscription.cancel(); body.completeExceptionally(new BodyLimitException()); return;
                }
                byte[] chunk = new byte[buffer.remaining()]; buffer.get(chunk); bytes.writeBytes(chunk);
            }
            subscription.request(1);
        }
        public void onError(Throwable error) { body.completeExceptionally(error); }
        public void onComplete() { body.complete(bytes.toByteArray()); }
    }

    private static TmdbMetadata parse(byte[] bytes, TmdbMetadata.Media media, long expectedId) {
        var root = JSON.readTree(bytes);
        if (!root.isObject() || number(root.get("id")) != expectedId) throw new IllegalArgumentException();
        boolean movie = media == TmdbMetadata.Media.MOVIE;
        String title = text(root, movie ? "title" : "name", 200);
        if (title.isBlank()) throw new IllegalArgumentException();
        String rawOverview = text(root, "overview", MAX_BYTES);
        var genres = new ArrayList<String>();
        for (var genre : array(root.get("genres"), 100)) {
            if (genres.size() >= 20) break;
            if (number(genre.get("id")) < 1) throw new IllegalArgumentException();
            String name = text(genre, "name", 80); if (name.isBlank()) throw new IllegalArgumentException(); genres.add(name);
        }
        String date = checkedText(root, movie ? "release_date" : "first_air_date", 10);
        String poster = checkedText(root, "poster_path", 200);
        if (!poster.isEmpty() && !poster.matches("/[A-Za-z0-9_-]+\\.(jpg|png|webp)")) throw new IllegalArgumentException();
        var episodes = new ArrayList<Integer>();
        if (!movie) for (var n : array(root.get("episode_run_time"), 100)) {
            Integer value = duration(n); if (value != null && !episodes.contains(value) && episodes.size() < 10) episodes.add(value);
        }
        var credits = root.get(movie ? "credits" : "aggregate_credits");
        if (credits != null && !credits.isNull() && !credits.isObject()) throw new IllegalArgumentException();
        boolean available = credits != null && credits.isObject() && credits.has("cast") && credits.has("crew")
                && !credits.has("success");
        var cast = new ArrayList<TmdbMetadata.Person>(); var directors = new ArrayList<TmdbMetadata.Person>();
        if (available) {
            for (var person : array(credits.get("cast"), 5000)) addPerson(cast, person, 10);
            for (var person : array(credits.get("crew"), 5000)) {
                boolean director = movie ? text(person, "job", 80).equals("Director")
                        : array(person.get("jobs"), 100).stream().anyMatch(j -> text(j, "job", 80).equals("Director"));
                if (director) addPerson(directors, person, 5);
            }
        }
        var creators = new ArrayList<TmdbMetadata.Person>();
        if (!movie) for (var person : array(root.get("created_by"), 100)) addPerson(creators, person, 5);
        return new TmdbMetadata(media, expectedId, title, text(root, movie ? "original_title" : "original_name", 200),
                clip(rawOverview, 2000), rawOverview.length() > 2000, date.isBlank() ? null : LocalDate.parse(date), genres,
                movie ? duration(root.get("runtime")) : null, episodes, poster.isEmpty() ? null : poster, cast, directors,
                creators, available, movie ? "FEATURE" : "EPISODE_PARTICIPANTS", "https://www.themoviedb.org/"
                        + (movie ? "movie/" : "tv/") + expectedId, "ko-KR", Instant.now());
    }

    private static void addPerson(List<TmdbMetadata.Person> people, JsonNode node, int max) {
        if (people.size() >= max) return;
        long id = number(node.get("id")); String name = text(node, "name", 120);
        if (id < 1 || name.isBlank()) throw new IllegalArgumentException();
        if (people.stream().noneMatch(p -> p.id() == id)) people.add(new TmdbMetadata.Person(id, name));
    }
    private static List<JsonNode> array(JsonNode value, int max) {
        if (value == null || value.isNull()) return List.of();
        if (!value.isArray() || value.size() > max) throw new IllegalArgumentException();
        var result = new ArrayList<JsonNode>(); value.forEach(result::add); return result;
    }
    private static long number(JsonNode value) {
        if (value == null || !value.isIntegralNumber() || !value.canConvertToLong()) throw new IllegalArgumentException();
        return value.asLong();
    }
    private static Integer duration(JsonNode value) {
        if (value == null || value.isNull()) return null;
        long minutes = number(value); return minutes > 0 && minutes <= 1440 ? (int) minutes : null;
    }
    private static String text(JsonNode node, String field, int limit) {
        var value = node.get(field);
        if (value == null || value.isNull()) return "";
        if (!value.isString()) throw new IllegalArgumentException();
        return clip(value.asString(), limit);
    }
    private static String checkedText(JsonNode node, String field, int limit) {
        String value = text(node, field, MAX_BYTES);
        if (value.length() > limit) throw new IllegalArgumentException();
        return value;
    }
    private static String clip(String value, int limit) {
        int end = Math.min(limit, value.length());
        if (end > 0 && end < value.length() && Character.isHighSurrogate(value.charAt(end - 1))) end--;
        return value.substring(0, end);
    }
}
