package com.example.recommend.chat.config;

import java.io.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class ExternalResearchUsageV9LifecycleTest {
    static String permit(String phase){return "PERMIT|"+phase+"|"+ExternalResearchUsageV9BindingTest.validWire()+"|"+"d".repeat(32)+"|"+"e".repeat(64)+"|"+"f".repeat(64)+"\n";}
    static String all(){return permit("START")+permit("RUN")+permit("FINISH");}
    static PrintWriter output(){return new PrintWriter(new StringWriter());}
    @Test void fullSequenceStartsExactlyOnce(){
        var d=new ExternalResearchUsageV9Lifecycle();var count=new AtomicInteger();
        assertEquals("NORMAL",d.execute("NORMAL",new StringReader(all()),output(),f->{assertEquals("NONE",f);count.incrementAndGet();}));
        assertEquals(1,count.get());assertEquals(3,d.gates);assertEquals(1,d.starts);
    }
    @Test void incompleteIsDistinctAcceptance(){assertEquals("INCOMPLETE",new ExternalResearchUsageV9Lifecycle().execute("INCOMPLETE",new StringReader(all()),output(),f->assertEquals("INCOMPLETE",f)));}
    @Test void missingOrMalformedFirstGatePreventsStart(){
        for(String value:List.of("","DENY\n","CANARY_PRIVATE\n",permit("RUN"),"x".repeat(3073)+"\n",permit("START").replace("registry-v7/","registry-v6/"))){
            var d=new ExternalResearchUsageV9Lifecycle();assertThrows(ExternalResearchUsageV9Lifecycle.Rejected.class,()->d.execute("NORMAL",new StringReader(value),output(),f->fail()));assertEquals(0,d.starts);
        }
    }
    @Test void secondGateIdentityDriftPreventsProduct(){
        var d=new ExternalResearchUsageV9Lifecycle();assertThrows(ExternalResearchUsageV9Lifecycle.Rejected.class,()->d.execute("NORMAL",new StringReader(permit("START")+permit("RUN").replace("e".repeat(64),"a".repeat(64))),output(),f->fail()));assertEquals(0,d.starts);
    }
    @Test void finishFailureKeepsStartButCannotClaimAcceptance(){
        var d=new ExternalResearchUsageV9Lifecycle();assertThrows(ExternalResearchUsageV9Lifecycle.Rejected.class,()->d.execute("NORMAL",new StringReader(permit("START")+permit("RUN")+"DENY\n"),output(),f->{}));assertEquals(1,d.starts);
    }
    @Test void callbackFailureWithholdsMessageAndSkipsFinish(){
        var d=new ExternalResearchUsageV9Lifecycle();var e=assertThrows(ExternalResearchUsageV9Lifecycle.Rejected.class,()->d.execute("NORMAL",new StringReader(all()),output(),f->{throw new IOException("CANARY_SECRET");}));assertEquals("V9_LIFECYCLE_REJECTED",e.getMessage());assertEquals(2,d.gates);
    }
    @Test void successfulAndFailedInstancesCannotResume(){
        for(boolean success:List.of(true,false)){
            var d=new ExternalResearchUsageV9Lifecycle();try{d.execute("NORMAL",new StringReader(success?all():"DENY\n"),output(),f->{});}catch(ExternalResearchUsageV9Lifecycle.Rejected ignored){}
            assertThrows(ExternalResearchUsageV9Lifecycle.Rejected.class,()->d.execute("NORMAL",new StringReader(all()),output(),f->fail()));
        }
    }
    @Test void concurrentEntryHasOneWinner()throws Exception {
        var d=new ExternalResearchUsageV9Lifecycle();var pool=Executors.newFixedThreadPool(2);
        try{var results=pool.invokeAll(List.<Callable<Boolean>>of(()->attempt(d),()->attempt(d)));assertEquals(1,results.stream().filter(f->{try{return f.get();}catch(Exception e){throw new AssertionError(e);}}).count());}finally{pool.shutdownNow();}
    }
    static boolean attempt(ExternalResearchUsageV9Lifecycle d){try{d.execute("NORMAL",new StringReader(all()),output(),f->{});return true;}catch(ExternalResearchUsageV9Lifecycle.Rejected e){return false;}}
    @Test void crlfIsAcceptedButControlsAndWrongScopeAreRejected(){
        assertEquals("NORMAL",new ExternalResearchUsageV9Lifecycle().execute("NORMAL",new StringReader(all().replace("\n","\r\n")),output(),f->{}));
        for(String text:List.of(all().replace("EXTERNAL_RESEARCH_USAGE_V9","EXTERNAL_RESEARCH_USAGE_V8"),all().replace("PERMIT","PER\tMIT"))){assertThrows(ExternalResearchUsageV9Lifecycle.Rejected.class,()->new ExternalResearchUsageV9Lifecycle().execute("NORMAL",new StringReader(text),output(),f->fail()));}
    }
}
