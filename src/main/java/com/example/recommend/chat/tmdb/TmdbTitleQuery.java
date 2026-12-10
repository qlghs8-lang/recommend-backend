package com.example.recommend.chat.tmdb;

import java.text.Normalizer;
import java.util.Locale;

/** Public title text only. Matching never accepts a substring, sequel suffix or model alias. */
public final class TmdbTitleQuery {
    private TmdbTitleQuery() { }

    public static boolean permits(String title) {
        return title != null && title.equals(title.strip())
                && title.matches("[\\p{L}\\p{M}\\p{N}\\p{Zs}':’.,!?():·+&\\-]{2,200}")
                && title.codePoints().anyMatch(Character::isLetterOrDigit)
                && !title.toLowerCase(Locale.ROOT).contains("www.");
    }

    public static boolean matches(String requested, TmdbMetadata data) {
        if (!permits(requested) || data == null) return false;
        String query = normalized(requested);
        return query.equals(normalized(data.title())) || query.equals(normalized(data.originalTitle()));
    }

    private static String normalized(String title) {
        if (title == null) return "";
        String value = Normalizer.normalize(title, Normalizer.Form.NFKC).toLowerCase(Locale.ROOT)
                .replace('’', '\'').replaceAll("[\\p{Zs} ]+", " ").strip();
        // Optional English definite article only; do not drop arbitrary title words.
        return value.startsWith("the ") ? value.substring(4) : value;
    }
}
