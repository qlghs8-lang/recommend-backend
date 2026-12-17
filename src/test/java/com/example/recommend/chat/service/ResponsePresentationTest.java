package com.example.recommend.chat.service;
import com.example.recommend.chat.client.*;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
class ResponsePresentationTest {
    @Test void providerSchemaMakesPresentationNullableOnlyForSingleOperations() {
        var json = tools.jackson.databind.json.JsonMapper.builder().build();
        var branches = json.valueToTree(ClassifierPlan.compositionSchema("내 찜 목록을 보여 줘. 그리고 추천해 줘.")).path("anyOf");
        assertEquals(3, branches.size());
        for (var branch : branches) {
            assertTrue(branch.path("required").valueStream().anyMatch(value -> value.asString().equals("presentation")));
            var fields = branch.path("properties");
            var presentation = fields.path("presentation");
            if (fields.path("requests").path("maxItems").asInt() == 1) {
                assertEquals("null", presentation.path("anyOf").get(0).path("type").asString());
                assertEquals("object", presentation.path("anyOf").get(1).path("type").asString());
            } else {
                assertEquals("null", presentation.path("type").asString());
                assertFalse(presentation.has("anyOf"));
            }
        }
    }

    @Test void liveWireAcceptsNestedSinglePresentationAndRejectsDuplicateOrCompoundSettings() {
        String presentation = "{\"count\":1,\"focus\":\"FULL\",\"brief\":true,\"spoilerFree\":true,\"source\":\"스포일러 없이 한 편만 짧게\"}";
        String wire = """
                {"composition":{"requests":[{"route":"RECOMMEND","mode":"NEW","media":"ANY","mediaSource":null}],
                "comparison":false,"splitAfter":null,"presentation":%s},"constraints":[]}
                """.formatted(presentation);
        var context = List.of(new AiMessage(AiMessage.Role.USER, "스포일러 없이 한 편만 짧게 추천해 줘."));
        var plan = ClassifierPlan.parseProvider(wire, context);
        assertEquals(1, plan.presentation().count());
        assertTrue(plan.presentation().spoilerFree());
        assertThrows(ChatException.class, () -> ClassifierPlan.parseProvider(wire.replace("\"constraints\":[]", "\"constraints\":[],\"presentation\":null"), context));
        assertThrows(ChatException.class, () -> ClassifierPlan.parseProvider(wire.replace("스포일러 없이 한 편만 짧게", "현재 요청에 없는 출처"), context));

        String compound = """
                {"composition":{"requests":[{"route":"LIST_BOOKMARK","media":"ANY"},
                {"route":"RECOMMEND","mode":"RESET","media":"ANY","mediaSource":null}],"comparison":false,
                "splitAfter":"줘.","presentation":%s},"constraints":[]}
                """.formatted(presentation);
        var compoundContext = List.of(new AiMessage(AiMessage.Role.USER, "내 찜 목록 보여 줘. 그리고 스포일러 없이 한 편만 짧게 추천해 주세요."));
        assertThrows(ChatException.class, () -> ClassifierPlan.parseProvider(compound, compoundContext));
    }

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
