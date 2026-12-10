package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.ObjectProvider;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class TmdbDetailRouterTest {
    AiClient ai=mock(AiClient.class);CatalogRecommendations recommendations=mock(CatalogRecommendations.class);
    ChatInteractionReader reader=mock(ChatInteractionReader.class);CatalogDetails details=mock(CatalogDetails.class);
    CatalogDetailEnrichment enrichment=mock(CatalogDetailEnrichment.class);
    @SuppressWarnings("unchecked") ObjectProvider<CatalogDetailEnrichment> provider=mock(ObjectProvider.class);
    ChatResponse base=new ChatResponse("DB 원문",new ChatResponse.Usage(0,0,0),true,List.of(42L));
    ChatRouter router(){when(provider.getIfAvailable()).thenReturn(enrichment);when(enrichment.enabled()).thenReturn(true);return new ChatRouter(ai,recommendations,reader,details,new AiProperties(),provider);}

    @Test void validatesCatalogAgainAfterSupplementWithoutRepeatingEnrichment() {
        var intent=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,42L,null);
        when(ai.classify(anyList(),any())).thenReturn(ChatPlan.single(intent));when(details.reply(any(),anyString(),any())).thenReturn(base);
        var added=new ChatResponse("DB 원문 + TMDB",base.usage(),false,List.of(42L));
        var proof=new CatalogDetailEnrichment.Supplement(added,true,null);
        when(enrichment.supplement(eq(base),eq("ID 42 감독"),any())).thenReturn(proof);
        var result=router().reply(1,List.of(new AiMessage(AiMessage.Role.USER,"ID 42 감독")));
        assertEquals(added.message(),result.message());assertFalse(result.catalogGrounded());
        var order=inOrder(details,enrichment);order.verify(details).reply(any(),anyString(),any());
        order.verify(enrichment).supplement(eq(base),anyString(),any());order.verify(enrichment).verify(eq(proof),any());
        order.verify(details).reply(any(),anyString(),any());verify(enrichment,times(1)).supplement(any(),anyString(),any());
        verifyNoInteractions(recommendations,reader);
    }
    @Test void originalReferenceQuestionSurvivesSyntheticServerIdResolution() {
        var intent=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,null);
        when(ai.classify(anyList(),any())).thenReturn(ChatPlan.single(intent));when(details.reply(any(),anyString(),any())).thenReturn(base);
        when(enrichment.supplement(eq(base),eq("그 작품 감독은?"),any())).thenReturn(new CatalogDetailEnrichment.Supplement(base,true,null));
        router().reply(1,List.of(new AiMessage(AiMessage.Role.USER,"작품 추천"),new AiMessage(AiMessage.Role.ASSISTANT,"추천",List.of(42L)),new AiMessage(AiMessage.Role.USER,"그 작품 감독은?")));
        verify(enrichment).supplement(eq(base),eq("그 작품 감독은?"),any());verify(details,times(2)).reply(any(),eq("ID 42"),any());
    }
    @Test void postLookupCatalogChangeBlocksAnswerInsteadOfSavingStaleSupplement() {
        when(ai.classify(anyList(),any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,42L,null)));
        when(details.reply(any(),anyString(),any())).thenReturn(base,new ChatResponse("DB 변경",base.usage(),true,List.of(42L)));
        when(enrichment.supplement(any(),anyString(),any())).thenReturn(new CatalogDetailEnrichment.Supplement(base,true,null));
        assertThrows(ChatException.class,()->router().reply(1,List.of(new AiMessage(AiMessage.Role.USER,"ID 42 감독"))));
    }
}
