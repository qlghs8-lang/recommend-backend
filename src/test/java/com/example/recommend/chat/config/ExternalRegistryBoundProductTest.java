package com.example.recommend.chat.config;

import java.lang.reflect.InvocationTargetException;
import java.util.concurrent.atomic.AtomicBoolean;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static com.example.recommend.chat.config.ExternalRegistryBindingOffline.*;
import static com.example.recommend.chat.config.ExternalRegistryBoundDriver.*;

/** Test-only adapter into the unchanged frozen synthetic SDK/HTTP/H2 acceptance path. */
class ExternalRegistryBoundProductTest {
    private static void frozenProductAcceptance(String fault){
        try {
            // Preserve sealed source and bytecode; reuse its existing private acceptance helper.
            var method=ExternalResearchUsageV8ConnectedTest.class.getDeclaredMethod("run",String.class,String.class,String.class);
            method.setAccessible(true);
            method.invoke(new ExternalResearchUsageV8ConnectedTest(),"APPROVED",fault,"A1");
        } catch(InvocationTargetException ignored){throw new IllegalStateException("SYNTHETIC_PRODUCT_ACCEPTANCE_FAILED");}
          catch(ReflectiveOperationException ignored){throw new IllegalStateException("SYNTHETIC_PRODUCT_ADAPTER_FAILED");}
    }
    @Test void bindingThenActualSyntheticSdkHttpH2ElevenTurns(){
        var p=new MemoryPorts(Fault.NONE){@Override public void start(Verified binding){super.start(binding);frozenProductAcceptance("NONE");}};
        new ExternalRegistryBoundDriver().execute(p);assertEquals(1,p.starts);assertEquals(4,p.gates);
    }
    @Test void bindingThenFrozenIncompleteResponseStopsWithoutRetry(){
        var p=new MemoryPorts(Fault.NONE){@Override public void start(Verified binding){super.start(binding);frozenProductAcceptance("INCOMPLETE");}};
        new ExternalRegistryBoundDriver().execute(p);assertEquals(1,p.starts);
    }
    @Test void gateFailurePreventsProductAdapter(){
        var started=new AtomicBoolean();var p=new MemoryPorts(Fault.GATE_FAILURE){@Override public void start(Verified binding){started.set(true);frozenProductAcceptance("NONE");}};
        assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p));assertFalse(started.get());
    }
}
