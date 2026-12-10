package com.example.recommend.chat.config;

import java.util.*;
import java.util.concurrent.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static com.example.recommend.chat.config.ExternalRegistryBindingOffline.*;
import static com.example.recommend.chat.config.ExternalRegistryBoundDriver.*;

class ExternalRegistryBoundDriverTest {
    @Test void completePathUsesSharedBoundaryBeforeContinuation(){
        var p=new MemoryPorts(Fault.NONE);var b=new ExternalRegistryBoundDriver().execute(p);
        assertEquals("c".repeat(32),b.owner());
        assertEquals(List.of("GATE","CLAIM","RUN","GATE","HELLO","GATE","CLAIM","RUN","GATE","START"),p.trace);
    }
    @Test void badPathNeverCallsGateOrReader(){
        var p=new MemoryPorts(Fault.GATE_FAILURE);
        var error=assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(REGISTRY.replace("v6/","v5/"),RUN,p));
        assertEquals(Stage.PATH,error.stage);assertTrue(p.trace.isEmpty());
    }
    @Test void nullPortsAreClosed(){assertEquals(Stage.PORTS,assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(null)).stage);}
    @Test void firstGateFailureNeverReads(){var p=new MemoryPorts(Fault.GATE_FAILURE);assertEquals(Stage.GATE,assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p)).stage);assertEquals(List.of("GATE"),p.trace);}
    @Test void missingClaimStopsBeforeRunAndHello(){var p=new MemoryPorts(Fault.MISSING_CLAIM);assertEquals(Stage.CLAIM,assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p)).stage);assertEquals(0,p.runs+p.hellos+p.starts);}
    @Test void missingRunStopsBeforeHello(){var p=new MemoryPorts(Fault.MISSING_RUN);assertEquals(Stage.RUN,assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p)).stage);assertEquals(0,p.hellos+p.starts);}
    @Test void missingHelloUsesSharedShapeRejection(){var p=new MemoryPorts(Fault.MISSING_HELLO);assertEquals(Code.HELLO_SHAPE,assertThrows(Rejected.class,()->new ExternalRegistryBoundDriver().execute(p)).code);assertEquals(0,p.starts);}
    @Test void bindingFaultsCannotStart(){
        for(var f:List.of(Fault.WRONG_SCOPE,Fault.APPROVAL_MISMATCH,Fault.OWNER_MISMATCH,Fault.LAUNCH_MISMATCH,Fault.MALFORMED_BOOL)){
            var p=new MemoryPorts(f);assertThrows(Rejected.class,()->new ExternalRegistryBoundDriver().execute(p));assertEquals(0,p.starts);assertEquals(1,p.claims);
        }
    }
    @Test void sourceDriftIsCheckedAfterHandshake(){
        for(var f:List.of(Fault.CLAIM_DRIFT,Fault.RUN_DRIFT)){
            var p=new MemoryPorts(f);assertThrows(Rejected.class,()->new ExternalRegistryBoundDriver().execute(p));assertEquals(2,p.claims);assertEquals(2,p.runs);assertEquals(0,p.starts);
        }
    }
    @Test void gateExpiryBeforeHelloAndBeforeStart(){
        for(int target:List.of(2,4)){
            var p=new MemoryPorts(Fault.NONE){@Override public void gate(){super.gate();if(gates==target)throw new IllegalStateException("CANARY_DO_NOT_EMIT");}};
            assertEquals(Stage.GATE,assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p)).stage);
            assertEquals(0,p.starts);assertEquals(target==2?0:1,p.hellos);
        }
    }
    @Test void readerAndHelloErrorsHaveFixedStageOnly(){
        var p=new MemoryPorts(Fault.NONE){@Override public Map<String,?> claim(String path){throw new AssertionError("CANARY_DO_NOT_EMIT");}};
        var error=assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p));assertEquals("BOUND_DRIVER_CLAIM",error.getMessage());assertNull(error.getCause());
        var h=new MemoryPorts(Fault.HELLO_FAILURE);assertEquals(Stage.HELLO,assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(h)).stage);assertEquals(0,h.starts);
    }
    @Test void failedContinuationIsConsumed(){
        var driver=new ExternalRegistryBoundDriver();var p=new MemoryPorts(Fault.CONTINUE_FAILURE);
        assertEquals(Stage.START,assertThrows(Stopped.class,()->driver.execute(p)).stage);assertEquals(1,p.starts);
        assertEquals(Stage.CONSUMED,assertThrows(Stopped.class,()->driver.execute(p)).stage);assertEquals(1,p.starts);
    }
    @Test void successfulOrPreflightFailedInstanceCannotResume(){
        for(boolean success:List.of(true,false)){
            var driver=new ExternalRegistryBoundDriver();var p=new MemoryPorts(Fault.NONE);
            if(success)driver.execute(p);else assertThrows(Stopped.class,()->driver.execute("old",RUN,p));
            var before=List.copyOf(p.trace);assertEquals(Stage.CONSUMED,assertThrows(Stopped.class,()->driver.execute(p)).stage);assertEquals(before,p.trace);
        }
    }
    @Test void mutableReaderAliasesAreSnapshotted(){
        var p=new MemoryPorts(Fault.NONE){
            final Map<String,Object> shared=new HashMap<>(super.claim(REGISTRY));
            @Override public Map<String,?> claim(String path){trace.add("CLAIM");return shared;}
            @Override public Map<String,?> hello(){var h=super.hello();shared.put("approvalSha256","d".repeat(64));return h;}
        };
        assertEquals(Code.APPROVAL,assertThrows(Rejected.class,()->new ExternalRegistryBoundDriver().execute(p)).code);
        assertEquals(3,Collections.frequency(p.trace,"CLAIM"));assertEquals(0,p.starts);
    }
    @Test void twoConcurrentEntriesHaveOneWinner()throws Exception{
        var entered=new CountDownLatch(1);var release=new CountDownLatch(1);var pool=Executors.newFixedThreadPool(2);var driver=new ExternalRegistryBoundDriver();
        var p=new MemoryPorts(Fault.NONE){@Override public void gate(){super.gate();if(gates==1){entered.countDown();try{assertTrue(release.await(3,TimeUnit.SECONDS));}catch(InterruptedException ex){throw new IllegalStateException();}}}};
        try{
            var first=pool.submit(()->driver.execute(p));assertTrue(entered.await(3,TimeUnit.SECONDS));
            var second=pool.submit(()->assertThrows(Stopped.class,()->driver.execute(p)).stage);
            assertEquals(Stage.CONSUMED,second.get(3,TimeUnit.SECONDS));release.countDown();assertNotNull(first.get(3,TimeUnit.SECONDS));assertEquals(1,p.starts);
        }finally{release.countDown();pool.shutdownNow();}
    }
}
