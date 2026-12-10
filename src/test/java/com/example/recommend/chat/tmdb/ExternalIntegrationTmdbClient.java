package com.example.recommend.chat.tmdb;

import java.net.URI;

/** Only test sources may replace the fixed TMDB origin, and only with literal loopback. */
public final class ExternalIntegrationTmdbClient extends TmdbHttpClient {
    public ExternalIntegrationTmdbClient(TmdbProperties properties,String base){super(properties,checked(base));}
    private static URI checked(String base){
        URI uri=URI.create(base);
        if(!"http".equals(uri.getScheme())||!"127.0.0.1".equals(uri.getHost())||uri.getPort()<1||!"/3/".equals(uri.getRawPath())
                ||uri.getRawQuery()!=null||uri.getRawFragment()!=null||uri.getRawUserInfo()!=null)throw new IllegalArgumentException("Loopback TMDB required");
        return uri;
    }
}
