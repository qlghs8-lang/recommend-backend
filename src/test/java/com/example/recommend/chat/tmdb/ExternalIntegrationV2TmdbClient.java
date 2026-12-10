package com.example.recommend.chat.tmdb;

import java.net.URI;
import java.time.Duration;
import java.util.function.Consumer;

/** Test-only literal loopback transport. Every attempt is guarded before HttpClient dispatch. */
public final class ExternalIntegrationV2TmdbClient extends TmdbHttpClient {
    private final Consumer<String> before;
    public ExternalIntegrationV2TmdbClient(TmdbProperties properties,String base,Consumer<String> before){
        super(properties,checked(properties,base));this.before=java.util.Objects.requireNonNull(before);
    }
    private static URI checked(TmdbProperties p,String base){
        URI uri=URI.create(base);
        if(!"http".equals(uri.getScheme())||!"127.0.0.1".equals(uri.getHost())||uri.getPort()<1||!"/3/".equals(uri.getRawPath())
                ||uri.getRawQuery()!=null||uri.getRawFragment()!=null||uri.getRawUserInfo()!=null
                ||!"synthetic-external-integration-only".equals(p.getReadAccessToken()))throw new IllegalArgumentException("Synthetic loopback TMDB required");
        return uri;
    }
    @Override Search search(String query,Duration remaining){before.accept("SEARCH");return super.search(query,remaining);}
    @Override Fetch fetch(TmdbMetadata.Media media,long id,Duration remaining){before.accept(media.name()+":"+id);return super.fetch(media,id,remaining);}
}
