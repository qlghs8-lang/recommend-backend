package com.example.recommend.chat.service;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.ObjectProvider;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalDiscoveryRouterTest {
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
