package com.example.recommend.chat.domain;

import com.example.recommend.chat.service.ChatException;
import tools.jackson.core.StreamReadFeature;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.json.JsonMapper;
import java.util.*;

/** Server-only recommendation basis or condition-only checkpoint; an empty checkpoint is never work evidence. */
public record RecommendationProvenance(String request, Boolean positiveHistory, List<Basis> works,
        List<com.example.recommend.chat.client.RecommendationConstraint> conditions, boolean carriedConditions,
        boolean publicConditionBoundary) {
    public RecommendationProvenance(String request, Boolean positiveHistory, List<Basis> works,
            List<com.example.recommend.chat.client.RecommendationConstraint> conditions, boolean carriedConditions) {
        this(request, positiveHistory, works, conditions, carriedConditions, false);
    }
    public RecommendationProvenance(String request, Boolean positiveHistory, List<Basis> works,
            List<com.example.recommend.chat.client.RecommendationConstraint> conditions) {
        this(request, positiveHistory, works, conditions, false);
    }
    public RecommendationProvenance(String request, Boolean positiveHistory, List<Basis> works) {
        this(request, positiveHistory, works, null);
    }
    private static final JsonMapper JSON = JsonMapper.builder().enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).build();
    public record Basis(long contentId, Integer score, List<String> positiveGenres) {
        public Basis {
            if (contentId <= 0 || score != null && Math.abs((long) score) > 10000 || positiveGenres == null
                    || positiveGenres.size() > 16 || positiveGenres.stream().anyMatch(g -> g == null || g.isBlank()
                    || g.length() > 200 || g.chars().anyMatch(Character::isISOControl))
                    || new HashSet<>(positiveGenres).size() != positiveGenres.size()) throw ChatException.invalidResponse();
            positiveGenres = List.copyOf(positiveGenres);
        }
    }
    public RecommendationProvenance {
        if (conditions != null) {
            if (conditions.size() > 8 || conditions.stream().anyMatch(Objects::isNull)) throw ChatException.invalidResponse();
            conditions = List.copyOf(conditions);
        }
        if (request == null || request.isBlank() || request.length() > 8000 || works == null
                || works.isEmpty() && (conditions == null || positiveHistory != null)
                || works.size() > 3 || works.stream().anyMatch(Objects::isNull)
                || works.stream().map(Basis::contentId).distinct().count() != works.size()) throw ChatException.invalidResponse();
        for (var work : works) if ((positiveHistory == null) != (work.score() == null)
                || positiveHistory == null && !work.positiveGenres().isEmpty()) throw ChatException.invalidResponse();
        works = List.copyOf(works);
        if (carriedConditions && (!works.isEmpty() || conditions == null || positiveHistory != null))
            throw ChatException.invalidResponse();
        if (publicConditionBoundary && (carriedConditions || !works.isEmpty() || conditions == null || positiveHistory != null))
            throw ChatException.invalidResponse();
    }
    public List<Long> ids() { return works.stream().map(Basis::contentId).toList(); }
    public boolean conditionOnly() { return works.isEmpty() && conditions != null && positiveHistory == null; }
    public boolean independentReferences() { return carriedConditions || publicConditionBoundary; }
    /** Condition-only state may accompany verified public slots without claiming a recommendation basis for them. */
    public boolean permitsPublicReferences(List<Long> publicIds) {
        return ids().equals(publicIds) || independentReferences() && publicIds != null && publicIds.size() <= 5
                && publicIds.stream().allMatch(id->id!=null&&id>0)
                && new HashSet<>(publicIds).size()==publicIds.size();
    }
    public static RecommendationProvenance conditionState(String request,
            List<com.example.recommend.chat.client.RecommendationConstraint> conditions) {
        return new RecommendationProvenance(request, null, List.of(), conditions);
    }
    public static RecommendationProvenance carryConditions(String request,
            List<com.example.recommend.chat.client.RecommendationConstraint> conditions) {
        return new RecommendationProvenance(request, null, List.of(), conditions, true);
    }
    public static RecommendationProvenance publicConditionState(String request,
            List<com.example.recommend.chat.client.RecommendationConstraint> conditions) {
        return new RecommendationProvenance(request, null, List.of(), conditions, false, true);
    }
    public RecommendationProvenance select(List<Long> ids) {
        if (ids == null || ids.isEmpty() || !ids().containsAll(ids)) throw ChatException.invalidResponse();
        return new RecommendationProvenance(request, positiveHistory,
                ids.stream().map(id -> works.stream().filter(w -> w.contentId() == id).findFirst().orElseThrow()).toList(), conditions);
    }
    public String encode() {
        var root = new LinkedHashMap<String, Object>(); root.put("version", publicConditionBoundary ? 5 : carriedConditions ? 4 : works.isEmpty() ? 3 : conditions == null ? 1 : 2); root.put("request", request);
        root.put("positiveHistory", positiveHistory); root.put("works", works);
        if (conditions != null) root.put("conditions", conditions);
        String encoded = JSON.writeValueAsString(root);
        if (encoded.length() > 24000) throw ChatException.invalidResponse();
        return encoded;
    }
    public static RecommendationProvenance decode(String encoded) {
        try {
            if (encoded == null || encoded.length() > 24000) throw ChatException.invalidResponse();
            var root = JSON.readTree(encoded);
            if (!root.isObject() || !root.has("version") || !root.get("version").isIntegralNumber()
                    || !root.get("version").canConvertToInt() || !Set.of(1,2,3,4,5).contains(root.get("version").asInt())
                    || root.size() != (root.get("version").asInt() == 1 ? 4 : 5) || !root.has("request") || !root.get("request").isString()
                    || !root.has("positiveHistory") || !(root.get("positiveHistory").isNull() || root.get("positiveHistory").isBoolean())
                    || !root.has("works") || !root.get("works").isArray()) throw ChatException.invalidResponse();
            var works = new ArrayList<Basis>();
            for (var row : root.get("works")) {
                if (!row.isObject() || row.size() != 3 || !row.has("contentId") || !row.get("contentId").isIntegralNumber()
                        || !row.get("contentId").canConvertToLong() || !row.has("score")
                        || !(row.get("score").isNull() || row.get("score").isIntegralNumber() && row.get("score").canConvertToInt())
                        || !row.has("positiveGenres") || !row.get("positiveGenres").isArray()) throw ChatException.invalidResponse();
                var genres = new ArrayList<String>();
                for (var genre : row.get("positiveGenres")) { if (!genre.isString()) throw ChatException.invalidResponse(); genres.add(genre.asString()); }
                works.add(new Basis(row.get("contentId").asLong(), row.get("score").isNull() ? null : row.get("score").asInt(), genres));
            }
            int version = root.get("version").asInt();
            // v3/v5 establish a boundary; only v4 carries state past intervening USER preferences.
            // v5 additionally permits independent public slots, never per-work recommendation evidence.
            if (version >= 3 ? !works.isEmpty() || !root.get("positiveHistory").isNull() : works.isEmpty())
                throw ChatException.invalidResponse();
            List<com.example.recommend.chat.client.RecommendationConstraint> conditions = null;
            if (version >= 2) {
                if (!root.has("conditions") || !root.get("conditions").isArray() || root.get("conditions").size() > 8) throw ChatException.invalidResponse();
                conditions = new ArrayList<>();
                for (var node : root.get("conditions")) conditions.add(com.example.recommend.chat.client.RecommendationConstraint.parse(node));
            }
            return new RecommendationProvenance(root.get("request").asString(),
                    root.get("positiveHistory").isNull() ? null : root.get("positiveHistory").asBoolean(), works, conditions, version == 4, version == 5);
        } catch (RuntimeException e) { throw ChatException.invalidResponse(); }
    }
    @Override public String toString() { return "RecommendationProvenance[server-only]"; }
}
