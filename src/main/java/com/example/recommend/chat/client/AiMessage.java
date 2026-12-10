package com.example.recommend.chat.client;

/** Only server-loaded history and the validated current question may populate this record. */
public record AiMessage(Role role, String text, java.util.List<Long> contentIds,
        @com.fasterxml.jackson.annotation.JsonIgnore java.util.List<com.example.recommend.chat.domain.ExternalWorkReference> externalReferences) {
    public AiMessage(Role role,String text,java.util.List<Long> contentIds){this(role,text,contentIds,java.util.List.of());}
    public AiMessage(Role role, String text) { this(role, text, java.util.List.of()); }
    public AiMessage {
        contentIds = java.util.List.copyOf(contentIds);
        externalReferences=com.example.recommend.chat.domain.ExternalWorkReference.checked(externalReferences);
        if(!externalReferences.isEmpty()&&(role!=Role.ASSISTANT||!contentIds.isEmpty()))throw new IllegalArgumentException("Invalid external history references");
    }
    public enum Role { USER, ASSISTANT }
}
