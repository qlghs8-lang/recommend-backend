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
    @Test void detailCarriesTheNewestActiveStateInsteadOfTheOlderTargetConditions(){
        var old=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of());
        var latest=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"drama","드라마",List.of());
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(reference(2,1)));
        for(var active:List.of(List.<RecommendationConstraint>of(),List.of(latest))){
            var context=List.of(new AiMessage(AiMessage.Role.USER,"코미디 탐색"),new AiMessage(AiMessage.Role.ASSISTANT,"오래된 외부 후보",List.of(),List.of(first),List.of(old)),
                    new AiMessage(AiMessage.Role.USER,"최신 필터 변경"),new AiMessage(AiMessage.Role.ASSISTANT,"최신 상태",List.of(),List.of(),active),new AiMessage(AiMessage.Role.USER,"아까 외부 작품 상세"));
            var result=router.reply(7,context);assertNotNull(result.provenance());assertTrue(result.provenance().conditionOnly());assertEquals(active,result.provenance().conditions());
            assertEquals("아까 외부 작품 상세",result.provenance().request());assertTrue(result.provenance().works().isEmpty());assertNull(result.provenance().positiveHistory());
            assertEquals(List.of(first),result.externalReferences());assertTrue(result.contentIds().isEmpty());assertFalse(result.catalogGrounded());
        }
        verify(external,times(2)).detail(eq(first),anyString(),any());verifyNoMoreInteractions(external);verifyNoInteractions(catalog,reader,rec);
    }
    @Test void legacyTextAndAnUnresolvedDetailDoNotAcquireAnInventedConditionCheckpoint(){
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(reference(1,1)));
        assertNull(router.reply(7,context(List.of(first))).provenance());
        var active=List.of(new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"comedy","코미디",List.of()));
        var context=List.of(new AiMessage(AiMessage.Role.USER,"코미디 탐색"),new AiMessage(AiMessage.Role.ASSISTANT,"외부 후보",List.of(),List.of(first),active),new AiMessage(AiMessage.Role.USER,"그 작품 상세"));
        doReturn(new ChatResponse("대상을 확인하지 못했어요",null,false)).when(external).detail(eq(first),anyString(),any());
        var result=router.reply(7,context);assertNull(result.provenance());assertTrue(result.externalReferences().isEmpty());verifyNoInteractions(catalog,reader,rec);
    }
    @Test void externalAmbiguityAndOutOfRangeOfferKnownPositionsWithoutTitleIdOrNewSlots(){
        for(int position:List.of(0,3)){
            when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(reference(1,position)));
            var result=router.reply(7,context(List.of(first,second)));
            assertTrue(result.message().contains("TMDB 외부 작품이 2개"));assertTrue(result.message().contains("1~2번째"));assertFalse(result.message().contains("제목"));assertFalse(result.message().contains("ID"));
            assertFalse(result.catalogGrounded());assertTrue(result.contentIds().isEmpty());assertTrue(result.externalReferences().isEmpty());assertNull(result.provenance());
        }
        verifyNoInteractions(external,catalog,reader,rec);
    }
    @Test void clarificationHasNoSlotsAndCorrectionMustStillReferenceTheOriginalAnswer(){
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(reference(1,3)));var original=context(List.of(first,second));var recovery=router.reply(7,original);
        var next=new ArrayList<>(original);next.add(new AiMessage(AiMessage.Role.ASSISTANT,recovery.message()));next.add(new AiMessage(AiMessage.Role.USER,"그 답변의 두 번째 상세"));
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(reference(1,2)));assertTrue(router.reply(7,next).externalReferences().isEmpty());verifyNoInteractions(external);
        when(client.classify(anyList(),any())).thenReturn(ChatPlan.single(reference(2,2)));assertEquals(List.of(second),router.reply(7,next).externalReferences());
        verify(external,times(1)).detail(eq(second),eq("그 답변의 두 번째 상세"),any());verifyNoMoreInteractions(external);verifyNoInteractions(catalog,reader,rec);
    }
}
