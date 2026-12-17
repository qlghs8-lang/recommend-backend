package com.example.recommend.chat.tmdb;

import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.client.ChatIntent;
import com.example.recommend.chat.client.ProductionStudio;
import com.example.recommend.chat.client.TrendingDiscovery;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.domain.FranchiseContext;
import com.example.recommend.chat.service.ChatException;
import org.springframework.dao.DataAccessException;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.Semaphore;
import java.util.function.LongSupplier;
import com.example.recommend.chat.service.ChatDiagnostics;
import static com.example.recommend.chat.tmdb.TmdbHttpClient.Status;

/** Internal read-only tool, not an endpoint. Caller must supply server-validated, public eligible IDs. */
public class TmdbCatalogTool {
    public record Result(Status status, long contentId, TmdbMetadata metadata, boolean cacheHit) { }
    public record ExternalResult(Status status,TmdbMetadata metadata,boolean cacheHit) { }
    public record TitleSearch(Status status,List<TmdbMetadata> candidates) {
        public TitleSearch { candidates=List.copyOf(candidates); }
    }
    public record StudioSearch(Status status, Map<Integer, String> companies, List<TmdbMetadata> candidates) {
        public StudioSearch { companies = Map.copyOf(companies); candidates = List.copyOf(candidates); }
        private StudioSearch(Status status) { this(status, Map.of(), List.of()); }
    }
    private record Key(TmdbMetadata.Media media, long id) { }
    private record Cached(TmdbMetadata data, long storedAt) { }
    public record TrendingResult(Status status,List<TmdbMetadata> candidates,java.time.Instant fetchedAt,boolean cacheHit){
        public TrendingResult{candidates=List.copyOf(candidates);}
    }
    private record TrendKey(ChatIntent.Media media,TrendingDiscovery.Window window){}
    private record CachedTrend(TmdbHttpClient.Trends data,long storedAt){}
    private final Map<TrendKey,CachedTrend> trends=new HashMap<>(); // Exactly six possible keys.
    private final TmdbProperties properties;
    private final TmdbHttpClient client;
    private final TmdbSourceRepository sources;
    private final Semaphore concurrent;
    private final LongSupplier clock;
    private final LinkedHashMap<Key, Cached> cache = new LinkedHashMap<>(16, .75f, true);
    private long window;
    private int requests;

    public TmdbCatalogTool(TmdbProperties properties, TmdbHttpClient client, TmdbSourceRepository sources) {
        this(properties, client, sources, System::nanoTime);
    }
    TmdbCatalogTool(TmdbProperties properties, TmdbHttpClient client, TmdbSourceRepository sources, LongSupplier clock) {
        this.properties = properties; this.client = client; this.sources = sources; this.clock = clock;
        concurrent = new Semaphore(properties.getMaxConcurrent()); window = clock.getAsLong();
    }

