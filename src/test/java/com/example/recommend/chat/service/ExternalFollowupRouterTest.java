package com.example.recommend.chat.service;
import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.tmdb.TmdbMetadata;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.ObjectProvider;
import java.time.LocalDate;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ExternalFollowupRouterTest {
    AiClient client=mock(AiClient.class);CatalogRecommendations rec=mock(CatalogRecommendations.class);ChatInteractionReader reader=mock(ChatInteractionReader.class);CatalogDetails catalog=mock(CatalogDetails.class);ExternalDiscoveryEnrichment external=mock(ExternalDiscoveryEnrichment.class);
    @SuppressWarnings("unchecked") ObjectProvider<ExternalDiscoveryEnrichment> provider=mock(ObjectProvider.class);
    ExternalWorkReference first=new ExternalWorkReference(TmdbMetadata.Media.TV,7,"첫 외부",LocalDate.of(2020,1,1)),second=new ExternalWorkReference(TmdbMetadata.Media.TV,8,"둘 외부",LocalDate.of(2021,1,1));
    ChatRouter router=new ChatRouter(client,rec,reader,catalog,new AiProperties(),null,null,null,provider);
    @BeforeEach void start(){when(provider.getIfAvailable()).thenReturn(external);when(external.detail(any(),anyString(),any())).thenAnswer(c->{ExternalWorkReference selected=c.getArgument(0);return new ChatResponse("외부 상세",null,false,List.of(),null,List.of(selected));});}
    ChatIntent reference(int turn,int pos){return new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,turn,pos,null);}
    List<AiMessage> context(List<ExternalWorkReference> refs){return List.of(new AiMessage(AiMessage.Role.USER,"공개 검색"),new AiMessage(AiMessage.Role.ASSISTANT,"URL/제목은 참조로 파싱하지 않음",List.of(),refs),new AiMessage(AiMessage.Role.USER,"두 번째 상세"));}
    @Test void serverStoredOrdinalResolvesOnlyExternalIdentityAndPreservesReferenceInResponse(){
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(reference(1,2)));var result=router.reply(7,context(List.of(first,second)));
        assertEquals(List.of(second),result.externalReferences());assertTrue(result.contentIds().isEmpty());verify(external).detail(eq(second),eq("두 번째 상세"),any());verifyNoInteractions(rec,reader,catalog);
    }
    @Test void ambiguousOutOfRangeAndTextOnlySlotsCannotFetch(){
        for(var intent:List.of(reference(1,0),reference(1,3),reference(2,1))){when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(intent));assertTrue(router.reply(7,context(List.of(first,second))).externalReferences().isEmpty());}
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(reference(1,1)));router.reply(7,context(List.of()));verifyNoInteractions(external,rec,reader,catalog);
    }
    @Test void singleResultSupportsThatWorkAndTurnCountDoesNotSkipAssistantMessages(){
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(reference(1,0)));assertEquals(List.of(first),router.reply(7,context(List.of(first))).externalReferences());
        clearInvocations(external);var context=new ArrayList<>(context(List.of(first)));context.set(2,new AiMessage(AiMessage.Role.USER,"감사"));context.add(new AiMessage(AiMessage.Role.ASSISTANT,"안내"));context.add(new AiMessage(AiMessage.Role.USER,"이전 작품"));
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(reference(2,0)));assertEquals(List.of(first),router.reply(7,context).externalReferences());
    }
    @Test void externalRationaleAndCompoundAreClarifiedBeforeAnyOtherOperation(){
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(new ChatIntent(ChatIntent.Route.RATIONALE,ChatIntent.Media.ANY,null,null,null,1,1,null)));router.reply(7,context(List.of(first)));
        var context=context(List.of(first));String q="두 번째 상세";
        when(client.classify(anyList(),any())).thenReturn(new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,q),new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,null,null,1,1,q)),true));
        router.reply(7,context);verifyNoInteractions(external,catalog,reader,rec);
    }
}
