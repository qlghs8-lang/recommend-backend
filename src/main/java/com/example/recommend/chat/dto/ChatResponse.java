package com.example.recommend.chat.dto;

public record ChatResponse(String message, Usage usage, boolean catalogGrounded,
        @com.fasterxml.jackson.annotation.JsonIgnore java.util.List<Long> contentIds,
        @com.fasterxml.jackson.annotation.JsonIgnore com.example.recommend.chat.domain.RecommendationProvenance provenance,
        @com.fasterxml.jackson.annotation.JsonIgnore java.util.List<com.example.recommend.chat.domain.ExternalWorkReference> externalReferences) {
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
    }
    public record Usage(long inputTokens, long outputTokens, long totalTokens) { }
}