    public Session session(Collection<Long> eligibleIds, TurnBudget budget) {
        if (eligibleIds == null || eligibleIds.size() > 12 || eligibleIds.stream().anyMatch(id -> id == null || id < 1))
            throw new IllegalArgumentException("Invalid TMDB tool scope");
        return new Session(Set.copyOf(eligibleIds), Objects.requireNonNull(budget));
    }
    /** Only caller-owned persisted external identities may reach this path; not a model/public ID lookup tool. */
    public ExternalResult getExternal(ExternalWorkReference reference,TurnBudget budget,Duration completionReserve){
        var result = ChatDiagnostics.span(ChatDiagnostics.Stage.TMDB, () -> getExternalObserved(reference,budget,completionReserve));
        ChatDiagnostics.tmdb(ChatDiagnostics.Tool.TMDB_EXTERNAL, result.status(), result.cacheHit());
        return result;
    }
    private ExternalResult getExternalObserved(ExternalWorkReference reference,TurnBudget budget,Duration completionReserve){
        if(reference==null||completionReserve==null||completionReserve.isNegative()||completionReserve.compareTo(Duration.ofSeconds(10))>0)throw new IllegalArgumentException("Invalid external metadata scope");
        if(!properties.isEnabled())return new ExternalResult(Status.DISABLED,null,false);
        try{
            if(budget.remainingTime().compareTo(completionReserve)<=0)return new ExternalResult(Status.TIMEOUT,null,false);
            var key=new Key(reference.media(),reference.tmdbId());var data=cached(key);boolean hit=data!=null;
            if(!hit){
                if(!concurrent.tryAcquire())return new ExternalResult(Status.BUSY,null,false);
                try{
                    budget.claimTmdbRequest(reference.key());if(!reserve())return new ExternalResult(Status.BUSY,null,false);
                    var wait=budget.remainingTime().minus(completionReserve);if(wait.isNegative()||wait.isZero())return new ExternalResult(Status.TIMEOUT,null,false);
                    var fetched=client.fetch(reference.media(),reference.tmdbId(),wait);budget.remainingTime();
                    if(fetched.status()!=Status.FOUND)return new ExternalResult(fetched.status(),null,false);data=fetched.metadata();
                }finally{concurrent.release();}
            }
            if(!reference.matches(data)||data.fetchedAt()==null)return new ExternalResult(Status.CHANGED,null,hit);
            if(!hit)put(key,data);return new ExternalResult(Status.FOUND,data,hit);
        }catch(ChatException e){return new ExternalResult(e.status()==504?Status.TIMEOUT:Status.LIMIT_REACHED,null,false);}
    }
    /** Pin the same cached snapshot after web work. No refresh, mapping query or remote request. */
    public boolean isExternalCurrent(ExternalWorkReference reference,TmdbMetadata snapshot,TurnBudget budget){
        budget.remainingTime();
        return properties.isEnabled()&&reference!=null&&reference.matches(snapshot)&&snapshot.fetchedAt()!=null
                &&snapshot.equals(cached(new Key(reference.media(),reference.tmdbId())));
    }
    /** External title-search hints only: no internal Content IDs, DB insertion or recommendation certification. */
    public List<TmdbMetadata> discover(String publicTerm,TurnBudget budget,Duration reserve){
        return ChatDiagnostics.span(ChatDiagnostics.Stage.TMDB, () -> discoverObserved(publicTerm,budget,reserve));
    }
    private List<TmdbMetadata> discoverObserved(String publicTerm,TurnBudget budget,Duration reserve){
        if(!properties.isEnabled()||publicTerm==null||!publicTerm.matches("[\\p{L}\\p{Zs}]{2,30}")){
            ChatDiagnostics.tmdb(ChatDiagnostics.Tool.TMDB_DISCOVERY,properties.isEnabled()?Status.NOT_ALLOWED:Status.DISABLED,null);
            return List.of();
        }
        var result=searchExternal(wait -> client.search(publicTerm, wait),budget,reserve);
        ChatDiagnostics.tmdb(ChatDiagnostics.Tool.TMDB_DISCOVERY,result.status(),null);
        return result.candidates();
    }
    /** Caller verifies that this public title appears in the current question. Same three-request budget. */
    public TitleSearch findTitle(String publicTitle,TurnBudget budget,Duration reserve){
        var result = ChatDiagnostics.span(ChatDiagnostics.Stage.TMDB, () -> findTitleObserved(publicTitle,budget,reserve));
        ChatDiagnostics.tmdb(ChatDiagnostics.Tool.TMDB_TITLE, result.status(), null);
        return result;
    }
    private TitleSearch findTitleObserved(String publicTitle,TurnBudget budget,Duration reserve){
        if(!TmdbTitleQuery.permits(publicTitle))return new TitleSearch(Status.NOT_ALLOWED,List.of());
        return searchExternal(wait -> client.search(publicTitle, wait),budget,reserve);
    }
    public TitleSearch discoverStudio(ProductionStudio studio, TmdbMetadata.Media media, boolean animation,
            TurnBudget budget, Duration reserve) {
        Objects.requireNonNull(studio);
        Objects.requireNonNull(media);
        var result = ChatDiagnostics.span(ChatDiagnostics.Stage.TMDB, () -> searchExternal(
                wait -> client.discoverStudio(studio, media, animation, wait), budget, reserve));
        ChatDiagnostics.tmdb(ChatDiagnostics.Tool.TMDB_DISCOVERY, result.status(), null);
        return result;
    }

