package com.example.recommend.chat.service;
import com.example.recommend.chat.client.*;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
class ResponsePresentationTest {
    @Test void strictPlanChecksCurrentSourceBoundsAndDoesNotGrantOtherCapabilities() {
        var json=tools.jackson.databind.json.JsonMapper.builder().build();
        String wire="""
                {"composition":{"requests":[{"route":"RECOMMEND","mode":"NEW","media":"ANY","mediaSource":null}],"comparison":false,"splitAfter":null},"constraints":[],
                "presentation":{"count":1,"focus":"REASONS","brief":true,"spoilerFree":false,"source":"한 편만 짧게"}}
                """;
        var context=List.of(new AiMessage(AiMessage.Role.USER,"한 편만 짧게 추천"));
        var plan=ClassifierPlan.parseProvider(wire,context);
        assertEquals(1,plan.presentation().count());assertEquals(plan,ChatPlan.parse(json.writeValueAsString(plan)));
        for(String invalid:List.of(wire.replace("\"count\":1","\"count\":4"),wire.replace("\"count\":1","\"count\":1.5"),
                wire.replace("REASONS","SQL"),wire.replace("한 편만 짧게","이전 턴의 없는 표현"),wire.replace("\"brief\":true","\"brief\":true,\"userId\":99")))
            assertThrows(ChatException.class,()->ClassifierPlan.parseProvider(invalid,context));
        assertThrows(ChatException.class,()->new ChatPlan(List.of(new ChatIntent(ChatIntent.Route.LIST_LIKE,ChatIntent.Media.ANY)),false,List.of(),null,null,null,plan.presentation()));
    }
    @Test void spoilerAvoidanceSuppressesRawPlotAndUnverifiedInterpretationAndBriefPlotIsUnicodeSafe() {
        var safe=new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,true,"스포일러 없이");
        assertFalse(safe.plot("ENDING_SECRET").contains("ENDING_SECRET"));
        var work=new CatalogCandidate(1,"작품","MOVIE","Comedy","","ENDING_SECRET");
        var rationale=new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.OVERVIEW,"ENDING_SECRET")),"ENDING_SECRET 해설");
        assertFalse(safe.reason(work,rationale).contains("ENDING_SECRET"));
        var brief=new ResponsePresentation(1,ResponsePresentation.Focus.PLOT,true,false,"짧게");
        String shortened=brief.plot("🎬".repeat(200));
        assertEquals(121,shortened.codePointCount(0,shortened.length()));
        assertEquals("🎬".repeat(100)+"…",brief.plot("🎬".repeat(100)));
        assertEquals("작은 줄거리",brief.plot("작은 줄거리"));
    }
    @Test void briefReasonBoundsEachFieldWithoutSplittingUnicodeAndNormalRetainsTheWholeValidatedText() {
        String quote="가".repeat(79)+"🎬🎬",interpretation="나".repeat(119)+"🎬🎬";
        var work=new CatalogCandidate(1,"작품","MOVIE",quote,"","");
        var reason=new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES,quote)),interpretation);reason.validate(work);
        for(var focus:List.of(ResponsePresentation.Focus.FULL,ResponsePresentation.Focus.REASONS)) {
            var brief=new ResponsePresentation(1,focus,true,false,"짧게");
            assertEquals("카탈로그 근거: "+"가".repeat(79)+"🎬…\n추천 이유(모델의 해석): "+"나".repeat(119)+"🎬…",brief.reason(work,reason));
            var normal=new ResponsePresentation(1,focus,false,false,"이유");
            assertEquals("카탈로그 근거: "+quote+"\n추천 이유(모델의 해석): "+interpretation,normal.reason(work,reason));
        }
        assertEquals("카탈로그 근거: "+quote+"\n추천 이유(모델의 해석): "+interpretation,ResponsePresentation.DEFAULT.reason(work,reason));
    }
    @Test void shortReasonBoundariesMissingEvidenceAndSpoilerSuppressionKeepTheirExistingMeaning() {
        var brief=new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,false,"짧게");
        String quote="가".repeat(80),interpretation="나".repeat(120);
        var work=new CatalogCandidate(1,"작품","MOVIE",quote,"","");
        var reason=new CatalogRationale(List.of(new CatalogRationale.Evidence(CatalogRationale.Field.GENRES,quote)),interpretation);
        assertEquals("카탈로그 근거: "+quote+"\n추천 이유(모델의 해석): "+interpretation,brief.reason(work,reason));
        var empty=new CatalogRationale(List.of(),"ENDING_SECRET 해설");
        assertEquals("추천 적합성을 설명할 카탈로그 근거가 부족해요.",brief.reason(work,empty));
        var safe=new ResponsePresentation(1,ResponsePresentation.Focus.REASONS,true,true,"스포일러 없이 짧게");
        assertEquals("카탈로그 장르: "+quote,safe.reason(work,empty));
        assertEquals("스포일러 없이 설명할 장르 근거가 부족해요.",safe.reason(new CatalogCandidate(2,"작품","MOVIE","","","ENDING_SECRET"),empty));
    }
}
