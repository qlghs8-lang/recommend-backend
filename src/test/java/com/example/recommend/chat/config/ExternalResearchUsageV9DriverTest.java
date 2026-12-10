package com.example.recommend.chat.config;

import java.io.*;
import java.util.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class ExternalResearchUsageV9DriverTest {
    static final tools.jackson.databind.json.JsonMapper JSON=ExternalResearchUsageV9Driver.JSON;
    static Map<String,Object> valid(){return new HashMap<>(Map.of("scope","EXTERNAL_RESEARCH_USAGE_V9","owner","a".repeat(32),"launchId","b".repeat(32),"approvalSha256","c".repeat(64),"evidenceSha256","d".repeat(64),"preparationSha256","e".repeat(64),"syntheticOnly",true));}
    @Test void bindingRequiresExactTypesAndScope(){
        assertDoesNotThrow(()->ExternalResearchUsageV9Driver.binding(JSON.valueToTree(valid()),true));
        for(Object value:List.of(0,1,"true","CANARY")){
            var b=valid();b.put("syntheticOnly",value);
            assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.binding(JSON.valueToTree(b),true));
        }
        var b=valid();b.put("scope","EXTERNAL_RESEARCH_USAGE_V8");
        assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.binding(JSON.valueToTree(b),true));
    }
    @Test void realAndSyntheticCannotCross(){
        assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.binding(JSON.valueToTree(valid()),false));
        var b=valid();b.put("syntheticOnly",false);
        assertDoesNotThrow(()->ExternalResearchUsageV9Driver.binding(JSON.valueToTree(b),false));
        assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.binding(JSON.valueToTree(b),true));
    }
    @Test void missingNullExtraAndMalformedDigestRejected(){
        for(String key:valid().keySet()){
            var missing=valid();missing.remove(key);assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.binding(JSON.valueToTree(missing),true));
            var nil=valid();nil.put(key,null);assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.binding(JSON.valueToTree(nil),true));
        }
        var extra=valid();extra.put("CANARY","SECRET");assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.binding(JSON.valueToTree(extra),true));
        var digest=valid();digest.put("owner","../CANARY");assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.binding(JSON.valueToTree(digest),true));
    }
    @Test void boundedAsciiAcceptsLfAndCrLfOnly()throws Exception{
        assertEquals("{}",ExternalResearchUsageV9Driver.line(new StringReader("{}\n")));
        assertEquals("{}",ExternalResearchUsageV9Driver.line(new StringReader("{}\r\n")));
        for(String raw:List.of("{}","{}\rX","x".repeat(8192)+"\n","한글\n","{}\t\n"))assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.line(new StringReader(raw)));
    }
    @Test void duplicateJsonKeysRejected(){assertThrows(Exception.class,()->JSON.readTree("{\"binding\":{},\"binding\":{}}"));}
    @Test void malformedBootstrapFailsBeforeNetworkAndPrivateLookup(){
        for(String uri:List.of("https://api.openai.com","http://localhost:1","http://127.0.0.1:1/?CANARY","http://x@127.0.0.1:1")){
            var b=Map.of("binding",valid(),"uri",uri,"credential","a".repeat(64),"outputDirectory","CANARY");
            var error=assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.bootstrap(JSON.valueToTree(b),true));
            assertFalse(String.valueOf(error.getMessage()).contains("CANARY"));
        }
    }
    @Test void mysqlRemainsFixedLocalSchema(){
        assertDoesNotThrow(()->ExternalResearchUsageV9Driver.validateMysql("jdbc:mysql://localhost:3306/myproject?useSSL=false"));
        for(String url:List.of("jdbc:h2:mem:real","jdbc:mysql://remote:3306/myproject","jdbc:mysql://localhost:3306/other"))assertThrows(Exception.class,()->ExternalResearchUsageV9Driver.validateMysql(url));
    }
    @Test void defaultDoesNotReadStdin()throws Exception{
        String old=System.getProperty("external.research.usage.v9.driver");var input=System.in;var output=System.out;var bytes=new ByteArrayOutputStream();
        try{System.clearProperty("external.research.usage.v9.driver");System.setIn(new InputStream(){public int read(){throw new AssertionError("NO_READ");}});System.setOut(new PrintStream(bytes));ExternalResearchUsageV9Driver.main(new String[0]);}
        finally{System.setIn(input);System.setOut(output);if(old==null)System.clearProperty("external.research.usage.v9.driver");else System.setProperty("external.research.usage.v9.driver",old);}
        assertTrue(bytes.toString().contains("V9_DRIVER_DISABLED"));
    }
}
