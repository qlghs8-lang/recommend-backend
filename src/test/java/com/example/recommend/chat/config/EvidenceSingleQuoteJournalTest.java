package com.example.recommend.chat.config;

import org.junit.jupiter.api.Test;
import java.io.IOException;
import java.math.BigDecimal;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import static com.example.recommend.chat.config.EvidenceSingleQuoteJournal.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.hash;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;
import static org.junit.jupiter.api.Assertions.*;

public class EvidenceSingleQuoteJournalTest {
    static Path directory() throws IOException{return Files.createTempDirectory(Path.of("target"),"evidence-journal-");}
    static Header header() {
        var q=new Quote("SYNTH-B01",hash("public-wire"),100,16484,4096,amount(16484,4096).toPlainString());
        return new Header("EVIDENCE_SINGLE_QUOTE_V1","TEST",hash("policy"),hash("plan"),hash("history"),"1.345262950","0.50",List.of(q));
    }
    static Outcome known(){return new Outcome("SYNTH-B01","CONTRACT_CHECKED",hash("synthetic response"),100L,20L,50L,10L,false,false);}
    @Test void forcedReservationIsVisibleBeforeDispatchAndReplaysWithNoRefund() throws Exception {
        var dir=directory();var h=header();
        try(var j=open(dir,h,(type,forced)->{if(type.equals("RESERVE")&&forced)assertTrue(Files.readString(dir.resolve("journal.jsonl")).contains("RESERVE"));})) {
            j.start();j.reserve(h.quotes().get(0));assertEquals(1,j.snapshot().usageUnknown());j.result(known());j.end("COMPLETE");
        }
        try(var j=open(dir,h)){var s=j.snapshot();assertTrue(s.started());assertTrue(s.ended());assertEquals(1,s.usageKnown());
            assertEquals(0,s.usageUnknown());assertEquals(0,new BigDecimal(h.quotes().get(0).reservedUsd()).compareTo(new BigDecimal(s.sessionReservedUsd())));
            assertThrows(Blocked.class,j::start);assertEquals("UNKNOWN",s.actualBilledUsd());}
    }
    @Test void crashAfterReservationRemainsUnknownAndCannotBeResumed() throws Exception {
        var dir=directory();var h=header();try(var j=open(dir,h)){j.start();j.reserve(h.quotes().get(0));}
        try(var j=open(dir,h)){assertEquals(1,j.snapshot().usageUnknown());assertFalse(j.snapshot().ended());assertThrows(Blocked.class,j::start);assertThrows(Blocked.class,()->j.reserve(h.quotes().get(0)));}
    }
    @Test void writeOrForceAcknowledgementFailureNeverReachesDispatchAndPoisonsOwner() throws Exception {
        for(boolean forced:List.of(false,true)) {
            var dir=directory();var h=header();int[] calls={0};
            try(var j=open(dir,h,(type,done)->{if(type.equals("RESERVE")&&done==forced)throw new IOException("synthetic disk failure");})) {
                j.start();assertThrows(Blocked.class,()->{j.reserve(h.quotes().get(0));calls[0]++;});assertEquals(0,calls[0]);
                assertThrows(Blocked.class,()->j.reserve(h.quotes().get(0)));
            }
            try(var j=open(dir,h)){assertEquals(1,j.snapshot().attempts());assertThrows(Blocked.class,j::start);}
        }
    }
    @Test void emptyTruncatedTamperedOrDuplicateFieldJournalFailsClosed() throws Exception {
        for(String kind:List.of("empty","truncated","tampered","duplicate")) {
            var dir=directory();var h=header();try(var j=open(dir,h)){j.start();j.reserve(h.quotes().get(0));}
            var path=dir.resolve("journal.jsonl");var content=Files.readString(path);
            String changed=switch(kind){case "empty"->"";case "truncated"->content+"{";case "tampered"->content.replace("RESERVE","REFUND");default->content.replaceFirst("\\\"sequence\\\":0","\"sequence\":0,\"sequence\":0");};
            Files.writeString(path,changed);assertThrows(Blocked.class,()->open(dir,h));assertEquals(changed,Files.readString(path));
        }
    }
    @Test void overlappingOwnersAndAnotherJvmAreExcludedByTheSameFileLock() throws Exception {
        var dir=directory();var h=header();try(var j=open(dir,h)) {
            assertThrows(Blocked.class,()->open(dir,h));
            var java=Path.of(System.getProperty("java.home"),"bin","java.exe");
            String cp=System.getProperty("surefire.test.class.path",System.getProperty("java.class.path"));
            var process=new ProcessBuilder(java.toString(),"-cp",cp,EvidenceSingleQuoteJournalTest.class.getName(),dir.toAbsolutePath().toString()).redirectErrorStream(true).start();
            assertTrue(process.waitFor(15,TimeUnit.SECONDS));assertEquals(0,process.exitValue(),new String(process.getInputStream().readAllBytes()));
        }
    }
    public static void main(String[] args) {
        try(var ignored=open(Path.of(args[0]),header())){System.exit(9);}catch(Blocked expected){System.exit(0);}
    }
    @Test void policyOrPlannedWireDriftCannotReuseAnExistingJournal() throws Exception {
        var dir=directory();var h=header();try(var j=open(dir,h)){j.start();}
        var changed=new Header(h.protocol(),h.domain(),hash("changed policy"),h.planSha256(),h.historySha256(),h.priorReservedUsd(),h.capUsd(),h.quotes());
        assertThrows(Blocked.class,()->open(dir,changed));
    }
    @Test void duplicateOutOfOrderOrUnreservedAttemptsCannotDispatch() throws Exception {
        var h=header();try(var j=open(directory(),h)) {
            assertThrows(Blocked.class,()->j.reserve(h.quotes().get(0)));j.start();j.reserve(h.quotes().get(0));
            assertThrows(Blocked.class,()->j.reserve(h.quotes().get(0)));j.result(known());
            assertThrows(Blocked.class,()->j.reserve(h.quotes().get(0)));assertEquals(1,j.snapshot().attempts());
        }
    }
    @Test void deterministicUnknownOutcomeEvidenceContainsNoPayloadOrCredentials() throws Exception {
        var h=header();var dir=directory();Snapshot snapshot;
        try(var j=open(dir,h)){j.start();j.reserve(h.quotes().get(0));j.result(new Outcome("SYNTH-B01","TIMEOUT_OUTCOME_UNKNOWN",null,null,null,null,null,true,true));j.end("STOPPED");snapshot=j.snapshot();}
        var out=Path.of("target/evidence-single-quote-20261127");Files.createDirectories(out);
        Files.writeString(out.resolve("journal-fixture-summary.json"),JSON.writerWithDefaultPrettyPrinter().writeValueAsString(snapshot));
        assertEquals(1,snapshot.usageUnknown());assertTrue(snapshot.outcomes().get(0).cancelRequested());
        assertFalse(Files.readString(dir.resolve("journal.jsonl")).contains("synthetic response"));
    }
}
