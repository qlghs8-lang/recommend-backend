package com.example.recommend.chat.config;

import java.io.IOException;
import java.math.BigDecimal;
import java.nio.ByteBuffer;
import java.nio.channels.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.hash;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;

/** Separate append-only reservation journal; structural bypasses consume no reservation or provider attempt. */
final class EvidenceResponsibilityJournal implements AutoCloseable {
    static final String PROTOCOL="EVIDENCE_RESPONSIBILITY_LIVE_V1",PRIOR="1.701286200";
    record Step(String batchId,String fingerprint,boolean serverOnly,String wireSha256,int wireBytes,
                long inputTokenProxy,int outputAllowance,String reservedUsd) { }
    record Header(String protocol,String domain,String policySha256,String planSha256,String historySha256,
                  String priorReservedUsd,String capUsd,List<Step> steps) {
        Header {steps=List.copyOf(steps);}
    }
    record Outcome(String batchId,String status,String responseSha256,Long inputTokens,Long cachedTokens,
                   Long outputTokens,Long reasoningTokens,boolean cancelRequested,boolean localCallTerminated) { }
    record Snapshot(Header header,boolean started,boolean ended,int processed,int bypasses,int attempts,
                    int usageKnown,int usageUnknown,String sessionReservedUsd,String cumulativeReservedUsd,
                    List<Outcome> outcomes,String actualBilledUsd) { }
    record Entry(int sequence,String previous,String type,String data,String sha256) { }
    interface Fault {void afterWrite(String type,boolean forced) throws IOException;}
    static final class Blocked extends RuntimeException {Blocked(){super("Split evaluation journal blocked; preserve and review");}}
    private final Header header;private final Fault fault;
    private FileChannel lockChannel,channel;private FileLock lock;
    private int sequence,processed,bypasses,attempts;private String previous="0".repeat(64);
    private boolean started,ended,owner,poisoned,pending;
    private BigDecimal reserved=BigDecimal.ZERO;private final List<Outcome> outcomes=new ArrayList<>();
    private static void need(boolean value){if(!value)throw new Blocked();}
    static BigDecimal amount(long input,int output) {
        return new BigDecimal("0.55").multiply(BigDecimal.valueOf(input))
                .add(new BigDecimal("0.825").multiply(BigDecimal.valueOf(output))).movePointLeft(6);
    }
    static void validate(Header h) {
        need(h!=null&&PROTOCOL.equals(h.protocol())&&Set.of("LIVE","TEST").contains(h.domain())&&PRIOR.equals(h.priorReservedUsd())
                &&h.steps().size()>0&&h.steps().size()<=20&&new BigDecimal(h.capUsd()).signum()>0
                &&new BigDecimal(h.capUsd()).compareTo(new BigDecimal("0.50"))<=0);
        for(var pin:List.of(h.policySha256(),h.planSha256(),h.historySha256()))need(pin.matches("[a-f0-9]{64}"));
        var ids=new HashSet<String>();BigDecimal total=BigDecimal.ZERO;int calls=0;
        for(var s:h.steps()) {
            need(ids.add(s.batchId())&&s.batchId().matches("[A-Za-z0-9_-]{1,60}")&&s.fingerprint().matches("[a-f0-9]{64}"));
            if(s.serverOnly())need(s.wireSha256()==null&&s.wireBytes()==0&&s.inputTokenProxy()==0&&s.outputAllowance()==0&&s.reservedUsd().equals("0"));
            else {
                calls++;need(s.wireSha256()!=null&&s.wireSha256().matches("[a-f0-9]{64}")&&s.wireBytes()>0
                        &&s.inputTokenProxy()==s.wireBytes()+16384L&&s.inputTokenProxy()<=272000&&s.outputAllowance()>=16&&s.outputAllowance()<=4096
                        &&new BigDecimal(s.reservedUsd()).compareTo(amount(s.inputTokenProxy(),s.outputAllowance()))==0);
                total=total.add(new BigDecimal(s.reservedUsd()));
            }
        }
        need(calls<=17&&total.compareTo(new BigDecimal(h.capUsd()))<=0&&total.add(new BigDecimal(PRIOR)).compareTo(new BigDecimal("3"))<=0);
    }
    static EvidenceResponsibilityJournal open(Path dir,Header h){return open(dir,h,(t,f)->{});}
    static EvidenceResponsibilityJournal open(Path dir,Header h,Fault fault){return new EvidenceResponsibilityJournal(dir,h,fault);}
    private EvidenceResponsibilityJournal(Path dir,Header h,Fault fault) {
        header=Objects.requireNonNull(h);this.fault=Objects.requireNonNull(fault);
        try {
            validate(h);dir=dir.toAbsolutePath().normalize();Files.createDirectories(dir);
            for(Path p=dir;p!=null;p=p.getParent())need(!Files.isSymbolicLink(p));
            var file=dir.resolve("journal.jsonl");var lockFile=dir.resolve("run.lock");need(!Files.isSymbolicLink(file)&&!Files.isSymbolicLink(lockFile));
            lockChannel=FileChannel.open(lockFile,StandardOpenOption.CREATE,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
            lock=lockChannel.tryLock();need(lock!=null);boolean fresh;
            try{channel=FileChannel.open(file,StandardOpenOption.CREATE_NEW,StandardOpenOption.READ,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);fresh=true;}
            catch(FileAlreadyExistsException e){channel=FileChannel.open(file,StandardOpenOption.READ,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);fresh=false;}
            if(fresh)append("HEADER",JSON.writeValueAsString(h));else replay();
        }catch(Exception ignored){close();throw new Blocked();}
    }
    private void replay() throws IOException {
        need(channel.size()>0&&channel.size()<=524288);var buffer=ByteBuffer.allocate((int)channel.size());
        while(buffer.hasRemaining())need(channel.read(buffer)>0);
        String text=StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(buffer.array())).toString();need(text.endsWith("\n"));
        for(var line:text.split("\n")) {
            var n=JSON.readTree(line);need(n.isObject()&&n.size()==5&&n.get("sequence").isIntegralNumber());
            for(var field:List.of("previous","type","data","sha256"))need(n.get(field).isString());
            var e=JSON.readValue(line,Entry.class);need(e.sequence()==sequence&&previous.equals(e.previous())
                    &&e.sha256().equals(hash(e.sequence()+"\n"+e.previous()+"\n"+e.type()+"\n"+e.data())));
            apply(e.type(),e.data());previous=e.sha256();sequence++;
        }
    }
    private void append(String type,String data) {
        need(!poisoned&&channel!=null&&channel.isOpen()&&lock!=null&&lock.isValid());
        try {
            // Validate transition before writing, then apply after force using a replay-independent transition check.
            transition(type,data);
            var e=new Entry(sequence,previous,type,data,hash(sequence+"\n"+previous+"\n"+type+"\n"+data));
            var bytes=ByteBuffer.wrap((JSON.writeValueAsString(e)+"\n").getBytes(StandardCharsets.UTF_8));need(channel.size()+bytes.remaining()<=524288);
            channel.position(channel.size());while(bytes.hasRemaining())channel.write(bytes);
            fault.afterWrite(type,false);channel.force(true);fault.afterWrite(type,true);
            apply(type,data);previous=e.sha256();sequence++;
        }catch(Exception ignored){poisoned=true;throw new Blocked();}
    }
    private Step next(){need(processed<header.steps().size());return header.steps().get(processed);}
    private void transition(String type,String data) {
        switch(type) {
            case "HEADER"->need(sequence==0&&JSON.writeValueAsString(header).equals(data));
            case "START"->need(sequence==1&&!started&&data.equals(header.planSha256()));
            case "BYPASS"->need(started&&!ended&&!pending&&next().serverOnly()&&data.equals(JSON.writeValueAsString(next())));
            case "RESERVE"->need(started&&!ended&&!pending&&!next().serverOnly()&&data.equals(JSON.writeValueAsString(next())));
            case "RESULT"->{
                need(started&&!ended&&pending);var o=JSON.readValue(data,Outcome.class);var s=next();
                need(o.batchId().equals(s.batchId())&&o.status().matches("[A-Z_]{1,60}")
                        &&(o.responseSha256()==null||o.responseSha256().matches("[a-f0-9]{64}")));
                if(o.inputTokens()!=null)need(o.cachedTokens()!=null&&o.outputTokens()!=null&&o.reasoningTokens()!=null
                        &&o.inputTokens()>=0&&o.inputTokens()<=s.inputTokenProxy()&&o.cachedTokens()>=0&&o.cachedTokens()<=o.inputTokens()
                        &&o.outputTokens()>=0&&o.outputTokens()<=s.outputAllowance()&&o.reasoningTokens()>=0&&o.reasoningTokens()<=o.outputTokens());
                else need(o.cachedTokens()==null&&o.outputTokens()==null&&o.reasoningTokens()==null);
            }
            case "END"->{
                need(started&&!ended&&!pending&&data.matches("[A-Z_]{1,60}"));
                if(data.equals("COMPLETE")||data.equals("EVALUATION_COMPLETE_CONTRACT_ONLY"))need(processed==header.steps().size());
            }
            default->throw new Blocked();
        }
    }
    private void apply(String type,String data) {
        transition(type,data);
        switch(type) {
            case "HEADER"->{ }
            case "START"->started=true;
            case "BYPASS"->{processed++;bypasses++;}
            case "RESERVE"->{reserved=reserved.add(new BigDecimal(next().reservedUsd()));pending=true;attempts++;}
            case "RESULT"->{outcomes.add(JSON.readValue(data,Outcome.class));pending=false;processed++;}
            case "END"->ended=true;
        }
    }
    synchronized void start(){need(!started&&!poisoned);append("START",header.planSha256());owner=true;}
    synchronized void bypass(Step s){need(owner&&!poisoned);append("BYPASS",JSON.writeValueAsString(s));}
    synchronized void reserve(Step s){need(owner&&!poisoned);append("RESERVE",JSON.writeValueAsString(s));}
    synchronized void result(Outcome o){need(owner&&!poisoned);append("RESULT",JSON.writeValueAsString(o));}
    synchronized void end(String status){need(owner&&!poisoned);append("END",status);owner=false;}
    synchronized Snapshot snapshot() {
        int known=(int)outcomes.stream().filter(o->o.inputTokens()!=null).count();
        return new Snapshot(header,started,ended,processed,bypasses,attempts,known,attempts-known,reserved.toPlainString(),
                reserved.add(new BigDecimal(PRIOR)).toPlainString(),List.copyOf(outcomes),"UNKNOWN");
    }
    @Override public synchronized void close() {
        owner=false;try{if(channel!=null)channel.close();}catch(IOException ignored){}
        try{if(lock!=null)lock.close();}catch(IOException ignored){}
        try{if(lockChannel!=null)lockChannel.close();}catch(IOException ignored){}
    }
}