    public TmdbHttpClient.SearchResults<FranchiseContext.Choice> searchCollections(String name, TurnBudget budget, Duration reserve) {
        return collectionRead(budget, reserve, budget::claimTmdbSearch, remaining -> client.searchCollections(name, remaining));
    }

    public TmdbHttpClient.SearchResults<TmdbHttpClient.CollectionPart> collectionParts(FranchiseContext.Choice choice,
            TurnBudget budget, Duration reserve) {
        return collectionRead(budget, reserve, budget::claimTmdbCollection, remaining -> client.collectionParts(choice.id(), remaining));
    }

    private <T> TmdbHttpClient.SearchResults<T> collectionRead(TurnBudget budget, Duration reserve, Runnable claim,
            java.util.function.Function<Duration, TmdbHttpClient.SearchResults<T>> read) {
        validateSearchReserve(reserve);
        var result = ChatDiagnostics.span(ChatDiagnostics.Stage.TMDB, () -> {
            if (!properties.isEnabled()) return new TmdbHttpClient.SearchResults<T>(Status.DISABLED, List.of());
            if (!concurrent.tryAcquire()) return new TmdbHttpClient.SearchResults<T>(Status.BUSY, List.of());
            try {
                var remaining = budget.remainingTime().minus(reserve);
                if (remaining.isZero() || remaining.isNegative())
                    return new TmdbHttpClient.SearchResults<T>(Status.TIMEOUT, List.of());
                claim.run();
                if (!reserve()) return new TmdbHttpClient.SearchResults<T>(Status.BUSY, List.of());
                return read.apply(remaining);
            } catch (ChatException limit) {
                return new TmdbHttpClient.SearchResults<T>(limit.status() == 504 ? Status.TIMEOUT : Status.LIMIT_REACHED, List.of());
            } finally { concurrent.release(); }
        });
        ChatDiagnostics.tmdb(ChatDiagnostics.Tool.TMDB_COLLECTION, result.status(), null);
        return result;
    }

    public StudioSearch discoverNamedStudio(String name, TmdbMetadata.Media media, boolean animation,
            TurnBudget budget, Duration completionReserve) {
        validateSearchReserve(completionReserve);
        var result = ChatDiagnostics.span(ChatDiagnostics.Stage.TMDB,
                () -> discoverNamedStudioObserved(name, media, animation, budget, completionReserve));
        ChatDiagnostics.tmdb(ChatDiagnostics.Tool.TMDB_DISCOVERY, result.status(), null);
        return result;
    }

