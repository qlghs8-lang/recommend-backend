package com.example.recommend.chat.config;

import java.io.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static com.example.recommend.chat.config.ExternalRegistryBoundDriver.*;
import static com.example.recommend.chat.config.ExternalRegistryGatedCandidate.*;

class ExternalRegistryGatedCandidateTest {
    static String receipt(int n){return "ALLOW|"+n+"|"+"b".repeat(64)+"|"+"a".repeat(32)+"|"+"c".repeat(32)+"|"+"d".repeat(64)+"|"+"e".repeat(64)+"\n";}
    static String all(){return receipt(1)+receipt(2)+receipt(3)+receipt(4);}
    static StdioPorts ports(String text){return new StdioPorts(new StringReader(text),new PrintWriter(new StringWriter()),()->{});}
    @Test void fullProtocolReachesSharedBoundaryAndContinuation(){var p=ports(all());new ExternalRegistryBoundDriver().execute(p);assertEquals(4,p.gates);assertEquals(1,p.starts);assertEquals("c".repeat(32),p.receipt.owner());}
    @Test void denyAtEveryGatePreventsStart(){for(int n=1;n<=4;n++){String text="";for(int i=1;i<n;i++)text+=receipt(i);text+="DENY|"+n+"\n";var p=ports(text);assertEquals(Stage.GATE,assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p)).stage);assertEquals(0,p.starts);}}
    @Test void wrongSequenceMalformedShapeAndCanaryDoNotPass(){for(String line:new String[]{receipt(2),"ALLOW|1|CANARY_DO_NOT_EMIT\n",receipt(1).replace("|1|","|01|"),receipt(1).replace("b".repeat(64),"B".repeat(64))}){var p=ports(line);var e=assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p));assertEquals("BOUND_DRIVER_GATE",e.getMessage());assertNull(e.getCause());assertEquals(0,p.starts);}}
    @Test void receiptDriftBeforeHelloIsBlocked(){var p=ports(receipt(1)+receipt(2).replace("d".repeat(64),"f".repeat(64)));assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p));assertEquals(0,p.hellos+p.starts);}
    @Test void eofLongLineAndControlsAreBounded(){for(String text:new String[]{"","x".repeat(513)+"\n",receipt(1).replace("ALLOW","AL\0LOW"),receipt(1).replace("ALLOW","ALéLOW")}){var p=ports(text);assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p));assertEquals(0,p.starts);}}
    @Test void windowsNewlineIsAccepted(){var p=ports(all().replace("\n","\r\n"));new ExternalRegistryBoundDriver().execute(p);assertEquals(1,p.starts);}
    @Test void gateReceiptRequiredBeforeAnyContinuation(){var p=ports("DENY|1\n");new ExternalRegistryBoundDriver();assertThrows(Stopped.class,()->new ExternalRegistryBoundDriver().execute(p));assertEquals(0,p.claims+p.runs+p.hellos+p.starts);}
    @Test void continuationFailureIsConsumedWithFixedCode(){var p=new StdioPorts(new StringReader(all()),new PrintWriter(new StringWriter()),()->{throw new AssertionError("CANARY_DO_NOT_EMIT");});var driver=new ExternalRegistryBoundDriver();assertEquals(Stage.START,assertThrows(Stopped.class,()->driver.execute(p)).stage);assertEquals(Stage.CONSUMED,assertThrows(Stopped.class,()->driver.execute(p)).stage);assertEquals(1,p.starts);}
}
