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
    @Test void confirmedTitleCandidatesKeepLatestFiltersOrderAndUsageWithoutOverwritingExistingState() {
        var genre=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        var one=new com.example.recommend.chat.domain.ExternalWorkReference(com.example.recommend.chat.tmdb.TmdbMetadata.Media.MOVIE,7,"public title",java.time.LocalDate.of(2020,1,1));
        var two=new com.example.recommend.chat.domain.ExternalWorkReference(one.media(),9,one.title(),java.time.LocalDate.of(2021,1,1));
        String question="public title 알아?";var miss=new ChatResponse("카탈로그 없음",null,false);
        doAnswer(call->{((TurnBudget)call.getArgument(1)).consume(new ChatResponse.Usage(10,3,13));return ChatPlan.single(intent);}).when(client).classify(anyList(),any(TurnBudget.class));
        doReturn(external).when(provider).getIfAvailable();doReturn(miss).when(details).reply(any(),anyString(),any());
        for(var filters:List.of(List.of(genre),List.<RecommendationConstraint>of()))for(var refs:List.of(List.of(one),List.of(one,two))) {
            var context=List.of(new AiMessage(AiMessage.Role.USER,"조건 설정"),new AiMessage(AiMessage.Role.ASSISTANT,"검증 조건",List.of(),List.of(),filters),new AiMessage(AiMessage.Role.USER,question));
            doReturn(new ChatResponse("원 외부 안내",null,false,List.of(),null,refs)).when(external).lookupTitle(eq(miss),any(),eq(question),any());
            var result=router.reply(7,context);assertEquals("원 외부 안내",result.message());assertEquals(refs,result.externalReferences());assertFalse(result.catalogGrounded());assertTrue(result.contentIds().isEmpty());
            assertEquals(filters,result.provenance().conditions());assertTrue(result.provenance().carriedConditions());assertTrue(result.provenance().conditionOnly());assertEquals(question,result.provenance().request());assertEquals(13,result.usage().totalTokens());
        }
        var existing=com.example.recommend.chat.domain.RecommendationProvenance.conditionState(question,List.of());
        doReturn(new ChatResponse("기존 상태",null,false,List.of(),existing,List.of(one))).when(external).lookupTitle(eq(miss),any(),eq(question),any());
        assertSame(existing,router.reply(7,List.of(new AiMessage(AiMessage.Role.USER,question))).provenance());
        verify(client,times(5)).classify(anyList(),any());verifyNoMoreInteractions(client);verify(details,times(5)).reply(any(),eq(question),any());verifyNoMoreInteractions(details);
        verify(external,times(5)).lookupTitle(eq(miss),any(),eq(question),any());verifyNoMoreInteractions(external);
    }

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
    @Test void explicitPresentationKeepsTheExistingTitleLookupAndSameTurnBudget(){
        String question="public title 줄거리만 짧게";
        var presentation=new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,false,"줄거리만 짧게");
        when(client.classify(anyList(),any())).thenReturn(new ChatPlan(List.of(intent),false,List.of(),null,null,null,presentation));
        when(provider.getIfAvailable()).thenReturn(external);var miss=new ChatResponse("없음",null,false);
        when(details.reply(any(),eq(question),any())).thenAnswer(call->{assertSame(presentation,((TurnBudget)call.getArgument(2)).presentation());return miss;});
        when(external.lookupTitle(eq(miss),any(),eq(question),any())).thenAnswer(call->{assertSame(presentation,((TurnBudget)call.getArgument(3)).presentation());return new ChatResponse("외부 표시 자료",null,false);});
        assertEquals("외부 표시 자료",router.reply(7,List.of(new AiMessage(AiMessage.Role.USER,question))).message());
        verify(client,times(1)).classify(anyList(),any());verifyNoMoreInteractions(client);verify(external,times(1)).lookupTitle(eq(miss),any(),eq(question),any());verifyNoMoreInteractions(external);
    }
    @Test void presentationStillKeepsRegisteredAndAmbiguousCatalogMatchesAheadOfExternalLookup(){
        var presentation=new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,true,"줄거리만 짧게 스포일러 없이");
        when(client.classify(anyList(),any())).thenReturn(new ChatPlan(List.of(intent),false,List.of(),null,null,null,presentation));
        for(var ids:List.of(List.of(1L),List.of(1L,2L))){
            when(details.reply(any(),anyString(),any())).thenReturn(new ChatResponse("등록 자료",null,true,ids));
            assertEquals(ids,router.reply(7,List.of(new AiMessage(AiMessage.Role.USER,"public title 줄거리만 짧게 스포일러 없이"))).contentIds());
        }
        verifyNoInteractions(provider,external);
    }
}
