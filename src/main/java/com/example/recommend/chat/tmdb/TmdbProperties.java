package com.example.recommend.chat.tmdb;

import lombok.Getter;
import lombok.Setter;
import org.springframework.boot.context.properties.ConfigurationProperties;

@Getter @Setter
@ConfigurationProperties("app.tmdb")
public class TmdbProperties {
    private boolean enabled;
    private String readAccessToken = "";
    private int timeoutSeconds = 4;
    private int maxConcurrent = 2;
    private int requestsPerMinute = 30;
    private int cacheMaxEntries = 256;
    private int cacheTtlSeconds = 3600;

    public void validate() {
        if (timeoutSeconds < 1 || timeoutSeconds > 10 || maxConcurrent < 1 || maxConcurrent > 4
                || requestsPerMinute < 1 || requestsPerMinute > 120
                || cacheMaxEntries < 1 || cacheMaxEntries > 1024 || cacheTtlSeconds < 1 || cacheTtlSeconds > 86400)
            throw new IllegalArgumentException("TMDB limits are outside the supported range");
        if (enabled && (readAccessToken == null || !readAccessToken.matches("[A-Za-z0-9._-]{20,4096}")))
            throw new IllegalArgumentException("Enabled TMDB requires a server-side read access token");
    }
}
