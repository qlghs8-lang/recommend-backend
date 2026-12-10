package com.example.recommend.chat.config;

import com.example.recommend.chat.client.CatalogCandidate;
import tools.jackson.databind.JsonNode;
import java.util.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.*;

/** Public fixed-development evaluation only. Never exposes exception messages or model-controlled paths. */
final class EvidenceContractDiagnostics {
    enum Code { RESPONSE_SIZE, JSON_INVALID, SHAPE, TEXT_BOUND, NUMBER, ENUM_VALUE, FINGERPRINT,
        CANDIDATE_COUNT, CANDIDATE_ID, SNAPSHOT, GROUP_COUNT, GROUP_INDEX, EVIDENCE_COUNT,
        EVIDENCE_FIELD_DUPLICATE, QUOTE_NOT_VISIBLE, GROUP_SUPPORT, CONTRADICTION_EVIDENCE,
        REQUEST_SUPPORT, UNCLASSIFIED_REJECTION }
    record Failure(Code code,String path) { }
    record Result(Checked checked,Failure failure) { }
    private static final class Rejected extends RuntimeException {
        final Failure failure;
        Rejected(Code code,String path){super(code.name());failure=new Failure(code,path);}
    }
    private static void require(boolean ok,Code code,String path){if(!ok)throw new Rejected(code,path);}
    private static void shape(JsonNode n,String path,String... names){
        require(n!=null&&n.isObject()&&n.size()==names.length,Code.SHAPE,path);
        for(var name:names)require(n.has(name),Code.SHAPE,path);
    }
    private static String text(JsonNode n,int max,String path){
        require(n!=null&&n.isString(),Code.TEXT_BOUND,path);var s=n.asString();
        require(!s.isBlank()&&s.length()<=max,Code.TEXT_BOUND,path);return s;
    }
    private static long number(JsonNode n,String path){
        require(n!=null&&n.isIntegralNumber()&&n.canConvertToLong(),Code.NUMBER,path);return n.asLong();
    }
    private static String value(JsonNode n,Class<? extends Enum<?>> type,String path){
        String s=text(n,32,path);
        require(Arrays.stream(type.getEnumConstants()).anyMatch(v->v.name().equals(s)),Code.ENUM_VALUE,path);return s;
    }
    private static Set<String> evidence(JsonNode n,CatalogCandidate c,String path){
        require(n!=null&&n.isArray()&&n.size()<=2,Code.EVIDENCE_COUNT,path);var fields=new HashSet<String>();
        for(int i=0;i<n.size();i++){
            var e=n.get(i);String at=path+"["+i+"]";shape(e,at,"field","quote");
            String field=text(e.get("field"),16,at+".field");
            require(Set.of("TITLE","GENRES","OVERVIEW").contains(field),Code.ENUM_VALUE,at+".field");
            require(fields.add(field),Code.EVIDENCE_FIELD_DUPLICATE,at+".field");
            String quote=text(e.get("quote"),160,at+".quote");
            String visible=switch(field){case "TITLE"->c.title();case "GENRES"->c.genres();default->c.overview();};
            require(visible!=null&&visible.contains(quote),Code.QUOTE_NOT_VISIBLE,at+".quote");
        }
        return fields;
    }
    static Result inspect(Context context,String raw,Map<Long,CatalogCandidate> current){
        try {
            require(raw!=null&&raw.length()<=MAX_RESPONSE,Code.RESPONSE_SIZE,"$");
            require(current!=null&&current.size()<=MAX_CATALOG,Code.SNAPSHOT,"$.candidates");
            var allowed=new LinkedHashMap<Long,CatalogCandidate>();
            var structural=PhraseDiscoveryPrototype.structural(context.criteria());
            for(int i=0;i<context.pool().entries().size();i++){
                var c=context.pool().entries().get(i).snapshot();
                require(c.equals(current.get(c.id()))&&structural.matches(c),Code.SNAPSHOT,"$.candidates["+i+"]");allowed.put(c.id(),c);
            }
            JsonNode root;
            try{root=JSON.readTree(raw);}catch(RuntimeException ignored){throw new Rejected(Code.JSON_INVALID,"$");}
            shape(root,"$","fingerprint","judgments");
            require(context.request().fingerprint().equals(text(root.get("fingerprint"),64,"$.fingerprint")),Code.FINGERPRINT,"$.fingerprint");
            var rows=root.get("judgments");require(rows.isArray()&&rows.size()==allowed.size(),Code.CANDIDATE_COUNT,"$.judgments");
            var ids=new HashSet<Long>();
            for(int i=0;i<rows.size();i++){
                var row=rows.get(i);String path="$.judgments["+i+"]";
                shape(row,path,"id","decision","scope","reason","evidence","groups");
                long id=number(row.get("id"),path+".id");require(allowed.containsKey(id)&&ids.add(id),Code.CANDIDATE_ID,path+".id");
                var c=allowed.get(id);String decision=value(row.get("decision"),Decision.class,path+".decision");
                String scope=value(row.get("scope"),Scope.class,path+".scope");text(row.get("reason"),400,path+".reason");
                var quotes=evidence(row.get("evidence"),c,path+".evidence");var groups=row.get("groups");
                require(groups.isArray()&&groups.size()==context.request().groups().size(),Code.GROUP_COUNT,path+".groups");
                var indices=new HashSet<Long>();boolean allSupported=true;
                for(int g=0;g<groups.size();g++){
                    var group=groups.get(g);String at=path+".groups["+g+"]";
                    shape(group,at,"index","decision","relationship","centrality","reason","evidence");
                    long index=number(group.get("index"),at+".index");
                    require(index>=0&&index<context.request().groups().size()&&indices.add(index),Code.GROUP_INDEX,at+".index");
                    String d=value(group.get("decision"),Decision.class,at+".decision");
                    String relation=value(group.get("relationship"),Relationship.class,at+".relationship");
                    String central=value(group.get("centrality"),Centrality.class,at+".centrality");text(group.get("reason"),400,at+".reason");
                    var q=evidence(group.get("evidence"),c,at+".evidence");allSupported&=d.equals("SUPPORTED");
                    if(d.equals("SUPPORTED"))require(q.stream().anyMatch(f->!f.equals("GENRES"))
                            &&Set.of("SUPPORTED","NOT_APPLICABLE").contains(relation)
                            &&Set.of("CENTRAL","SUPPORTING","NOT_APPLICABLE").contains(central),Code.GROUP_SUPPORT,at);
                    if(d.equals("CONTRADICTED"))require(!q.isEmpty(),Code.CONTRADICTION_EVIDENCE,at+".evidence");
                }
                if(decision.equals("SUPPORTED"))require(scope.equals("COMPLETE")&&!quotes.isEmpty()&&allSupported,Code.REQUEST_SUPPORT,path);
                if(decision.equals("CONTRADICTED"))require(!quotes.isEmpty(),Code.CONTRADICTION_EVIDENCE,path+".evidence");
            }
            // The frozen authoritative validator still decides acceptance. Diagnostics cannot relax it.
            return new Result(EvidenceUnionPrototype.check(context,raw,current),null);
        }catch(Rejected e){return new Result(null,e.failure);}
        catch(RuntimeException ignored){return new Result(null,new Failure(Code.UNCLASSIFIED_REJECTION,"$"));}
    }
}
