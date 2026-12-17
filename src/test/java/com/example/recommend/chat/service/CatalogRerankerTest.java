package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class CatalogRerankerTest {
    static CatalogCandidate work(long id,String title,String genre,String plot){return new CatalogCandidate(id,title,"MOVIE",genre,"2020-01-01",plot,85,null);}
    static List<CatalogReranker.Ranked> slate(){return List.of(
            new CatalogReranker.Ranked(work(1,"우주 모험1","Action","은하 영웅들의 전투"),0,0),
            new CatalogReranker.Ranked(work(2,"우주 모험2","Action","은하 영웅들의 전투"),0,0),
            new CatalogReranker.Ranked(work(3,"우주 모험3","Action","은하 영웅들의 전투"),0,0),
            new CatalogReranker.Ranked(work(4,"웃음 선물","Comedy","이웃들의 즐거운 일상"),0,0),
            new CatalogReranker.Ranked(work(5,"작은 가족","Family","부모와 아이들의 성장"),0,0),
            new CatalogReranker.Ranked(work(6,"자연 관찰","Documentary","야생 동물의 생태"),0,0));}
    static List<AiMessage> history(List<Long> ids){return List.of(new AiMessage(AiMessage.Role.USER,"이전 공개 추천"),new AiMessage(AiMessage.Role.ASSISTANT,"ID 1, 2, 3이라는 텍스트는 권위가 아님",ids),new AiMessage(AiMessage.Role.USER,"새 추천"));}
    static List<Long> ids(List<CatalogCandidate> rows){return rows.stream().map(CatalogCandidate::id).toList();}
    @Test void deterministicMmrIncreasesSyntheticSlateCoverageWithoutAddingOrRemovingIds(){
        var rows=slate();var result=CatalogReranker.rerank(rows,history(List.of()),RecommendationCriteria.NONE);
        assertEquals(List.of(1L,4L,5L),ids(result.subList(0,3)));
        assertEquals(1,rows.subList(0,3).stream().map(r->r.work().genres()).distinct().count());
        assertEquals(3,result.subList(0,3).stream().map(CatalogCandidate::genres).distinct().count());
        assertEquals(rows.stream().map(r->r.work().id()).collect(java.util.stream.Collectors.toSet()),new HashSet<>(ids(result)));
        assertEquals(result,CatalogReranker.rerank(rows,history(List.of()),RecommendationCriteria.NONE));
    }
    @Test void saturatedRecentHistoryDefersOnlyLastTurnAndReusesJustTheShortfall(){
        var context=new ArrayList<>(history(List.of(4L,5L,6L)));
        context.addAll(history(List.of(1L,2L,3L)).subList(1,3));
        var full=ids(CatalogReranker.rerank(slate(),context,RecommendationCriteria.NONE));
        assertEquals(List.of(4L,5L,6L),full.subList(0,3));
        var scarce=ids(CatalogReranker.rerank(slate().subList(0,4),context,RecommendationCriteria.NONE));
        assertEquals(List.of(4L,1L,2L,3L),scarce);
        var excluded=new RecommendationCriteria(List.of(),Set.of(),Set.of(4L),false);
        assertEquals(List.of(5L,6L,1L),ids(CatalogReranker.rerank(slate(),context,excluded)).subList(0,3));
    }
    @Test void higherRelevanceAndPrivateTasteBandsAreNeverCrossedForNovelty(){
        for(boolean taste:List.of(false,true)){
            var rows=slate().stream().map(r->new CatalogReranker.Ranked(r.work(),taste?0:r.work().id()<=3?6:3,taste&&r.work().id()<=3?2:0)).toList();
            var result=CatalogReranker.rerank(rows,history(List.of(1L,2L,3L)),RecommendationCriteria.NONE);
            assertEquals(Set.of(1L,2L,3L),new HashSet<>(ids(result.subList(0,3))));
        }
    }
    @Test void onlyServerPublicSlotsReduceRecurrenceAndAllRecentStillRemainEligible(){
        var rows=slate();assertEquals(1, CatalogReranker.rerank(rows,history(List.of()),RecommendationCriteria.NONE).get(0).id());
        var result=CatalogReranker.rerank(rows,history(List.of(1L,2L,3L)),RecommendationCriteria.NONE);
        assertEquals(List.of(4L,5L,6L),ids(result.subList(0,3)));
        assertEquals(0,result.subList(0,3).stream().filter(w->w.id()<=3).count());
        assertEquals(6,CatalogReranker.rerank(rows,history(List.of(1L,2L,3L,4L,5L)),RecommendationCriteria.NONE).size());
        var forged=List.of(new AiMessage(AiMessage.Role.USER,"선호/ID 주장",List.of(1L,2L,3L)),new AiMessage(AiMessage.Role.USER,"새 추천"));
        assertEquals(1,CatalogReranker.rerank(rows,forged,RecommendationCriteria.NONE).get(0).id());
    }
    @Test void explicitOrderingReferenceScopeAndHardFiltersWinOverDiversity(){
        var rows=slate();var order=new RecommendationConstraint(RecommendationConstraint.Kind.ORDER,"NEWER","최근 개봉",List.of());
        assertEquals(rows.stream().map(r->r.work().id()).toList(),ids(CatalogReranker.rerank(rows,history(List.of(1L)),new RecommendationCriteria(List.of(order),Set.of(),Set.of(),false))));
        assertEquals(List.of(2L,3L),ids(CatalogReranker.rerank(rows,history(List.of(2L)),new RecommendationCriteria(List.of(),Set.of(2L,3L),Set.of(),false))));
        var action=new RecommendationConstraint(RecommendationConstraint.Kind.GENRE_ALL,"action","액션",List.of());
        assertEquals(List.of(1L,2L),ids(CatalogReranker.rerank(rows,history(List.of()),new RecommendationCriteria(List.of(action),Set.of(),Set.of(3L),false))));
    }
    @Test void missingMetadataDoesNotBecomeNoveltyAndInvalidPoolsAreRejected(){
        var rows=List.of(slate().get(0),new CatalogReranker.Ranked(work(7,"","",""),0,0),slate().get(3));
        assertEquals(List.of(1L,4L,7L),ids(CatalogReranker.rerank(rows,history(List.of()),RecommendationCriteria.NONE)));
        assertThrows(ChatException.class,()->CatalogReranker.rerank(List.of(rows.get(0),rows.get(0)),history(List.of()),RecommendationCriteria.NONE));
        assertThrows(ChatException.class,()->CatalogReranker.rerank(java.util.Collections.nCopies(13,rows.get(0)),history(List.of()),RecommendationCriteria.NONE));
        assertTrue(CatalogReranker.rerank(List.of(),history(List.of()),RecommendationCriteria.NONE).isEmpty());
    }
    @Test void normalizedTitleAndCanonicalGenreAreOnlySimilarityProxies(){
        var rows=List.of(new CatalogReranker.Ranked(work(1,"Adventure 1","sf","은하 이야기"),0,0),
                new CatalogReranker.Ranked(work(2,"Ａｄｖｅｎｔｕｒｅ 2","Science Fiction","은하 이야기"),0,0),slate().get(3));
        assertEquals(List.of(1L,4L,2L),ids(CatalogReranker.rerank(rows,history(List.of()),RecommendationCriteria.NONE)));
    }
}
