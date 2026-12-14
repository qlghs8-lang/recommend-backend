package com.example.recommend.chat.client;

import com.example.recommend.chat.service.ChatException;
import tools.jackson.databind.JsonNode;
import java.util.*;

/** Output choices only. Never search criteria, facts, identity or permission. */
public record ResponsePresentation(int count, Focus focus, boolean brief, boolean spoilerFree, String source) {
    public enum Focus { FULL, PLOT, REASONS }
    public static final ResponsePresentation DEFAULT = new ResponsePresentation(3, Focus.FULL, false, false, null);
    public ResponsePresentation {
        if(count<1||count>3||focus==null||source!=null&&(source.isBlank()||source.length()>160||!source.equals(source.strip())))
            throw ChatException.invalidResponse();
    }
    public void validate(String current) { if(source==null||!current.contains(source))throw ChatException.invalidResponse(); }
    public String plot(String overview) {
        if(spoilerFree)return "스포일러를 판정한 별도 소개가 없어 원문 줄거리는 생략했어요.";
        if(overview==null||overview.isBlank())return "줄거리 정보가 없어요.";
        if(!brief||overview.length()<=180)return overview;
        return shortened(overview,120);
    }
    public String reason(CatalogCandidate work,CatalogRationale reason) {
        if(spoilerFree)return work.genres().isBlank()?"스포일러 없이 설명할 장르 근거가 부족해요.":"카탈로그 장르: "+work.genres();
        if(reason.evidence().isEmpty())return "추천 적합성을 설명할 카탈로그 근거가 부족해요.";
        return "카탈로그 근거: "+briefText(reason.evidence().get(0).quote(),80)
                +"\n추천 이유(모델의 해석): "+briefText(reason.interpretation(),120);
    }
    private String briefText(String value,int maxCodePoints) {
        if(!brief||value.codePointCount(0,value.length())<=maxCodePoints)return value;
        return shortened(value,maxCodePoints);
    }
    private static String shortened(String value,int maxCodePoints) {
        return value.substring(0,value.offsetByCodePoints(0,Math.min(maxCodePoints,value.codePointCount(0,value.length()))))+"…";
    }
    public static ResponsePresentation parse(JsonNode n) {
        try {
            if(!n.isObject()||n.size()!=5||!n.has("count")||!n.get("count").isIntegralNumber()||!n.get("count").canConvertToInt()
                    ||!n.has("focus")||!n.get("focus").isString()||!n.has("brief")||!n.get("brief").isBoolean()
                    ||!n.has("spoilerFree")||!n.get("spoilerFree").isBoolean()||!n.has("source")||!n.get("source").isString())throw ChatException.invalidResponse();
            return new ResponsePresentation(n.get("count").asInt(),Focus.valueOf(n.get("focus").asString()),n.get("brief").asBoolean(),n.get("spoilerFree").asBoolean(),n.get("source").asString());
        }catch(RuntimeException e){throw ChatException.invalidResponse();}
    }
}