    private StudioSearch discoverNamedStudioObserved(String name, TmdbMetadata.Media media, boolean animation,
            TurnBudget budget, Duration completionReserve) {
        if (!properties.isEnabled()) return new StudioSearch(Status.DISABLED);
        if (!ProductionStudio.permitsName(name) || media == null) return new StudioSearch(Status.NOT_ALLOWED);
        if (!concurrent.tryAcquire()) return new StudioSearch(Status.BUSY);
        try {
            var wait = budget.remainingTime().minus(completionReserve);
            if (wait.isNegative() || wait.isZero()) return new StudioSearch(Status.TIMEOUT);
            budget.claimTmdbCompanySearch();
            if (!reserve()) return new StudioSearch(Status.BUSY);
            String searchName = ProductionStudio.searchName(name);
            var results = client.searchCompanies(searchName, wait);
            if (results.status() != Status.FOUND) return new StudioSearch(results.status());

            var companies = new LinkedHashMap<Integer, String>();
            for (var company : results.entries()) {
                if (ProductionStudio.matchesCompany(searchName, company.id(), company.name()))
                    companies.putIfAbsent(company.id(), company.name());
            }
            if (companies.isEmpty()) return new StudioSearch(Status.NOT_FOUND);
            if (companies.size() > 1) return new StudioSearch(Status.AMBIGUOUS);

            // The company lookup consumes one of the existing three remote reads.
            var titles = searchExternalLocked(remaining -> client.discoverStudio(companies.keySet(), media, animation, remaining),
                    budget, completionReserve, 1);
            return new StudioSearch(titles.status(), companies, titles.candidates());
        } catch (ChatException e) {
            return new StudioSearch(e.status() == 504 ? Status.TIMEOUT : Status.LIMIT_REACHED);
        } finally {
            concurrent.release();
        }
    }

    private TitleSearch searchExternal(java.util.function.Function<Duration, TmdbHttpClient.Search> lookup,
            TurnBudget budget,Duration reserve){
        validateSearchReserve(reserve);
        if(!properties.isEnabled())return new TitleSearch(Status.DISABLED,List.of());
        if(!concurrent.tryAcquire())return new TitleSearch(Status.BUSY,List.of());
        try { return searchExternalLocked(lookup, budget, reserve, 2); }
        finally { concurrent.release(); }
    }

    private static void validateSearchReserve(Duration reserve) {
        if(reserve==null||reserve.isNegative()||reserve.compareTo(Duration.ofSeconds(10))>0)
            throw new IllegalArgumentException("Invalid search reserve");
    }

    private TitleSearch searchExternalLocked(java.util.function.Function<Duration, TmdbHttpClient.Search> lookup,
            TurnBudget budget, Duration reserve, int maxDetails) {
        var result=new ArrayList<TmdbMetadata>();
        Status status=Status.FOUND;
        try{
            if(budget.remainingTime().compareTo(reserve)<=0)return new TitleSearch(Status.TIMEOUT,List.of());budget.claimTmdbSearch();if(!reserve())return new TitleSearch(Status.BUSY,List.of());
            var search=lookup.apply(budget.remainingTime().minus(reserve));if(search.status()!=Status.FOUND)return new TitleSearch(search.status(),List.of());
            int checked=0;var seen=new HashSet<Key>();
            for(var reference:search.references()){
                var key=new Key(reference.media(),reference.id());if(!seen.add(key))continue;if(++checked>maxDetails)break;
                var data=cached(key);
                if(data==null){
                    budget.claimTmdbRequest(reference.media().name()+":"+reference.id());if(!reserve()){status=Status.BUSY;break;}
                    var wait=budget.remainingTime().minus(reserve);if(wait.isNegative()||wait.isZero()){status=Status.TIMEOUT;break;}
                    var fetched=client.fetch(reference.media(),reference.id(),wait);if(fetched.status()!=Status.FOUND){status=fetched.status();continue;}data=fetched.metadata();
                    if(data==null||data.media()!=reference.media()||data.tmdbId()!=reference.id()||!data.title().equals(reference.title())){status=Status.CHANGED;continue;}
                    put(key,data);
                }
                if(data.media()==reference.media()&&data.tmdbId()==reference.id()&&data.title().equals(reference.title())&&data.releaseDate()!=null&&data.fetchedAt()!=null&&!data.title().isBlank())result.add(data);
                else status=Status.CHANGED;
            }
        }catch(ChatException e){status=e.status()==504?Status.TIMEOUT:Status.LIMIT_REACHED;}
        return new TitleSearch(status,result);
    }

