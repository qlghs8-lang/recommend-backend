package com.example.recommend.chat.tmdb;

import com.example.recommend.chat.client.TurnBudget;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.service.ChatException;
import org.springframework.dao.DataAccessException;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.Semaphore;
import java.util.function.LongSupplier;
import static com.example.recommend.chat.tmdb.TmdbHttpClient.Status;

/** Internal read-only tool, not an endpoint. Caller must supply server-validated, public eligible IDs. */
public class TmdbCatalogTool {
    public record Result(Status status, long contentId, TmdbMetadata metadata, boolean cacheHit) { }
    public record ExternalResult(Status status,TmdbMetadata metadata,boolean cacheHit) { }
    public record TitleSearch(Status status,List<TmdbMetadata> candidates) {
        public TitleSearch { candidates=List.copyOf(candidates); }
    }
    private record Key(TmdbMetadata.Media media, long id) { }
    private record Cached(TmdbMetadata data, long storedAt) { }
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
        if(!properties.isEnabled()||publicTerm==null||!publicTerm.matches("[\\p{L}\\p{Zs}]{2,30}"))return List.of();
        return searchExternal(publicTerm,budget,reserve).candidates();
    }
    /** Caller verifies that this public title appears in the current question. Same three-request budget. */
    public TitleSearch findTitle(String publicTitle,TurnBudget budget,Duration reserve){
        if(!TmdbTitleQuery.permits(publicTitle))return new TitleSearch(Status.NOT_ALLOWED,List.of());
        return searchExternal(publicTitle,budget,reserve);
    }
    private TitleSearch searchExternal(String publicTerm,TurnBudget budget,Duration reserve){
        if(reserve==null||reserve.isNegative()||reserve.compareTo(Duration.ofSeconds(10))>0)throw new IllegalArgumentException("Invalid search reserve");
        if(!properties.isEnabled())return new TitleSearch(Status.DISABLED,List.of());
        if(!concurrent.tryAcquire())return new TitleSearch(Status.BUSY,List.of());var result=new ArrayList<TmdbMetadata>();
        Status status=Status.FOUND;
        try{
            if(budget.remainingTime().compareTo(reserve)<=0)return new TitleSearch(Status.TIMEOUT,List.of());budget.claimTmdbSearch();if(!reserve())return new TitleSearch(Status.BUSY,List.of());
            var search=client.search(publicTerm,budget.remainingTime().minus(reserve));if(search.status()!=Status.FOUND)return new TitleSearch(search.status(),List.of());
            int checked=0;var seen=new HashSet<Key>();
            for(var reference:search.references()){
                var key=new Key(reference.media(),reference.id());if(!seen.add(key))continue;if(++checked>2)break;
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
        finally{concurrent.release();}
        return new TitleSearch(status,result);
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
