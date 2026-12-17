package com.example.recommend.chat.client;

import java.util.*;
import java.util.regex.Pattern;

/** Production credits only. Corporate ownership, distribution and streaming brands are separate. */
public enum ProductionStudio {
    DISNEY("디즈니", "월트 디즈니|디즈니|Walt Disney|Disney",
            Map.of(2, "Walt Disney Pictures", 6125, "Walt Disney Animation Studios", 3475, "Disney Television Animation")),
    MARVEL("마블 스튜디오", "마블(?: 스튜디오)?|Marvel(?: Studios)?", Map.of(420, "Marvel Studios"));

    private static final Pattern RELATION = Pattern.compile("(?iu)(?:에서|이|가)?\\s*(?:직접\\s*)?(?:만든|제작한|제작의|제작)(?![\\p{L}\\p{N}])");
    private static final Pattern CLAUSE = Pattern.compile("^(.{2,60}?)" + RELATION.pattern() + "$");
    private static final Pattern COMPANY_NAME = Pattern.compile("^[\\p{L}\\p{N}][\\p{L}\\p{M}\\p{N} .&'’()-]{1,59}$");
    private static final Map<String, String> SEARCH_ALIASES = Map.of(
            "소니", "Sony Pictures", "sony", "Sony Pictures",
            "소니픽처스", "Sony Pictures", "소니픽처스엔터테인먼트", "Sony Pictures",
            "sonypicturesentertainment", "Sony Pictures",
            "소니픽처스애니메이션", "Sony Pictures Animation",
            "픽사", "Pixar", "유니버설픽처스", "Universal Pictures",
            "파라마운트픽처스", "Paramount Pictures", "스튜디오지브리", "Studio Ghibli");
    private final String label;
    private final Pattern name;
    private final Map<Integer, String> companies;

    ProductionStudio(String label, String aliases, Map<Integer, String> companies) {
        this.label = label;
        this.name = Pattern.compile("(?iu)(?<![\\p{L}\\p{N}])(?:" + aliases + ")");
        this.companies = companies;
    }

    public String label() { return label; }
    public boolean matchesBrand(String text) { return name.matcher(text).matches(); }
    public Set<Integer> companyIds() { return companies.keySet(); }
    public Map<Integer, String> companyNames() { return companies; }

    public static Optional<ProductionStudio> fixedStudio(String clause) {
        return Arrays.stream(values()).filter(studio -> studio.sourceIn(clause).filter(clause::equals).isPresent()).findFirst();
    }

    public static Optional<String> nameInClause(String clause) {
        var match = CLAUSE.matcher(clause);
        if (!match.matches()) return Optional.empty();
        String company = match.group(1).strip();
        return permitsName(company) ? Optional.of(company) : Optional.empty();
    }

    public static boolean permitsName(String name) {
        return name != null && COMPANY_NAME.matcher(name).matches()
                && name.equals(name.strip()) && !name.contains("..");
    }

    public static String normalizeName(String name) {
        return java.text.Normalizer.normalize(name, java.text.Normalizer.Form.NFKC).toLowerCase(Locale.ROOT)
                .replaceAll("[ .’']", "");
    }

    /** A spelling hint for search. Company IDs and credits still come from TMDB. */
    public static String searchName(String name) {
        return SEARCH_ALIASES.getOrDefault(normalizeName(name), name);
    }

    public static boolean matchesCompany(String searchName, int id, String companyName) {
        String expected = normalizeName(searchName);
        String actual = normalizeName(companyName);
        // TMDB's Sony Pictures identity is 34. Search can return unrelated or duplicate labels with the same wording.
        if (expected.equals("sonypictures"))
            return id == 34 && Set.of("sonypictures", "sonypicturesentertainment").contains(actual);
        return expected.equals(actual);
    }

    /** Returns the exact words indicating production, excluding plain title/brand mentions. */
    public Optional<String> sourceIn(String question) {
        var matches = name.matcher(question);
        while (matches.find()) {
            var relation = RELATION.matcher(question).region(matches.end(), question.length());
            if (relation.lookingAt()) return Optional.of(question.substring(matches.start(), relation.end()));
        }
        return Optional.empty();
    }
}
