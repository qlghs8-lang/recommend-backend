package com.example.recommend.chat.client;

/** Only server-loaded history and the validated current question may populate this record. */
public record AiMessage(Role role, String text, java.util.List<Long> contentIds,
        @com.fasterxml.jackson.annotation.JsonIgnore java.util.List<com.example.recommend.chat.domain.ExternalWorkReference> externalReferences,
        @com.fasterxml.jackson.annotation.JsonIgnore java.util.List<RecommendationConstraint> recommendationConditions,
        @com.fasterxml.jackson.annotation.JsonIgnore boolean carriedConditions,
        @com.fasterxml.jackson.annotation.JsonIgnore com.example.recommend.chat.domain.FranchiseContext franchise) {
    public AiMessage(Role role, String text, java.util.List<Long> contentIds,
            java.util.List<com.example.recommend.chat.domain.ExternalWorkReference> externalReferences,
            java.util.List<RecommendationConstraint> recommendationConditions, boolean carriedConditions) {
        this(role, text, contentIds, externalReferences, recommendationConditions, carriedConditions, null);
    }
    public AiMessage(Role role,String text,java.util.List<Long> ids,java.util.List<com.example.recommend.chat.domain.ExternalWorkReference> external,
            java.util.List<RecommendationConstraint> conditions) {
        this(role,text,ids,external,conditions,false);
    }
    public AiMessage(Role role,String text,java.util.List<Long> ids,java.util.List<com.example.recommend.chat.domain.ExternalWorkReference> external) {
        this(role,text,ids,external,null);
    }
    public AiMessage(Role role,String text,java.util.List<Long> contentIds){this(role,text,contentIds,java.util.List.of());}
    public AiMessage(Role role, String text) { this(role, text, java.util.List.of()); }
    public AiMessage {
        if (recommendationConditions != null) {
            if (role != Role.ASSISTANT || recommendationConditions.size() > 8) throw new IllegalArgumentException("Invalid condition state");
            recommendationConditions = java.util.List.copyOf(recommendationConditions);
        }
        contentIds = java.util.List.copyOf(contentIds);
        externalReferences=com.example.recommend.chat.domain.ExternalWorkReference.checked(externalReferences);
        if(!externalReferences.isEmpty()&&(role!=Role.ASSISTANT||!contentIds.isEmpty()))throw new IllegalArgumentException("Invalid external history references");
        if (franchise != null && (role != Role.ASSISTANT || !contentIds.isEmpty() || !externalReferences.isEmpty()))
            throw new IllegalArgumentException("Invalid franchise history references");
        if(carriedConditions&&(role!=Role.ASSISTANT||recommendationConditions==null||contentIds.size()>5
                ||contentIds.stream().anyMatch(id->id<=0)||new java.util.HashSet<>(contentIds).size()!=contentIds.size()))
            throw new IllegalArgumentException("Invalid carried condition state");
    }
    public java.util.List<com.example.recommend.chat.domain.ExternalWorkReference> workReferences() {
        return franchise == null ? externalReferences : franchise.works();
    }
    public enum Role { USER, ASSISTANT }
}