    /** One feed plus at most two details within the existing shared three-request turn budget. */
    public TrendingResult trending(ChatIntent.Media media,TrendingDiscovery.Window window,TurnBudget budget,Duration completionReserve){
        var result = ChatDiagnostics.span(ChatDiagnostics.Stage.TMDB, () -> trendingObserved(media,window,budget,completionReserve));
        ChatDiagnostics.tmdb(ChatDiagnostics.Tool.TMDB_TRENDING, result.status(), result.cacheHit());
        return result;
    }
    private TrendingResult trendingObserved(ChatIntent.Media media,TrendingDiscovery.Window window,TurnBudget budget,Duration completionReserve){
        if(media==null||window==null||budget==null||completionReserve==null||completionReserve.isNegative()||completionReserve.compareTo(Duration.ofSeconds(10))>0)throw new IllegalArgumentException("Invalid trend scope");
        if(!properties.isEnabled())return new TrendingResult(Status.DISABLED,List.of(),null,false);
        if(!concurrent.tryAcquire())return new TrendingResult(Status.BUSY,List.of(),null,false);
        var candidates=new ArrayList<TmdbMetadata>();TmdbHttpClient.Trends feed=null;boolean hit=false;Status status=Status.FOUND;
        try{
            if(budget.remainingTime().compareTo(completionReserve)<=0)return new TrendingResult(Status.TIMEOUT,List.of(),null,false);
            var key=new TrendKey(media,window);feed=cachedTrend(key);hit=feed!=null;
            if(feed==null){
                budget.claimTmdbTrending();if(!reserve())return new TrendingResult(Status.BUSY,List.of(),null,false);
                feed=client.trending(media,window,budget.remainingTime().minus(completionReserve));budget.remainingTime();
                if(feed==null||feed.status()!=Status.FOUND)return new TrendingResult(feed==null?Status.INVALID_RESPONSE:feed.status(),List.of(),null,false);
                if(feed.fetchedAt()==null||feed.references().size()>20)return new TrendingResult(Status.INVALID_RESPONSE,List.of(),null,false);
                synchronized(this){trends.put(key,new CachedTrend(feed,clock.getAsLong()));}
            }
            int checked=0;var seen=new HashSet<Key>();
            for(var reference:feed.references()){
                if(reference==null||reference.media()==null||reference.id()<1||reference.id()>Integer.MAX_VALUE||reference.title()==null
                        ||media!=ChatIntent.Media.ANY&&!media.name().equals(reference.media().name())){status=Status.INVALID_RESPONSE;break;}
                var dataKey=new Key(reference.media(),reference.id());if(!seen.add(dataKey))continue;if(++checked>2)break;
                var data=cached(dataKey);
                if(data==null){
                    if(budget.remainingTime().compareTo(completionReserve)<=0){status=Status.TIMEOUT;break;}
                    budget.claimTmdbRequest(reference.media().name()+":"+reference.id());if(!reserve()){status=Status.BUSY;break;}
                    var fetched=client.fetch(reference.media(),reference.id(),budget.remainingTime().minus(completionReserve));budget.remainingTime();
                    if(fetched==null||fetched.status()!=Status.FOUND){status=fetched==null?Status.INVALID_RESPONSE:fetched.status();continue;}
                    data=fetched.metadata();
                    if(data==null||data.media()!=reference.media()||data.tmdbId()!=reference.id()||!reference.title().equals(data.title())){status=Status.CHANGED;continue;}
                    if(data.fetchedAt()!=null)put(dataKey,data);
                }
                if(data.media()==reference.media()&&data.tmdbId()==reference.id()&&reference.title().equals(data.title())
                        &&data.releaseDate()!=null&&data.fetchedAt()!=null){
                    try{ExternalWorkReference.from(data);candidates.add(data);}catch(ChatException e){status=Status.INVALID_RESPONSE;}
                }else status=Status.CHANGED;
            }
        }catch(ChatException e){status=e.status()==504?Status.TIMEOUT:Status.LIMIT_REACHED;}
        finally{concurrent.release();}
        return new TrendingResult(status,candidates,feed==null?null:feed.fetchedAt(),hit);
    }
    private synchronized TmdbHttpClient.Trends cachedTrend(TrendKey key){
        var value=trends.get(key);if(value==null)return null;
        if(clock.getAsLong()-value.storedAt()>=Duration.ofSeconds(Math.min(900,properties.getCacheTtlSeconds())).toNanos()){trends.remove(key);return null;}
        return value.data();
    }

