package com.example.recommend.chat.domain;

import com.example.recommend.chat.service.ChatException;
import com.example.recommend.chat.tmdb.TmdbMetadata;
import tools.jackson.core.StreamReadFeature;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.json.JsonMapper;
import java.time.LocalDate;
import java.util.*;

/** Server-written identity of an already checked external work; never an internal Content ID or client locator. */
public record ExternalWorkReference(TmdbMetadata.Media media,long tmdbId,String title,LocalDate releaseDate) {
    private static final JsonMapper JSON=JsonMapper.builder().enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).build();
    public ExternalWorkReference {
        if(media==null||tmdbId<1||tmdbId>Integer.MAX_VALUE||title==null||title.isBlank()||title.length()>200
                ||title.matches("(?s).*[\\p{Cc}\\p{Cf}<>\\[\\]{}\\\\].*")||title.matches("(?is).*(?:https?://|www\\.).*")
                ||releaseDate==null||releaseDate.getYear()<1800||releaseDate.getYear()>2200)throw ChatException.invalidResponse();
    }
    public static ExternalWorkReference from(TmdbMetadata data){return new ExternalWorkReference(data.media(),data.tmdbId(),data.title(),data.releaseDate());}
    public String key(){return media+":"+tmdbId;}
    public String sourceUrl(){return "https://www.themoviedb.org/"+(media==TmdbMetadata.Media.MOVIE?"movie/":"tv/")+tmdbId;}
    public boolean matches(TmdbMetadata data){return data!=null&&data.media()==media&&data.tmdbId()==tmdbId&&title.equals(data.title())&&releaseDate.equals(data.releaseDate());}
    public static List<ExternalWorkReference> checked(List<ExternalWorkReference> refs){
        if(refs==null||refs.size()>2||refs.stream().anyMatch(Objects::isNull)||refs.stream().map(ExternalWorkReference::key).distinct().count()!=refs.size())throw ChatException.invalidResponse();
        return List.copyOf(refs);
    }
    public static String encode(List<ExternalWorkReference> refs){
        checked(refs);if(refs.isEmpty())return null;
        String encoded=JSON.writeValueAsString(Map.of("version",1,"works",refs.stream().map(r->Map.of("media",r.media().name(),"tmdbId",r.tmdbId(),"title",r.title(),"releaseDate",r.releaseDate().toString())).toList()));
        if(encoded.length()>2000)throw ChatException.invalidResponse();return encoded;
    }
    public static List<ExternalWorkReference> decode(String encoded){
        if(encoded==null)return List.of();
        try{
            if(encoded.length()>2000)throw ChatException.invalidResponse();var root=JSON.readTree(encoded);
            if(!root.isObject()||root.size()!=2||!root.path("version").isIntegralNumber()||!root.path("version").canConvertToInt()||root.path("version").asInt()!=1||!root.path("works").isArray()||root.path("works").isEmpty()||root.path("works").size()>2)throw ChatException.invalidResponse();
            var refs=new ArrayList<ExternalWorkReference>();
            for(var row:root.path("works")){
                if(!row.isObject()||row.size()!=4||!row.path("media").isString()||!row.path("tmdbId").isIntegralNumber()||!row.path("tmdbId").canConvertToLong()||!row.path("title").isString()||!row.path("releaseDate").isString())throw ChatException.invalidResponse();
                refs.add(new ExternalWorkReference(TmdbMetadata.Media.valueOf(row.path("media").asString()),row.path("tmdbId").asLong(),row.path("title").asString(),LocalDate.parse(row.path("releaseDate").asString())));
            }
            return checked(refs);
        }catch(RuntimeException e){throw ChatException.invalidResponse();}
    }
    @Override public String toString(){return "ExternalWorkReference[server-only]";}
}
