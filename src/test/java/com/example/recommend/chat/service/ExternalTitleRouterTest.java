package com.example.recommend.chat.service;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.ObjectProvider;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalTitleRouterTest {
    AiClient client=mock(AiClient.class);CatalogDetails details=mock(CatalogDetails.class);ExternalDiscoveryEnrichment external=mock(ExternalDiscoveryEnrichment.class);
    @SuppressWarnings("unchecked") ObjectProvider<ExternalDiscoveryEnrichment> provider=mock(ObjectProvider.class);
    ChatRouter router=new ChatRouter(client,mock(CatalogRecommendations.class),mock(ChatInteractionReader.class),details,new AiProperties(),null,null,null,provider);
    ChatIntent intent=new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,"public title",null,null);
    @Test void standaloneCatalogMissReachesExternalLookupAndPreservesUsage(){
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(intent));when(provider.getIfAvailable()).thenReturn(external);
        var miss=new ChatResponse("없음",null,false);when(details.reply(any(),anyString(),any())).thenReturn(miss);when(external.lookupTitle(eq(miss),any(),anyString(),any())).thenReturn(new ChatResponse("외부 자료",null,false));
        assertEquals("외부 자료",router.reply(7,List.of(new AiMessage(AiMessage.Role.USER,"public title 알아?"))).message());verify(external).lookupTitle(eq(miss),any(),eq("public title 알아?"),any());
    }
    @Test void registeredAndAmbiguousCatalogMatchesKeepPriority(){
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(intent));when(provider.getIfAvailable()).thenReturn(external);
        for(var ids:List.of(List.of(1L),List.of(1L,2L))){when(details.reply(any(),anyString(),any())).thenReturn(new ChatResponse("등록 자료",null,true,ids));assertEquals(ids,router.reply(7,List.of(new AiMessage(AiMessage.Role.USER,"public title 알아?"))).contentIds());}
        verify(external,never()).lookupTitle(any(),any(),anyString(),any());
    }
}
