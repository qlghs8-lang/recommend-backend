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
