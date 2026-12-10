package com.example.recommend.chat.config;

import java.io.*;
import java.util.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class ExternalResearchUsageV9ProductTest {
    static String valid(){return ExternalResearchUsageV9LifecycleTest.permit("RUN").strip();}
    @Test void originalRunPermitPasses(){ExternalResearchUsageV9Product.permit(valid());}
    @Test void phasesUnknownScopeMalformedAndOversizeFail(){
        for(String v:List.of("",valid().replace("|RUN|","|START|"),valid().replace("V9_BINDING","CANARY"),valid()+"|x","x".repeat(3073),valid().replace("registry-v7/","registry-v6/"))){
            assertThrows(Exception.class,()->ExternalResearchUsageV9Product.permit(v));
        }
        assertThrows(Exception.class,()->ExternalResearchUsageV9Product.permit(null));
    }
    @Test void fixtureIdentityAndDigestFormatAreMandatory(){
        for(String v:List.of(valid().replace("e".repeat(64),"true"),valid().replace("f".repeat(64),"CANARY"),valid().replace("d".repeat(32),"0"))){
            var e=assertThrows(IllegalArgumentException.class,()->ExternalResearchUsageV9Product.permit(v));assertEquals("V9_PRODUCT_REJECTED",e.getMessage());
        }
    }
    @Test void lineBoundsAndAsciiRejectBeforeParsing(){
        for(String v:List.of("", "CANARY\t\n", "한글\n", "{}\rX\n", "{}\r", "x".repeat(8192)+"\n"))assertThrows(IOException.class,()->ExternalResearchUsageV9Product.line(new StringReader(v)));
        assertEquals("{}",assertDoesNotThrow(()->ExternalResearchUsageV9Product.line(new StringReader("{}\n"))));
        assertEquals("{}",assertDoesNotThrow(()->ExternalResearchUsageV9Product.line(new StringReader("{}\r\n"))));
    }
    @Test void schemaAndNonStringInputAreRejectedBeforeNetworkOrPathAccess()throws Exception{
        var json=ExternalResearchUsageV8ConnectedCheck.JSON;
        for(String v:List.of("{}","null","[]","{\"uri\":true}"))assertThrows(Exception.class,()->ExternalResearchUsageV9Product.bootstrap(json.readTree(v)));
    }
    @Test void defaultEntryIsInertAndDoesNotReadInput()throws Exception{
        var old=System.out;var out=new ByteArrayOutputStream();
        assertNull(System.getProperty("external.usage.v9.product"));
        try{System.setOut(new PrintStream(out));ExternalResearchUsageV9Product.main(new String[]{"--live"});}finally{System.setOut(old);}
        assertTrue(out.toString().contains("V9_PRODUCT_DISABLED"));
    }
}
