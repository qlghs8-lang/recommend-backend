package com.example.recommend.chat.service;

import com.example.recommend.chat.client.CatalogCandidate;
import com.example.recommend.chat.client.RecommendationConstraint;
import com.example.recommend.domain.Content;
import java.text.BreakIterator;
import java.util.*;

/** A bounded, contiguous public-source view. Never rewrites facts or relaxes execution criteria. */
final class CatalogExcerpt {
    static final int MAX_SOURCE_POINTS = 2000; // Existing Content.overview storage contract.
    static final int MAX_EXCERPT_POINTS = 400; // Existing provider candidate contract.
    private CatalogExcerpt() { }

    static boolean enabled(RecommendationCriteria criteria) {
        if (criteria.constraints().size() > 8) throw ChatException.invalidResponse();
        return criteria.constraints().stream().anyMatch(CatalogExcerpt::requiredText);
    }
    private static boolean requiredText(RecommendationConstraint constraint) {
        return constraint.kind() == RecommendationConstraint.Kind.TOPIC || constraint.kind() == RecommendationConstraint.Kind.SETTING;
    }
    static CatalogCandidate project(Content content, RecommendationCriteria criteria) {
        var original = CatalogCandidate.from(content);
        if (!enabled(criteria)) return original;
        // Only positive text requirements select a view. All execution filters are still checked by callers.
        var focus = new RecommendationCriteria(criteria.constraints().stream().filter(CatalogExcerpt::requiredText).toList(),
                Set.of(), Set.of(), false);
        if (focus.matches(original) || content.getOverview() == null) return original;
        String raw = content.getOverview(); int scanEnd = 0;
        for (int count = 0; count < MAX_SOURCE_POINTS && scanEnd < raw.length(); count++)
            scanEnd += Character.charCount(raw.codePointAt(scanEnd));
        String source = raw.substring(0, scanEnd);
        var iterator = BreakIterator.getSentenceInstance(Locale.KOREAN); iterator.setText(source); iterator.first();
        var boundaries = new ArrayList<Integer>(); boundaries.add(0);
        for (int end = iterator.next(); end != BreakIterator.DONE; end = iterator.next()) {
            // A scanning limit is not a real sentence ending. Never use that artificial last boundary.
            if (end < source.length() || scanEnd == raw.length()) boundaries.add(end);
        }
        int right = 0;
        for (int left = 0; left + 1 < boundaries.size(); left++) {
            right = Math.max(right, left);
            while (right + 1 < boundaries.size()
                    && source.codePointCount(boundaries.get(left), boundaries.get(right + 1)) <= MAX_EXCERPT_POINTS) right++;
            if (right == left) continue; // One overlong sentence cannot be cropped into evidence.
            String excerpt = source.substring(boundaries.get(left), boundaries.get(right));
            var view = new CatalogCandidate(original.id(), original.title(), original.type(), original.genres(),
                    original.releaseDate(), excerpt, original.runtimeMinutes(), original.episodeRuntimeMinutes());
            if (focus.matches(view)) return view;
        }
        // No single bounded sentence window proves every requirement; keep the old conservative view.
        return original;
    }
}
