package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.ObjectProvider;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class OttDetailRouterTest {
    AiClient ai=mock(AiClient.class);CatalogRecommendations recommendations=mock(CatalogRecommendations.class);
    ChatInteractionReader interactions=mock(ChatInteractionReader.class);CatalogDetails details=mock(CatalogDetails.class);
    CatalogDetailEnrichment tmdb=mock(CatalogDetailEnrichment.class);OttDetailEnrichment ott=mock(OttDetailEnrichment.class);
    ObjectProvider<CatalogDetailEnrichment> tmdbProvider=provider(tmdb);ObjectProvider<OttDetailEnrichment> ottProvider=provider(ott);
    ChatResponse base=new ChatResponse("DB",new ChatResponse.Usage(1,1,2),true,List.of(42L));
    CatalogDetailEnrichment.Supplement proof=new CatalogDetailEnrichment.Supplement(base,true,null);
    @SuppressWarnings("unchecked")static <T> ObjectProvider<T> provider(T value){var p=(ObjectProvider<T>)mock(ObjectProvider.class);when(p.getIfAvailable()).thenReturn(value);return p;}
    @BeforeEach void setup(){
        when(ai.classify(anyList(),any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,42L,null)));
        when(details.reply(any(),anyString(),any())).thenReturn(base);when(tmdb.enabled()).thenReturn(true);when(ott.enabled()).thenReturn(true);
        when(tmdb.supplement(any(),anyString(),any())).thenReturn(proof);when(ott.session()).thenReturn(new OttDetailEnrichment.Session());
        when(ott.supplement(any(),any(),anyString(),any(),any())).thenReturn(new OttDetailEnrichment.Supplement(base,true,true));
    }
    ChatRouter router(){return new ChatRouter(ai,recommendations,interactions,details,new AiProperties(),tmdbProvider,ottProvider);}
    @Test void allTmdbProofsAndCatalogFactsAreCheckedAfterWebWithoutFetchingAgain(){
        router().reply(1,List.of(new AiMessage(AiMessage.Role.USER,"ID 42 감독과 OTT")));
        var order=inOrder(tmdb,ott,details);order.verify(details).reply(any(),anyString(),any());
        order.verify(tmdb).supplement(any(),anyString(),any());order.verify(ott).supplement(any(),any(),eq("ID 42 감독과 OTT"),any(),any());
        order.verify(tmdb).verify(eq(proof),any());order.verify(details).reply(any(),anyString(),any());
        verify(tmdb,times(1)).supplement(any(),anyString(),any());verifyNoInteractions(recommendations,interactions);
    }
    @Test void changedTmdbMappingDuringWebStillBlocksWholeAnswer(){
        doThrow(ChatException.invalidResponse()).when(tmdb).verify(eq(proof),any());
        assertThrows(ChatException.class,()->router().reply(1,List.of(new AiMessage(AiMessage.Role.USER,"ID 42 OTT"))));
        verify(ott).supplement(any(),any(),anyString(),any(),any());
    }
    @Test void originalOttFollowupSurvivesServerIdReferenceResolution(){
        when(ai.classify(anyList(),any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null)));
        router().reply(1,List.of(new AiMessage(AiMessage.Role.USER,"추천"),new AiMessage(AiMessage.Role.ASSISTANT,"이 작품",List.of(42L)),new AiMessage(AiMessage.Role.USER,"그 작품 어디서 볼 수 있어?")));
        verify(ott).supplement(eq(base),eq(base),eq("그 작품 어디서 볼 수 있어?"),any(),any());verify(details,times(2)).reply(any(),eq("ID 42"),any());
    }
}