    /** Public importer identity only. Missing optional table/mapping never invents a Content ID. */
    public Optional<TmdbSourceRepository.Mapping> registered(TmdbMetadata data,TurnBudget budget){
        budget.remainingTime();
        try{
            var found=sources.findExternal(data.media(),data.tmdbId());budget.remainingTime();
            if(found==null||found.isEmpty())return Optional.empty();
            var mapping=found.get();
            if(mapping.contentId()<1||mapping.media()!=data.media()||mapping.tmdbId()!=data.tmdbId()||!data.title().equals(mapping.title())||!Objects.equals(data.releaseDate(),mapping.releaseDate()))return Optional.empty();
            var current=sources.find(mapping.contentId());budget.remainingTime();
            return found.equals(current)?found:Optional.empty();
        }catch(DataAccessException e){return Optional.empty();}
    }

    public final class Session {
        private final Set<Long> eligible;
        private final TurnBudget budget;
        private Session(Set<Long> eligible, TurnBudget budget) { this.eligible = eligible; this.budget = budget; }

        public Result getMetadata(long contentId) {
            return getMetadata(contentId, Duration.ZERO);
        }

        /** Leave time for caller's final source/catalog validation and atomic history save. */
        public Result getMetadata(long contentId, Duration completionReserve) {
            var result = ChatDiagnostics.span(ChatDiagnostics.Stage.TMDB, () -> getMetadataObserved(contentId,completionReserve));
            ChatDiagnostics.tmdb(ChatDiagnostics.Tool.TMDB_METADATA, result.status(), result.cacheHit());
            return result;
        }
        private Result getMetadataObserved(long contentId, Duration completionReserve) {
            if (completionReserve == null || completionReserve.isNegative() || completionReserve.compareTo(Duration.ofSeconds(10)) > 0)
                throw new IllegalArgumentException("Invalid metadata completion reserve");
            if (!eligible.contains(contentId)) return result(Status.NOT_ALLOWED, contentId);
            if (!properties.isEnabled()) return result(Status.DISABLED, contentId);
            try {
                if (budget.remainingTime().compareTo(completionReserve) <= 0) return result(Status.TIMEOUT, contentId);
                var before = sources.find(contentId);
                budget.remainingTime();
                if (before.isEmpty()) return result(Status.NO_MAPPING, contentId);
                var mapping = before.get(); var key = new Key(mapping.media(), mapping.tmdbId());
                if (mapping.contentId() != contentId || mapping.media() == null || mapping.tmdbId() < 1
                        || mapping.tmdbId() > Integer.MAX_VALUE) return result(Status.NO_MAPPING, contentId);
                TmdbMetadata data = cached(key); boolean hit = data != null;
                if (!hit) {
                    if (!concurrent.tryAcquire()) return result(Status.BUSY, contentId);
                    try {
                        try { budget.claimTmdbRequest(mapping.media().name() + ":" + mapping.tmdbId()); }
                        catch (ChatException e) { return result(e.status() == 504 ? Status.TIMEOUT : Status.LIMIT_REACHED, contentId); }
                        if (!reserve()) return result(Status.BUSY, contentId);
                        var wait = budget.remainingTime().minus(completionReserve);
                        if (wait.isZero() || wait.isNegative()) return result(Status.TIMEOUT, contentId);
                        var fetched = client.fetch(mapping.media(), mapping.tmdbId(), wait);
                        if (fetched.status() != Status.FOUND) return result(fetched.status(), contentId);
                        data = fetched.metadata(); budget.remainingTime();
                        if (data == null || data.media() != key.media() || data.tmdbId() != key.id())
                            return result(Status.INVALID_RESPONSE, contentId);
                    } finally { concurrent.release(); }
                }
                var after = sources.find(contentId); budget.remainingTime();
                if (!before.equals(after)) return result(Status.CHANGED, contentId);
                if (!hit) put(key, data);
                return new Result(Status.FOUND, contentId, data, hit);
            } catch (DataAccessException e) {
                // Missing optional importer table, query errors and driver details never reach a model/log.
                return result(Status.UNAVAILABLE, contentId);
            } catch (ChatException e) { return result(e.status() == 504 ? Status.TIMEOUT : Status.UNAVAILABLE, contentId); }
        }

