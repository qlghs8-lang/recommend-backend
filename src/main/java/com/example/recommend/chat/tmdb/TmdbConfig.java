package com.example.recommend.chat.tmdb;

import javax.sql.DataSource;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
@EnableConfigurationProperties(TmdbProperties.class)
public class TmdbConfig {
    @Bean TmdbHttpClient tmdbHttpClient(TmdbProperties properties) {
        properties.validate();
        return new TmdbHttpClient(properties);
    }
    @Bean TmdbSourceRepository tmdbSourceRepository(DataSource source) { return new TmdbSourceRepository(source); }
    @Bean TmdbCatalogTool tmdbCatalogTool(TmdbProperties properties, TmdbHttpClient client, TmdbSourceRepository sources) {
        return new TmdbCatalogTool(properties, client, sources);
    }
}
