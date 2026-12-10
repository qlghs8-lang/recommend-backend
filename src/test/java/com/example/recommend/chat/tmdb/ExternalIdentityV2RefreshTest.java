package com.example.recommend.chat.tmdb;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import java.nio.file.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class ExternalIdentityV2RefreshTest {
    @TempDir Path temp;
    static TmdbHttpClient.Search result(){return new TmdbHttpClient.Search(TmdbHttpClient.Status.FOUND,List.of(
            new TmdbHttpClient.Reference(TmdbMetadata.Media.TV,261145,"target"),
            new TmdbHttpClient.Reference(TmdbMetadata.Media.TV,888888,"second"),
            new TmdbHttpClient.Reference(TmdbMetadata.Media.TV,999999,"outside top two")));}
    @Test void onlyFixedSearchAndTopTwoDetailsAndCatalogControlAreAllowed(){
        var scope=new ExternalIdentityV2RefreshCheck.Scope(temp);
        assertThrows(IllegalStateException.class,()->scope.search("different title"));
        assertThrows(IllegalStateException.class,()->scope.detail(TmdbMetadata.Media.TV,261145));
        assertFalse(Files.exists(temp.resolve("attempt-1.lock")));
        scope.search("amazing digital circus");scope.found(result());
        assertThrows(IllegalStateException.class,()->scope.detail(TmdbMetadata.Media.TV,999999));
        scope.detail(TmdbMetadata.Media.TV,261145);scope.detail(TmdbMetadata.Media.TV,888888);scope.detail(TmdbMetadata.Media.MOVIE,1154154);
        assertEquals(4,scope.attempts.count());assertTrue(Files.exists(temp.resolve("attempt-4.lock")));
        assertThrows(IllegalStateException.class,()->scope.detail(TmdbMetadata.Media.TV,261145));
        assertThrows(IllegalStateException.class,()->scope.search("amazing digital circus"));
        assertEquals(4,scope.attempts.count());
    }
    @Test void unavailableSearchStopsBeforeAnyDetail(){
        var scope=new ExternalIdentityV2RefreshCheck.Scope(temp);scope.search("amazing digital circus");
        assertThrows(IllegalStateException.class,()->scope.found(new TmdbHttpClient.Search(TmdbHttpClient.Status.TIMEOUT,List.of())));
        assertThrows(IllegalStateException.class,()->scope.detail(TmdbMetadata.Media.MOVIE,1154154));assertEquals(1,scope.attempts.count());
    }
    @Test void existingAttemptReceiptStopsAnotherInstanceBeforeDispatch(){
        var first=new ExternalIdentityV2RefreshCheck.Scope(temp);first.search("amazing digital circus");
        var another=new ExternalIdentityV2RefreshCheck.Scope(temp);
        assertThrows(IllegalStateException.class,()->another.search("amazing digital circus"));
    }
    @Test void durableSharedCounterRejectsSeventhAndFailedReceipt()throws Exception{
        var counter=new ExternalIdentityV2PreflightCheck.Attempts(temp);
        for(int i=0;i<6;i++)counter.before("synthetic");
        assertThrows(IllegalStateException.class,()->counter.before("seventh"));assertEquals(6,counter.count());
        assertFalse(Files.exists(temp.resolve("attempt-7.lock")));
        Path unavailable=temp.resolve("not-directory");Files.writeString(unavailable,"synthetic");
        var failed=new ExternalIdentityV2PreflightCheck.Attempts(unavailable);
        assertThrows(IllegalStateException.class,()->failed.before("SEARCH"));assertEquals(1,failed.count());
    }
}
