package com.example.recommend.chat.service;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.domain.RecommendationProvenance;
import com.example.recommend.chat.tmdb.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.ObjectProvider;
import java.time.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalDiscoveryRouterTest {
    @Test void productionQuestionsRequireCreditsAndDoNotUseCatalogOrTitleMatches() {
        var client = mock(AiClient.class);
        var rec = mock(CatalogRecommendations.class);
        var reader = mock(ChatInteractionReader.class);
        var details = mock(CatalogDetails.class);
        var tool = mock(TmdbCatalogTool.class);
        @SuppressWarnings("unchecked") ObjectProvider<ExternalDiscoveryEnrichment> provider = mock(ObjectProvider.class);
        when(provider.getIfAvailable()).thenReturn(new ExternalDiscoveryEnrichment(tool));
        var router = new ChatRouter(client, rec, reader, details, new AiProperties(), null, null, null, provider);

        String disneyQuestion = "디즈니에서 만든 애니메이션 추천해줘";
        var mistakenTopic = new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC, "디즈니",
                "디즈니에서 만든 애니메이션", List.of("디즈니"));
        var disneyAnimation = studioWork(10, "합성 애니메이션", "애니메이션", Set.of(6125));
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,
                ChatIntent.Media.ANY)), false, List.of(mistakenTopic), null, ChatPlan.RecommendationMode.NEW, null));
        when(tool.discoverStudio(eq(ProductionStudio.DISNEY), eq(TmdbMetadata.Media.MOVIE), eq(true), any(), any()))
                .thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND, List.of(
                        studioWork(11, "디즈니 월드의 이야기", "애니메이션", Set.of(1)),
                        studioWork(12, "실사 영화", "드라마", Set.of(2)), disneyAnimation)));
        var disney = router.reply(7, List.of(new AiMessage(AiMessage.Role.USER, disneyQuestion)));
        assertEquals(List.of(10L), disney.externalReferences().stream().map(ref -> ref.tmdbId()).toList());
        assertTrue(disney.message().contains("TMDB 제작사: Walt Disney Animation Studios"));
        assertFalse(disney.message().contains("디즈니 월드의 이야기"));
        assertEquals(disney.provenance(), RecommendationProvenance.decode(disney.provenance().encode()));
        assertTrue(disney.contentIds().isEmpty());
        var disneyCard = disney.recommendation().works().get(0);
        assertEquals("합성 애니메이션", disneyCard.title());
        assertEquals(2020, disneyCard.year());
        assertTrue(disneyCard.reason().contains("Walt Disney Animation Studios"));
        assertEquals("합성 줄거리", disneyCard.overview());
        assertEquals("https://image.tmdb.org/t/p/w185/anim.jpg", disneyCard.posterUrl());
        assertEquals("https://www.themoviedb.org/movie/10", disneyCard.sourceUrl());

        var spoilerFree = new ResponsePresentation(1, ResponsePresentation.Focus.FULL, false, true, "스포일러 없이");
        var disneyStudio = new RecommendationConstraint(RecommendationConstraint.Kind.STUDIO, "DISNEY", "디즈니에서 만든", List.of());
        var animationGenre = new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL, "animation", "애니메이션", List.of());
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,
                ChatIntent.Media.ANY)), false, List.of(disneyStudio, animationGenre), null, ChatPlan.RecommendationMode.NEW, null, spoilerFree));
        var spoilerSafe = router.reply(7, List.of(new AiMessage(AiMessage.Role.USER, disneyQuestion + " 스포일러 없이")));
        assertNull(spoilerSafe.recommendation().works().get(0).overview());
        assertTrue(spoilerSafe.recommendation().note().contains("원문 줄거리는 생략"));
        assertFalse(spoilerSafe.message().contains("합성 줄거리"));

        String marvelQuestion = "마블에서 만든 영화 추천해줘";
        var marvel = new RecommendationConstraint(RecommendationConstraint.Kind.STUDIO, "MARVEL", "마블에서 만든", List.of());
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,
                ChatIntent.Media.ANY)), false, List.of(marvel), null, ChatPlan.RecommendationMode.NEW, null));
        when(tool.discoverStudio(eq(ProductionStudio.MARVEL), eq(TmdbMetadata.Media.MOVIE), eq(false), any(), any()))
                .thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.FOUND, List.of(
                        studioWork(21, "캡틴 마블", "액션", Set.of()), studioWork(20, "제목에 회사 이름이 없는 작품", "액션", Set.of(420)))));
        var response = router.reply(7, List.of(new AiMessage(AiMessage.Role.USER, marvelQuestion)));
        assertEquals(List.of(20L), response.externalReferences().stream().map(ref -> ref.tmdbId()).toList());
        assertTrue(response.message().contains("TMDB 제작사: Marvel Studios"));
        assertFalse(response.message().contains("캡틴 마블"));
        assertFalse(response.catalogGrounded());
        assertNull(response.recommendation().works().get(0).posterUrl());

        when(tool.discoverStudio(eq(ProductionStudio.MARVEL), any(), eq(false), any(), any()))
                .thenReturn(new TmdbCatalogTool.TitleSearch(TmdbHttpClient.Status.TIMEOUT, List.of()));
        var unavailable = router.reply(7, List.of(new AiMessage(AiMessage.Role.USER, marvelQuestion)));
        assertTrue(unavailable.message().contains("제작 정보를 확인하기 어려워요"));
        assertTrue(unavailable.externalReferences().isEmpty());
        verify(tool,times(2)).discoverStudio(eq(ProductionStudio.DISNEY), eq(TmdbMetadata.Media.MOVIE), eq(true), any(), eq(Duration.ofSeconds(5)));
        verify(tool, times(2)).discoverStudio(eq(ProductionStudio.MARVEL), eq(TmdbMetadata.Media.MOVIE), eq(false), any(), eq(Duration.ofSeconds(5)));
        verifyNoMoreInteractions(tool);
        verifyNoInteractions(rec, reader, details);
    }

    private static TmdbMetadata studioWork(long id, String title, String genre, Set<Integer> companies) {
        return new TmdbMetadata(TmdbMetadata.Media.MOVIE, id, title, title, "합성 줄거리", false,
                LocalDate.of(2020, 1, 1), List.of(genre), 90, List.of(), id == 10 ? "/anim.jpg" : null, List.of(), List.of(), List.of(),
                false, "FEATURE", "https://www.themoviedb.org/movie/" + id, "ko-KR", Instant.EPOCH, companies);
    }

    @Test void namedProductionSearchDisplaysOnlyMoviesWithTheResolvedCompanyCredit() {
        var client = mock(AiClient.class);
        var rec = mock(CatalogRecommendations.class);
        var tool = mock(TmdbCatalogTool.class);
        @SuppressWarnings("unchecked") ObjectProvider<ExternalDiscoveryEnrichment> provider = mock(ObjectProvider.class);
        when(provider.getIfAvailable()).thenReturn(new ExternalDiscoveryEnrichment(tool));
        var router = new ChatRouter(client, rec, mock(ChatInteractionReader.class), mock(CatalogDetails.class),
                new AiProperties(), null, null, null, provider);

        var legacyTopic = new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC, "소니", "소니", List.of("소니"));
        var intent = new ChatIntent(ChatIntent.Route.RECOMMEND, ChatIntent.Media.ANY);
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(intent), false, List.of(legacyTopic), null,
                ChatPlan.RecommendationMode.NEW, null));
        when(tool.discoverNamedStudio(eq("소니"), eq(TmdbMetadata.Media.MOVIE), eq(false), any(), any()))
                .thenReturn(new TmdbCatalogTool.StudioSearch(TmdbHttpClient.Status.FOUND, Map.of(34, "Sony Pictures"), List.of(
                        studioWork(39, "소니 제목만 일치", "액션", Set.of(77)),
                        studioWork(40, "제작사 확인 영화", "액션", Set.of(34)))));
        var sony = router.reply(7, List.of(new AiMessage(AiMessage.Role.USER, "소니에서 만든 영화 추천해줘")));
        assertEquals(List.of(40L), sony.externalReferences().stream().map(ref -> ref.tmdbId()).toList());
        assertTrue(sony.message().contains("TMDB 제작사: Sony Pictures"));
        assertFalse(sony.message().contains("소니 제목만 일치"));
        assertEquals(sony.provenance(), RecommendationProvenance.decode(sony.provenance().encode()));
        assertTrue(sony.contentIds().isEmpty());

        var company = new RecommendationConstraint(RecommendationConstraint.Kind.STUDIO, "Orbit A24", "Orbit A24가 제작한", List.of());
        when(client.classify(anyList(), any())).thenReturn(new ChatPlan(List.of(intent), false, List.of(company), null,
                ChatPlan.RecommendationMode.NEW, null));
        when(tool.discoverNamedStudio(eq("Orbit A24"), eq(TmdbMetadata.Media.MOVIE), eq(false), any(), any()))
                .thenReturn(new TmdbCatalogTool.StudioSearch(TmdbHttpClient.Status.AMBIGUOUS, Map.of(), List.of()));
        var ambiguous = router.reply(7, List.of(new AiMessage(AiMessage.Role.USER, "Orbit A24가 제작한 영화 추천해줘")));
        assertTrue(ambiguous.message().contains("제작사가 여러 곳"));
        assertTrue(ambiguous.externalReferences().isEmpty());
        assertThrows(ChatException.class, () -> new RecommendationConstraint(RecommendationConstraint.Kind.STUDIO,
                "Sony Pictures", "소니에서 만든", List.of()));
        verifyNoInteractions(rec);
    }

    @Test void presentationReachesOrdinaryDiscoveryWithTheSameValidatedPlanButDoesNotEnablePrivateFallback(){
        var client=mock(AiClient.class);var rec=mock(CatalogRecommendations.class);var reader=mock(ChatInteractionReader.class);var details=mock(CatalogDetails.class);var discovery=mock(ExternalDiscoveryEnrichment.class);
        @SuppressWarnings("unchecked") ObjectProvider<ExternalDiscoveryEnrichment> provider=mock(ObjectProvider.class);when(provider.getIfAvailable()).thenReturn(discovery);
        var router=new ChatRouter(client,rec,reader,details,new AiProperties(),null,null,null,provider);String question="요리 한 편만 추천";
        var topic=new RecommendationConstraint(RecommendationConstraint.Kind.TOPIC,"요리","요리",List.of("요리"));var presentation=new ResponsePresentation(1,ResponsePresentation.Focus.FULL,true,false,"한 편만");
        var base=new ChatResponse("카탈로그 부족",null,false);var added=new ChatResponse("외부 표시",null,false);
        when(rec.reply(anyLong(),anyList(),anyBoolean(),any(),any())).thenAnswer(call->{assertSame(presentation,((TurnBudget)call.getArgument(3)).presentation());return base;});
        when(discovery.supplement(eq(base),any(),eq(question),any())).thenAnswer(call->{assertSame(presentation,((TurnBudget)call.getArgument(3)).presentation());assertEquals(List.of(topic),((RecommendationCriteria)call.getArgument(1)).constraints());return added;});
        when(client.classify(anyList(),any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY)),false,List.of(topic),null,ChatPlan.RecommendationMode.NEW,null,presentation));
        assertEquals("외부 표시",router.reply(7,List.of(new AiMessage(AiMessage.Role.USER,question))).message());verify(discovery,times(1)).supplement(eq(base),any(),eq(question),any());clearInvocations(discovery);
        when(client.classify(anyList(),any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.PERSONALIZED,ChatIntent.Media.ANY)),false,List.of(topic),null,ChatPlan.RecommendationMode.NEW,null,presentation));
        assertEquals("카탈로그 부족",router.reply(7,List.of(new AiMessage(AiMessage.Role.USER,question))).message());verifyNoInteractions(discovery,reader,details);
    }
    @Test void onlyOrdinaryRecommendationsCanUseExplicitExternalDiscovery(){
        var client=mock(AiClient.class);var rec=mock(CatalogRecommendations.class);var reader=mock(ChatInteractionReader.class);var details=mock(CatalogDetails.class);var discovery=mock(ExternalDiscoveryEnrichment.class);
        @SuppressWarnings("unchecked") ObjectProvider<ExternalDiscoveryEnrichment> provider=mock(ObjectProvider.class);when(provider.getIfAvailable()).thenReturn(discovery);
        var router=new ChatRouter(client,rec,reader,details,new AiProperties(),null,null,null,provider);
        var context=List.of(new AiMessage(AiMessage.Role.USER,"요리 추천"));var base=new ChatResponse("카탈로그 부족",null,false,List.of());var added=new ChatResponse("외부 제목 검색",null,false,List.of());
        when(rec.reply(anyLong(),anyList(),anyBoolean(),any(),any())).thenReturn(base);when(discovery.supplement(eq(base),any(),eq("요리 추천"),any())).thenReturn(added);
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY)));
        assertEquals("외부 제목 검색",router.reply(7,context).message());verify(discovery).supplement(eq(base),any(),eq("요리 추천"),any());clearInvocations(discovery);
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.PERSONALIZED,ChatIntent.Media.ANY)));
        assertEquals("카탈로그 부족",router.reply(7,context).message());verifyNoInteractions(discovery,reader,details);
    }
}
