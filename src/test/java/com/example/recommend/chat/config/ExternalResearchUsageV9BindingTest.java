package com.example.recommend.chat.config;

import java.util.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static com.example.recommend.chat.config.ExternalResearchUsageV9Binding.*;

class ExternalResearchUsageV9BindingTest {
    static Map<String,Object> claim(){return new HashMap<>(Map.of("scope",SCOPE,"state","CONSUMED_NO_RESUME","canonicalRunPath",RUN.substring(0,RUN.lastIndexOf('/')),"launchId","a".repeat(32),"approvalSha256","b".repeat(64),"syntheticOnly",false));}
    static Map<String,Object> run(){return new HashMap<>(Map.of("scope",SCOPE,"state","CLAIMED_NO_REQUESTS","owner","c".repeat(32),"syntheticOnly",false));}
    static Map<String,Object> hello(){return new HashMap<>(Map.of("scope",SCOPE,"mode","APPROVED","accountIds",List.of(16L,17L),"syntheticOnly",false,"launchId","a".repeat(32),"approvalSha256","b".repeat(64),"owner","c".repeat(32)));}
    static void reject(Code code,Map<String,?> c,Map<String,?> r,Map<String,?> h){
        var error=assertThrows(Rejected.class,()->verify(REGISTRY,RUN,c,r,h));
        assertEquals(code,error.code);assertEquals("REGISTRY_BINDING_"+code,error.getMessage());
    }
    @Test void validProjectedOperationalHandshake(){assertEquals(new Verified("a".repeat(32),"b".repeat(64),"c".repeat(32)),verify(REGISTRY,RUN,claim(),run(),hello()));}
    @Test void v8LegacyRegistryFailsBeforeFieldInspection(){
        var e=assertThrows(Rejected.class,()->verify(REGISTRY.replace("v7/","v6/"),RUN,null,null,null));assertEquals(Code.PATH,e.code);
    }
    @Test void unknownTraversalAbsoluteOrMissingPaths(){
        for(String path:new String[]{null,"",REGISTRY+"/..","C:/"+REGISTRY,"../"+REGISTRY,REGISTRY.replace('/', '\\')}){
            var e=assertThrows(Rejected.class,()->verify(path,RUN,claim(),run(),hello()));assertEquals(Code.PATH,e.code);
        }
        assertEquals(Code.PATH,assertThrows(Rejected.class,()->verify(REGISTRY,RUN.replace("v9-","v8-"),claim(),run(),hello())).code);
    }
    @Test void missingDocuments(){reject(Code.CLAIM_SHAPE,null,run(),hello());reject(Code.RUN_SHAPE,claim(),null,hello());reject(Code.HELLO_SHAPE,claim(),run(),null);}
    @Test void exactProjectionShapes(){
        for(String key:claim().keySet()){var c=claim();c.remove(key);reject(Code.CLAIM_SHAPE,c,run(),hello());}
        for(String key:run().keySet()){var r=run();r.remove(key);reject(Code.RUN_SHAPE,claim(),r,hello());}
        for(String key:hello().keySet()){var h=hello();h.remove(key);reject(Code.HELLO_SHAPE,claim(),run(),h);}
        var c=claim();c.put("arbitrary","CANARY_DO_NOT_EMIT");reject(Code.CLAIM_SHAPE,c,run(),hello());
    }
    @Test void stateAndRunLocation(){var c=claim();c.put("state","READY");reject(Code.CLAIM_STATE,c,run(),hello());c=claim();c.put("canonicalRunPath","target/other");reject(Code.CLAIM_STATE,c,run(),hello());var r=run();r.put("state","STOPPED_NO_RESUME");reject(Code.RUN_STATE,claim(),r,hello());}
    @Test void wrongMode(){for(Object value:Arrays.asList(null,"OFFLINE",true,0)){var h=hello();h.put("mode",value);reject(Code.MODE,claim(),run(),h);}}
    @Test void syntheticFlagMustBeBooleanFalse(){
        for(Object value:Arrays.asList(null,true,0,"false","",List.of()))for(int at=0;at<3;at++){
            var c=claim();var r=run();var h=hello();List.of(c,r,h).get(at).put("syntheticOnly",value);reject(Code.SYNTHETIC,c,r,h);
        }
    }
    @Test void exactDedicatedAccountTypesAndOrder(){for(Object value:Arrays.asList(null,List.of(16,17),List.of(17L,16L),List.of(16L),List.of(1L,2L),"16,17")){var h=hello();h.put("accountIds",value);reject(Code.ACCOUNTS,claim(),run(),h);}}
    @Test void invalidIdentifierFormatsWithholdCanary(){
        for(Object value:Arrays.asList(null,"CANARY_DO_NOT_EMIT",0,"A".repeat(32),"a".repeat(31)))for(String key:List.of("launchId","approvalSha256","owner")){
            var h=hello();h.put(key,value);reject(Code.FORMAT,claim(),run(),h);
        }
        var c=claim();c.put("launchId","");reject(Code.FORMAT,c,run(),hello());var r=run();r.put("owner",true);reject(Code.FORMAT,claim(),r,hello());
    }
    @Test void priorScopes(){for(int at=0;at<3;at++){var c=claim();var r=run();var h=hello();List.of(c,r,h).get(at).put("scope","EXTERNAL_RESEARCH_USAGE_V7");reject(Code.SCOPE,c,r,h);}}
    @Test void launchTampering(){var h=hello();h.put("launchId","d".repeat(32));reject(Code.LAUNCH,claim(),run(),h);}
    @Test void approvalTampering(){var h=hello();h.put("approvalSha256","d".repeat(64));reject(Code.APPROVAL,claim(),run(),h);}
    @Test void ownerTampering(){var h=hello();h.put("owner","d".repeat(32));reject(Code.OWNER,claim(),run(),h);}
    @Test void firstRejectionOrder(){var h=hello();h.put("launchId","d".repeat(32));h.put("owner","d".repeat(32));reject(Code.LAUNCH,claim(),run(),h);h.put("syntheticOnly",true);reject(Code.SYNTHETIC,claim(),run(),h);}
    @Test void inputDocumentsUnchanged(){var c=claim();var r=run();var h=hello();var before=List.of(new HashMap<>(c),new HashMap<>(r),new HashMap<>(h));verify(REGISTRY,RUN,c,r,h);assertEquals(before,List.of(c,r,h));}
    static String validWire(){return String.join("|","V9_BINDING",REGISTRY,RUN,SCOPE,"CONSUMED_NO_RESUME",RUN.substring(0,RUN.lastIndexOf('/')),"a".repeat(32),"b".repeat(64),SCOPE,"CLAIMED_NO_REQUESTS","c".repeat(32),SCOPE,"APPROVED","a".repeat(32),"b".repeat(64),"c".repeat(32),"false","false","false","16,17");}
    @Test void publicWireCarriesExactOriginalFields(){assertEquals(new Verified("a".repeat(32),"b".repeat(64),"c".repeat(32)),wire(validWire()));}
    @Test void wireBoundsTypesCanaryAndV8AreRejected(){
        for(String line:Arrays.asList(null,"","CANARY_PRIVATE",validWire()+"|extra","x".repeat(2049),validWire().replace("registry-v7/","registry-v6/"),validWire().replace("|false|","|true|"),validWire().replace("16,17","1,2"),validWire().replace("EXTERNAL_RESEARCH_USAGE_V9","EXTERNAL_RESEARCH_USAGE_V8")))
            assertThrows(Rejected.class,()->wire(line));
    }
}
