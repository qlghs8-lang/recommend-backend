package com.example.recommend.chat.client;

import com.example.recommend.chat.service.ChatException;
import tools.jackson.databind.JsonNode;

/** A source-bound public trend request, never a URL, country ranking or catalog-popularity sort. */
public record TrendingDiscovery(Window window, String source, String windowSource) {
    public enum Window { DAY, WEEK }
    public TrendingDiscovery {
        if(window==null || !quote(source) || windowSource!=null&&!quote(windowSource)
                || window==Window.DAY&&windowSource==null)throw ChatException.invalidResponse();
    }
    private static boolean quote(String s){return s!=null&&!s.isBlank()&&s.length()<=160&&s.equals(s.strip());}
    public void validate(String current){
        if(current==null||!current.contains(source)||windowSource!=null&&!current.contains(windowSource))throw ChatException.invalidResponse();
    }
    public static TrendingDiscovery parse(JsonNode n){
        try{
            if(!n.isObject()||n.size()!=3||!n.path("window").isString()||!n.path("source").isString()
                    ||!n.has("windowSource")||!n.get("windowSource").isNull()&&!n.get("windowSource").isString())throw ChatException.invalidResponse();
            return new TrendingDiscovery(Window.valueOf(n.get("window").asString()),n.get("source").asString(),n.get("windowSource").isNull()?null:n.get("windowSource").asString());
        }catch(RuntimeException e){throw ChatException.invalidResponse();}
    }
}
