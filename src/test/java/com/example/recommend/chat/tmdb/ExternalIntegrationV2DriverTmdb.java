package com.example.recommend.chat.tmdb;

import java.net.URI;

/** All remote dispatch is performed by the approved broker; this transport only contacts loopback. */
public final class ExternalIntegrationV2DriverTmdb extends TmdbHttpClient {
    public ExternalIntegrationV2DriverTmdb(TmdbProperties p,String base,String credential){super(p,checked(p,base,credential));}
    private static URI checked(TmdbProperties p,String base,String credential){
        URI u=URI.create(base);
        if(!"http".equals(u.getScheme())||!"127.0.0.1".equals(u.getHost())||u.getPort()<1||!"/tmdb/3/".equals(u.getRawPath())
                ||u.getRawQuery()!=null||u.getRawFragment()!=null||u.getRawUserInfo()!=null||!credential.equals(p.getReadAccessToken())
                ||!credential.matches("[a-f0-9]{64}"))throw new IllegalArgumentException("Authenticated loopback broker required");
        return u;
    }
}
