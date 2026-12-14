package com.example.recommend.chat.client;

import com.example.recommend.chat.service.ChatException;
import tools.jackson.databind.JsonNode;
import java.util.List;

/** A reflection of this turn's user words, never a catalog fact or a saved account preference. */
public record DialogueReflection(Act act, Aspect aspect, String source) {
    public enum Act { IMPRESSION, PREFERENCE }
    public enum Aspect { PACE, TONE, STORY, CHARACTERS, GENRE, GENERAL }

    public DialogueReflection {
        if (act == null || aspect == null || source == null || source.isBlank() || source.length() > 160
                || !source.equals(source.strip()) || source.codePoints().anyMatch(Character::isISOControl))
            throw ChatException.invalidResponse();
    }

    public void validate(String current) {
        if (current == null || !current.contains(source)) throw ChatException.invalidResponse();
    }

    public String render() {
        String reflection = act == Act.PREFERENCE
                ? "“" + source + "”라는 취향을 이번 대화에서 참고할게요."
                : "“" + source + "”라는 감상으로 이해했어요.";
        String question = act == Act.PREFERENCE
                ? "그 취향 외에 다음 작품에서 함께 고려할 점이 더 있나요? 없다면 바로 추천을 요청하셔도 좋아요."
                : switch (aspect) {
            case PACE -> "다음에는 전개가 빠른 작품과 천천히 몰입하는 작품 중 어느 쪽이 끌리세요?";
            case TONE -> "다음에는 가볍고 유쾌한 분위기와 묵직한 분위기 중 어느 쪽이 끌리세요?";
            case STORY -> "이야기에서 어떤 점이 가장 중요하세요? 설정이나 전개, 결말 중에서요.";
            case CHARACTERS -> "인물의 관계와 사건 중심 전개 중 어떤 쪽을 더 즐기세요?";
            case GENRE -> "다음 작품은 익숙한 장르와 새로운 장르 중 어느 쪽이 끌리세요?";
            case GENERAL -> "다음 작품을 고를 때 꼭 살리거나 바꾸고 싶은 점이 있나요?";
        };
        return reflection + "\n\n" + question;
    }

    public static DialogueReflection parse(JsonNode node) {
        try {
            if (!node.isObject() || node.size() != 3 || List.of("act", "aspect", "source").stream()
                    .anyMatch(f -> !node.has(f) || !node.get(f).isString())) throw ChatException.invalidResponse();
            return new DialogueReflection(Act.valueOf(node.get("act").asString()),
                    Aspect.valueOf(node.get("aspect").asString()), node.get("source").asString());
        } catch (RuntimeException e) { throw ChatException.invalidResponse(); }
    }
}