        /** Recheck a previously read source binding without fetching/retrying remote metadata. */
        public boolean isCurrent(long contentId, TmdbMetadata metadata) {
            if (!properties.isEnabled() || !eligible.contains(contentId) || metadata == null) return false;
            budget.remainingTime();
            try {
                var current = sources.find(contentId); budget.remainingTime();
                return current.filter(m -> m.contentId() == contentId && m.media() == metadata.media()
                        && m.tmdbId() == metadata.tmdbId()).isPresent();
            } catch (DataAccessException e) { return false; }
        }
    }

    private Result result(Status status, long id) { return new Result(status, id, null, false); }
    public enum CacheState { FRESH, EXPIRED, MISS, DISABLED, IDENTITY_UNVERIFIED, NOT_CHECKED }
    public record CacheInspection(CacheState state,TmdbMetadata metadata){}
    /** No fetch, SQL, budget claim, LRU touch, TTL renewal or eviction. Operator diagnostics only. */
    public synchronized CacheInspection inspectCached(TmdbSourceRepository.Mapping mapping){
        if(!properties.isEnabled())return new CacheInspection(CacheState.DISABLED,null);
        if(mapping==null||mapping.contentId()<1||mapping.media()==null||mapping.tmdbId()<1||mapping.tmdbId()>Integer.MAX_VALUE)
            return new CacheInspection(CacheState.IDENTITY_UNVERIFIED,null);
        var key=new Key(mapping.media(),mapping.tmdbId());Cached stored=null;
        for(var entry:cache.entrySet())if(entry.getKey().equals(key)){stored=entry.getValue();break;}
        if(stored==null)return new CacheInspection(CacheState.MISS,null);
        long age=clock.getAsLong()-stored.storedAt();
        if(age<0)return new CacheInspection(CacheState.IDENTITY_UNVERIFIED,null);
        if(age>=Duration.ofSeconds(properties.getCacheTtlSeconds()).toNanos())return new CacheInspection(CacheState.EXPIRED,null);
        var data=stored.data();
        if(data==null||data.media()!=mapping.media()||data.tmdbId()!=mapping.tmdbId()
                ||!data.matchesCatalogIdentity(mapping.media().name(),mapping.title(),mapping.releaseDate()))
            return new CacheInspection(CacheState.IDENTITY_UNVERIFIED,null);
        return new CacheInspection(CacheState.FRESH,data);
    }
    private synchronized TmdbMetadata cached(Key key) {
        var value = cache.get(key);
        if (value == null) return null;
        if (clock.getAsLong() - value.storedAt() >= Duration.ofSeconds(properties.getCacheTtlSeconds()).toNanos()) {
            cache.remove(key); return null;
        }
        return value.data();
    }
    private synchronized void put(Key key, TmdbMetadata data) {
        cache.put(key, new Cached(data, clock.getAsLong()));
        while (cache.size() > properties.getCacheMaxEntries()) cache.remove(cache.keySet().iterator().next());
    }
    private synchronized boolean reserve() {
        long now = clock.getAsLong();
        if (now - window >= Duration.ofMinutes(1).toNanos()) { window = now; requests = 0; }
        if (requests >= properties.getRequestsPerMinute()) return false;
        requests++; return true;
    }
}
