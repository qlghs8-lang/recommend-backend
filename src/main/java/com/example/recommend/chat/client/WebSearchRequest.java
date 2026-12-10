package com.example.recommend.chat.client;

/** Chosen by server orchestration, not an endpoint or an instruction parsed from retrieved pages.
 * Metadata-only lookups have no web purpose: they belong to the catalog/TMDB path.
 */
public record WebSearchRequest(Purpose purpose, String question, OttWork work) {
    public WebSearchRequest(Purpose purpose, String question) { this(purpose, question, null); }
    public WebSearchRequest {
        if (purpose == null) throw new IllegalArgumentException("Web search requires a supported purpose");
    }

    /** Public server-resolved identity only; never a user profile, chat, or model-selected ID. */
    public record OttWork(String title, String media, String releaseDate) {
        public OttWork {
            if (title == null || title.isBlank() || title.length() > 255 || !java.util.Set.of("MOVIE","TV").contains(media))
                throw new IllegalArgumentException("Invalid OTT target");
            java.time.LocalDate.parse(releaseDate);
        }
    }

    public enum Purpose {
        OTT_KR("""
                Research streaming availability in South Korea only. Prefer the official provider's Korean page.
                Distinguish subscription, rental and purchase; identify region and the check date.
                A global page or search snippet alone does not establish Korean availability. Admit uncertainty.
                """),
        TREND_KR("""
                Research current South Korean box-office or public attention only, using dated primary charts
                or identified reliable reporting. State the metric, region and period. Distinguish admissions,
                revenue, platform rank and editorial attention; do not turn these into a universal ranking.
                """),
        REVIEW_KEYWORDS_KR("""
                Research keywords in Korean audience reviews from approved moderated review sources.
                Identify the source and sampling/date limitations. Summarize in your own words without spoilers.
                A few reviews are subjective sampled opinions, not representative audience consensus or plot facts.
                """);

        private final String instructions;
        Purpose(String instructions) { this.instructions = instructions; }
        String instructions() { return instructions; }
    }
}
