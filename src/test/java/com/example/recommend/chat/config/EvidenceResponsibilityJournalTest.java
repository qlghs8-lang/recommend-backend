package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import static com.example.recommend.chat.config.EvidenceResponsibilityJournal.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.hash;
import static org.junit.jupiter.api.Assertions.*;

public class EvidenceResponsibilityJournalTest {
    static Path directory() throws IOException{return Files.createTempDirectory(Path.of("target"),"split-journal-test-");}
    static Header header() {
        var semantic=new Step("SYNTH-B01",hash("fingerprint"),false,hash("public-wire"),100,16484,4096,amount(16484,4096).toPlainString());
        var server=new Step("SYNTH-B02",hash("structural"),true,null,0,0,0,"0");
        return new Header(PROTOCOL,"TEST",hash("policy"),hash("plan"),hash("history"),PRIOR,"0.50",List.of(semantic,server));
    }
    static Outcome known(){return new Outcome("SYNTH-B01","CONTRACT_CHECKED",hash("public response"),100L,20L,50L,10L,false,false);}
    @Test void forcedReservationAndUnchargedBypassReplayInPlanOrder() throws Exception {
        var dir=directory();var h=header();
        try(var j=open(dir,h,(t,f)->{if(t.equals("RESERVE")&&f)assertTrue(Files.readString(dir.resolve("journal.jsonl")).contains("RESERVE"));})) {
            j.start();j.reserve(h.steps().get(0));assertEquals(1,j.snapshot().usageUnknown());j.result(known());j.bypass(h.steps().get(1));j.end("COMPLETE");
        }
        try(var j=open(dir,h)) {
            var s=j.snapshot();assertTrue(s.started());assertTrue(s.ended());assertEquals(2,s.processed());assertEquals(1,s.bypasses());
            assertEquals(1,s.attempts());assertEquals(1,s.usageKnown());assertEquals(h.steps().get(0).reservedUsd(),s.sessionReservedUsd());
            assertThrows(Blocked.class,j::start);assertEquals("UNKNOWN",s.actualBilledUsd());
        }
    }
    @Test void crashAfterReservationCannotResumeOrRefundAndUsageRemainsUnknown() throws Exception {
        var dir=directory();var h=header();try(var j=open(dir,h)){j.start();j.reserve(h.steps().get(0));}
        try(var j=open(dir,h)) {
            assertEquals(1,j.snapshot().attempts());assertEquals(1,j.snapshot().usageUnknown());assertFalse(j.snapshot().ended());
            assertEquals(h.steps().get(0).reservedUsd(),j.snapshot().sessionReservedUsd());assertThrows(Blocked.class,j::start);
            assertThrows(Blocked.class,()->j.result(known()));
        }
    }
    @Test void failedWriteOrForceAcknowledgementPreventsDispatchAndPoisonsOwner() throws Exception {
        for(boolean forced:List.of(false,true)) {
            var dir=directory();var h=header();var calls=new int[]{0};
            try(var j=open(dir,h,(t,f)->{if(t.equals("RESERVE")&&f==forced)throw new IOException("synthetic disk failure");})) {
                j.start();assertThrows(Blocked.class,()->{j.reserve(h.steps().get(0));calls[0]++;});assertEquals(0,calls[0]);
                assertThrows(Blocked.class,()->j.reserve(h.steps().get(0)));
            }
            try(var j=open(dir,h)){assertEquals(1,j.snapshot().usageUnknown());assertThrows(Blocked.class,j::start);}
        }
    }
    @Test void emptyTruncatedTamperedAndDuplicateKeyJournalsFailClosed() throws Exception {
        for(String kind:List.of("empty","truncated","tampered","duplicate")) {
            var dir=directory();var h=header();try(var j=open(dir,h)){j.start();j.reserve(h.steps().get(0));}
            var file=dir.resolve("journal.jsonl");var text=Files.readString(file);
            String bad=switch(kind){case "empty"->"";case "truncated"->text+"{";case "tampered"->text.replace("RESERVE","REFUND");
                default->text.replaceFirst("\"sequence\":0","\"sequence\":0,\"sequence\":0");};
            Files.writeString(file,bad);assertThrows(Blocked.class,()->open(dir,h));assertEquals(bad,Files.readString(file));
        }
    }
    @Test void oneLockExcludesAnotherOwnerAndAnotherJvm() throws Exception {
        var dir=directory();try(var ignored=open(dir,header())) {
            assertThrows(Blocked.class,()->open(dir,header()));
            var java=Path.of(System.getProperty("java.home"),"bin","java.exe");String cp=System.getProperty("surefire.test.class.path",System.getProperty("java.class.path"));
            var p=new ProcessBuilder(java.toString(),"-cp",cp,EvidenceResponsibilityJournalTest.class.getName(),dir.toAbsolutePath().toString()).redirectErrorStream(true).start();
            assertTrue(p.waitFor(15,TimeUnit.SECONDS));assertEquals(0,p.exitValue(),new String(p.getInputStream().readAllBytes()));
        }
    }
    public static void main(String[] args){try(var ignored=open(Path.of(args[0]),header())){System.exit(9);}catch(Blocked expected){System.exit(0);}}
    @Test void headerAndWireDriftCannotReuseAnExistingJournal() throws Exception {
        var dir=directory();var h=header();try(var j=open(dir,h)){j.start();}
        var changed=new Header(h.protocol(),h.domain(),hash("changed"),h.planSha256(),h.historySha256(),PRIOR,h.capUsd(),h.steps());
        assertThrows(Blocked.class,()->open(dir,changed));
    }
    @Test void bypassCannotBeReservedAndSemanticCannotBeBypassedOrRepeated() throws Exception {
        var h=header();try(var j=open(directory(),h)){j.start();assertThrows(Blocked.class,()->j.bypass(h.steps().get(0)));}
        try(var j=open(directory(),h)){j.start();j.reserve(h.steps().get(0));assertThrows(Blocked.class,()->j.reserve(h.steps().get(0)));}
        try(var j=open(directory(),h)){j.start();j.reserve(h.steps().get(0));j.result(known());assertThrows(Blocked.class,()->j.reserve(h.steps().get(1)));}
        try(var j=open(directory(),h)){j.start();assertThrows(Blocked.class,()->j.end("EVALUATION_COMPLETE_CONTRACT_ONLY"));}
    }
    @Test void invalidMoneyOrBypassCostFailsBeforeJournalCreation() throws Exception {
        var h=header();var dir=directory();
        for(String cap:List.of("0","0.000001","0.51")) {
            var changed=new Header(h.protocol(),h.domain(),h.policySha256(),h.planSha256(),h.historySha256(),PRIOR,cap,h.steps());
            assertThrows(Blocked.class,()->open(dir,changed));assertFalse(Files.exists(dir.resolve("journal.jsonl")));
        }
        var bad=new Step("SYNTH-B02",hash("structural"),true,null,0,0,0,"0.01");
        var changed=new Header(h.protocol(),h.domain(),h.policySha256(),h.planSha256(),h.historySha256(),PRIOR,"0.50",List.of(h.steps().get(0),bad));
        assertThrows(Blocked.class,()->open(dir,changed));
    }
}
