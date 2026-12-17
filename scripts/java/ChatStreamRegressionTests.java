import java.nio.file.*;
import java.io.PrintWriter;
import java.util.*;
import org.junit.platform.engine.discovery.DiscoverySelectors;
import org.junit.platform.launcher.core.LauncherDiscoveryRequestBuilder;
import org.junit.platform.launcher.core.LauncherFactory;
import org.junit.platform.launcher.listeners.SummaryGeneratingListener;
import tools.jackson.databind.json.JsonMapper;

/** Fixed local regression set. Never discovers live/evaluation test classes. */
public final class ChatStreamRegressionTests {
    public static void main(String[] args) throws Exception {
        var builder=LauncherDiscoveryRequestBuilder.request();
        for(String name:List.of(
                "service.ChatCompoundTest",
                "service.CatalogRationaleTest", "service.CatalogRecommendationsTest",
                "service.ChatContentLinksTest", "service.ChatInteractionReaderTest", "service.ChatPersonalizationTest",
                "service.ExternalOttEnrichmentTest", "service.ExternalResearchEnrichmentTest",
                "service.OttDetailEnrichmentTest", "service.OttDetailRouterTest", "service.RecommendationMediaTest",
                "service.ReviewedMetadataSearchTest", "service.TitleBoundaryTest", "service.TopicRecommendationTest",
                "service.WebResearchDetailEnrichmentTest",
                "service.ChatDiagnosticsTest", "service.ConversationPersistenceTest", "service.GroundedConversationTest", "service.ChatRouterTest", "service.ConditionContextTest", "domain.RecommendationProvenanceTest", "domain.ExternalWorkReferenceTest", "service.ExternalDiscoveryEnrichmentTest", "service.ResponsePresentationTest",
                "service.DialogueBoundaryTest", "service.RecoveryBoundaryTest", "service.TrendingDiscoveryTest", "service.TrendingConversationTest", "config.ResearchClassifierInstructionsTest",
                "service.ExternalTitleRouterTest", "service.ExternalTitleLookupTest", "tmdb.TmdbTitleQueryTest", "service.ExternalDiscoveryRouterTest", "service.ExternalFollowupRouterTest", "service.ExternalConditionConversationTest",
                "tmdb.TmdbHttpClientTest", "tmdb.TmdbCatalogToolTest", "tmdb.TmdbConfigRepositoryTest", "tmdb.CatalogCoverageTest",
                "service.CatalogDetailsTest", "service.CatalogDetailEnrichmentTest", "service.TmdbDetailRouterTest", "controller.CatalogCoverageApiTest",
                "service.CatalogToolServiceTest", "service.ChatServiceTest", "controller.ChatApiTest",
                "service.CatalogRetrieverTest", "service.CatalogSearchQueryTest", "service.CatalogExcerptTest", "service.CatalogRerankerTest", "service.RecommendationCriteriaTest", "service.ClassifierPlanTest", "service.ChatPlanTest",
                "service.QualityPolicyAuditTest", "config.ConversationAcceptanceTest", "config.DurationClarificationTest",
                "config.ClarificationReasonTest", "config.TitleBoundaryPlanTest", "config.QualitativeComparisonTest",
                "config.ExplanationPlanTest", "config.ComparisonPlanRegressionTest" ,
                "config.OpenAiClientTest", "config.AiConfigTest"))
            builder.selectors(DiscoverySelectors.selectClass("com.example.recommend.chat."+name));
        builder.selectors(DiscoverySelectors.selectMethod("com.example.recommend.chat.config.TopicRecommendationLiveTest",
                "fixedTopicContractsParseAndRejectMissingThemesOrUnverifiableExampleSubstitutions"));
        // The chat suite can run without the optional local deployment demo sources.
        for (String name : List.of("controller.HealthControllerTest", "demo.DemoDataSeederTest")) {
            String qualified = "com.example.recommend." + name;
            if (ChatStreamRegressionTests.class.getClassLoader().getResource(qualified.replace('.', '/') + ".class") != null)
                builder.selectors(DiscoverySelectors.selectClass(qualified));
        }
        var listener=new SummaryGeneratingListener();var launcher=LauncherFactory.create();
        launcher.registerTestExecutionListeners(listener);launcher.execute(builder.build());
        var summary=listener.getSummary();summary.printTo(new PrintWriter(System.out));
        summary.printFailuresTo(new PrintWriter(System.out));
        Files.writeString(Path.of(args[0]),JsonMapper.builder().build().writeValueAsString(Map.of(
                "found",summary.getTestsFoundCount(),"passed",summary.getTestsSucceededCount(),
                "failed",summary.getTestsFailedCount(),"skipped",summary.getTestsSkippedCount(),
                "containersFailed",summary.getContainersFailedCount())));
        if(summary.getTestsFoundCount()==0 || summary.getTestsFailedCount()>0 || summary.getContainersFailedCount()>0
                || summary.getTestsAbortedCount()>0 || summary.getTestsSkippedCount()>0)System.exit(1);
    }
}
