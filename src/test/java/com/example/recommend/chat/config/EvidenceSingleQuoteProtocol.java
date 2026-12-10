package com.example.recommend.chat.config;

import com.example.recommend.chat.client.CatalogCandidate;
import com.openai.core.JsonValue;
import com.openai.models.responses.*;
import java.util.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;

/** A narrower request contract, never a repair/drop/merge of model evidence. Public development only. */
final class EvidenceSingleQuoteProtocol {
    static final String RULE=" Each evidence array must contain at most ONE verbatim quote. "
            +"Choose the single most relevant visible quote. Never split one field into multiple evidence entries. "
            +"If one visible quote cannot establish the requirement, defer with UNCERTAIN scope rather than inventing evidence.";
    @SuppressWarnings("unchecked") static Map<String,Object> schema(String request){
        var schema=EvidenceSdkAdapter.schema(request);
        var properties=(Map<String,Object>)schema.get("properties");
        var judgment=(Map<String,Object>)((Map<String,Object>)properties.get("judgments")).get("items");
        var jp=(Map<String,Object>)judgment.get("properties");
        ((Map<String,Object>)jp.get("evidence")).put("maxItems",1);
        var group=(Map<String,Object>)((Map<String,Object>)jp.get("groups")).get("items");
        ((Map<String,Object>)((Map<String,Object>)group.get("properties")).get("evidence")).put("maxItems",1);
        return schema;
    }
    static ResponseCreateParams parameters(EvidenceEvaluationRunner.Call call){
        var schema=ResponseFormatTextJsonSchemaConfig.Schema.builder();
        schema(call.requestJson()).forEach((k,v)->schema.putAdditionalProperty(k,JsonValue.from(v)));
        return EvidenceSdkAdapter.parameters(call).toBuilder()
                .instructions(EvidenceUnionPrototype.INSTRUCTION+" "+EvidenceUnionPrototype.RESPONSE_CONTRACT+RULE)
                .text(ResponseTextConfig.builder().format(ResponseFormatTextJsonSchemaConfig.builder()
                        .name("evidence_single_quote_v1").strict(true).schema(schema.build()).build()).build()).build();
    }
    static EvidenceContractDiagnostics.Result inspect(EvidenceUnionPrototype.Context context,String raw,Map<Long,CatalogCandidate> current){
        // Diagnose all original violations first. The frozen validator remains authoritative.
        var original=EvidenceContractDiagnostics.inspect(context,raw,current);
        if(original.failure()!=null)return original;
        var rows=JSON.readTree(raw).get("judgments");
        for(int i=0;i<rows.size();i++){
            var row=rows.get(i);String path="$.judgments["+i+"]";
            if(row.get("evidence").size()>1)return rejected(path+".evidence");
            var groups=row.get("groups");
            for(int g=0;g<groups.size();g++)if(groups.get(g).get("evidence").size()>1)
                return rejected(path+".groups["+g+"].evidence");
        }
        return original;
    }
    private static EvidenceContractDiagnostics.Result rejected(String path){
        return new EvidenceContractDiagnostics.Result(null,new EvidenceContractDiagnostics.Failure(
                EvidenceContractDiagnostics.Code.EVIDENCE_COUNT,path));
    }
}
