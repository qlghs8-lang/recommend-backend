package com.example.recommend.chat.dto;

public record ChatResponse(String message, Usage usage, boolean catalogGrounded,
        @com.fasterxml.jackson.annotation.JsonIgnore java.util.List<Long> contentIds,
        @com.fasterxml.jackson.annotation.JsonIgnore com.example.recommend.chat.domain.RecommendationProvenance provenance,
        @com.fasterxml.jackson.annotation.JsonIgnore java.util.List<com.example.recommend.chat.domain.ExternalWorkReference> externalReferences,
        @com.fasterxml.jackson.annotation.JsonIgnore com.example.recommend.chat.domain.RecommendationDisplay recommendation,
        @com.fasterxml.jackson.annotation.JsonIgnore com.example.recommend.chat.domain.FranchiseContext franchise) {
    public ChatResponse(String message, Usage usage, boolean catalogGrounded, java.util.List<Long> contentIds,
            com.example.recommend.chat.domain.RecommendationProvenance provenance,
            java.util.List<com.example.recommend.chat.domain.ExternalWorkReference> externalReferences,
            com.example.recommend.chat.domain.RecommendationDisplay recommendation) {
        this(message, usage, catalogGrounded, contentIds, provenance, externalReferences, recommendation, null);
    }
    public ChatResponse(String message, Usage usage, boolean catalogGrounded, java.util.List<Long> contentIds,
            com.example.recommend.chat.domain.RecommendationProvenance provenance,
            java.util.List<com.example.recommend.chat.domain.ExternalWorkReference> externalReferences) {
        this(message, usage, catalogGrounded, contentIds, provenance, externalReferences, null);
    }
    public ChatResponse(String message,Usage usage,boolean catalogGrounded,java.util.List<Long> contentIds,
            com.example.recommend.chat.domain.RecommendationProvenance provenance){
        this(message,usage,catalogGrounded,contentIds,provenance,java.util.List.of());
    }
    public ChatResponse(String message, Usage usage, boolean catalogGrounded, java.util.List<Long> contentIds) {
        this(message, usage, catalogGrounded, contentIds, null);
    }
    public ChatResponse(String message, Usage usage, boolean catalogGrounded) {
        this(message, usage, catalogGrounded, java.util.List.of());
    }
    public ChatResponse {
        contentIds = java.util.List.copyOf(contentIds);
        if (contentIds.size() > 5 || contentIds.stream().anyMatch(id -> id <= 0)
                || new java.util.HashSet<>(contentIds).size() != contentIds.size())
            throw new IllegalArgumentException("Invalid public catalog references");
        if (provenance != null && !provenance.permitsPublicReferences(contentIds))
            throw new IllegalArgumentException("Invalid recommendation provenance references");
        externalReferences=com.example.recommend.chat.domain.ExternalWorkReference.checked(externalReferences);
        if(!externalReferences.isEmpty()&&(!contentIds.isEmpty()||catalogGrounded
                ||provenance!=null&&!provenance.conditionOnly()))throw new IllegalArgumentException("Mixed public reference kinds");
        if (franchise != null && (catalogGrounded || !contentIds.isEmpty() || !externalReferences.isEmpty()
                || (recommendation != null) != franchise.choices().isEmpty()
                || provenance != null && !provenance.conditionOnly()))
            throw new IllegalArgumentException("Invalid franchise display context");
        if (recommendation != null && !recommendation.matches(contentIds, externalReferences, franchise))
            throw new IllegalArgumentException("Recommendation display does not match the public works");
    }
    public record Usage(long inputTokens, long outputTokens, long totalTokens) { }
}
