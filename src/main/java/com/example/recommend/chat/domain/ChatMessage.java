package com.example.recommend.chat.domain;

import com.example.recommend.chat.service.ChatException;
import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import java.time.Instant;

@Entity
@Table(name = "chat_messages", indexes = @Index(name = "idx_chat_message_room", columnList = "room_id,id"))
@Getter
@NoArgsConstructor(access = lombok.AccessLevel.PROTECTED)
public class ChatMessage {
    public enum Role { USER, ASSISTANT }
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "room_id", nullable = false)
    private ChatRoom room;
    @Enumerated(EnumType.STRING) @Column(nullable = false, length = 16)
    private Role role;
    // The default @Column length (255) makes MySQL choose TINYTEXT even with @Lob.
    @Lob @Column(nullable = false, length = org.hibernate.Length.LONG32)
    private String text;
    // Server-written ordered public catalog IDs. Never derive these from answer text or user input.
    @Column(name = "content_references", length = 128)
    private String contentReferences;
    @Lob @Column(name = "recommendation_provenance", length = org.hibernate.Length.LONG32)
    private String recommendationProvenance;
    @Column(name="external_references",length=2000)
    private String externalReferences;
    @Lob @Column(name = "recommendation_display", length = org.hibernate.Length.LONG32)
    private String recommendationDisplay;
    @Lob @Column(name = "franchise_context", length = org.hibernate.Length.LONG32)
    private String franchiseContext;
    @Column(nullable = false)
    private Instant createdAt = Instant.now().truncatedTo(java.time.temporal.ChronoUnit.MICROS);

    public ChatMessage(ChatRoom room, Role role, String text) {
        this.room = room;
        this.role = role;
        this.text = text;
    }

    public ChatMessage(ChatRoom room, String text, java.util.List<Long> ids) {
        this(room, Role.ASSISTANT, text);
        this.contentReferences = ids.isEmpty() ? null : ids.stream().map(String::valueOf)
                .collect(java.util.stream.Collectors.joining(","));
    }

    public ChatMessage(ChatRoom room, String text, java.util.List<Long> ids, RecommendationProvenance provenance) {
        this(room,text,ids,provenance,java.util.List.of());
    }
    public ChatMessage(ChatRoom room,String text,java.util.List<Long> ids,RecommendationProvenance provenance,java.util.List<ExternalWorkReference> external) {
        this(room, text, ids, provenance, external, null);
    }

    public ChatMessage(ChatRoom room, String text, java.util.List<Long> ids, RecommendationProvenance provenance,
            java.util.List<ExternalWorkReference> external, RecommendationDisplay display) {
        this(room, text, ids, provenance, external, display, null);
    }

    public ChatMessage(ChatRoom room, String text, java.util.List<Long> ids, RecommendationProvenance provenance,
            java.util.List<ExternalWorkReference> external, RecommendationDisplay display, FranchiseContext franchise) {
        this(room, text, ids);
        if (provenance != null) {
            if (!provenance.permitsPublicReferences(ids)) throw com.example.recommend.chat.service.ChatException.invalidResponse();
            recommendationProvenance = provenance.encode();
        }
        if(!external.isEmpty()&&(!ids.isEmpty()||provenance!=null&&!provenance.conditionOnly()))throw com.example.recommend.chat.service.ChatException.invalidResponse();
        externalReferences=ExternalWorkReference.encode(external);
        if (franchise != null && (!ids.isEmpty() || !external.isEmpty() || (display != null) != franchise.choices().isEmpty()))
            throw ChatException.invalidResponse();
        if (display != null && !display.matches(ids, external, franchise)) throw ChatException.invalidResponse();
        recommendationDisplay = RecommendationDisplay.encode(display);
        franchiseContext = FranchiseContext.encode(franchise);
    }

    public FranchiseContext franchise() {
        var context = FranchiseContext.decode(franchiseContext);
        if (context != null && (role != Role.ASSISTANT || externalReferences != null || contentReferences != null))
            throw ChatException.invalidResponse();
        return context;
    }

    public RecommendationDisplay display() {
        if (role != Role.ASSISTANT) return null;
        var display = RecommendationDisplay.decode(recommendationDisplay);
        if (display == null) return null;
        try {
            return display.matches(referencedIds(), externalWorks(), franchise()) ? display : null;
        } catch (ChatException invalidReferences) {
            return null;
        }
    }

    public java.util.List<ExternalWorkReference> externalWorks(){
        var result=ExternalWorkReference.decode(externalReferences);
        if(!result.isEmpty()&&(role!=Role.ASSISTANT||!referencedIds().isEmpty()
                ||recommendationProvenance!=null&&!provenance().conditionOnly()))throw com.example.recommend.chat.service.ChatException.invalidResponse();
        return result;
    }

    public RecommendationProvenance provenance() {
        if (recommendationProvenance == null) return null; // Legacy rows are intentionally not reconstructed from text.
        var result = RecommendationProvenance.decode(recommendationProvenance);
        if (role != Role.ASSISTANT || !result.permitsPublicReferences(referencedIds())
                || result.independentReferences() && contentReferences != null && referencedIds().isEmpty())
            throw com.example.recommend.chat.service.ChatException.invalidResponse();
        return result;
    }

    public java.util.List<Long> referencedIds() {
        if (role != Role.ASSISTANT || contentReferences == null) return java.util.List.of();
        try {
            var ids = java.util.Arrays.stream(contentReferences.split(",", -1)).map(Long::valueOf).toList();
            if (ids.size() > 5 || ids.stream().anyMatch(id -> id <= 0)
                    || new java.util.HashSet<>(ids).size() != ids.size()) return java.util.List.of();
            return ids;
        } catch (NumberFormatException e) { return java.util.List.of(); }
    }
}
