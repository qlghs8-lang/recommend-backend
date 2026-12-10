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

/** One fixed evaluation, one durable append-only journal, one process lock. Never resumes or refunds a started run. */
final class EvidenceSingleQuoteJournal implements AutoCloseable {
    record Quote(String batchId,String wireSha256,int wireBytes,long inputTokenProxy,int outputAllowance,String reservedUsd) { }
    record Header(String protocol,String domain,String policySha256,String planSha256,String historySha256,
                  String priorReservedUsd,String capUsd,List<Quote> quotes) {
        Header {quotes=List.copyOf(quotes);}
    }
    record Outcome(String batchId,String status,String responseSha256,Long inputTokens,Long cachedTokens,
                   Long outputTokens,Long reasoningTokens,boolean cancelRequested,boolean localCallTerminated) { }
    record Snapshot(Header header,boolean started,boolean ended,int attempts,int usageKnown,int usageUnknown,
                    String sessionReservedUsd,String cumulativeReservedUsd,List<Outcome> outcomes,String actualBilledUsd) { }
    record Entry(int sequence,String previous,String type,String data,String sha256) { }
    interface Fault {void afterWrite(String type,boolean forced) throws IOException;}
    static final class Blocked extends RuntimeException {Blocked(){super("Evaluation journal blocked; preserve files and review");}}
    private final Header header;
    private FileChannel lockChannel,channel;private FileLock lock;
    private final Fault fault;
    private boolean started,ended,owner,poisoned;
    private int sequence,attempts;private String previous="0".repeat(64);
    private BigDecimal reserved=BigDecimal.ZERO;
    private final List<Outcome> outcomes=new ArrayList<>();
    static EvidenceSingleQuoteJournal open(Path directory,Header header){return new EvidenceSingleQuoteJournal(directory,header,(t,f)->{});}
    static EvidenceSingleQuoteJournal open(Path directory,Header header,Fault fault){return new EvidenceSingleQuoteJournal(directory,header,fault);}
    private static void require(boolean condition){if(!condition)throw new Blocked();}
    private EvidenceSingleQuoteJournal(Path directory,Header header,Fault fault) {
        this.header=Objects.requireNonNull(header);this.fault=Objects.requireNonNull(fault);
        try {
            require(header.protocol().equals("EVIDENCE_SINGLE_QUOTE_V1")&&Set.of("LIVE","TEST").contains(header.domain())
                    &&header.quotes().size()>0&&header.quotes().size()<=20
                    &&new BigDecimal(header.priorReservedUsd()).compareTo(new BigDecimal("1.345262950"))==0
                    &&new BigDecimal(header.capUsd()).signum()>0&&new BigDecimal(header.capUsd()).compareTo(new BigDecimal("0.50"))<=0);
            var ids=new HashSet<String>();BigDecimal total=BigDecimal.ZERO;
            for(var q:header.quotes()) {
                require(ids.add(q.batchId())&&q.batchId().matches("[A-Za-z0-9_-]{1,60}")&&q.wireSha256().matches("[a-f0-9]{64}")
                        &&q.wireBytes()>0&&q.inputTokenProxy()==q.wireBytes()+16384L&&q.inputTokenProxy()<=272000
                        &&q.outputAllowance()>=16&&q.outputAllowance()<=4096&&new BigDecimal(q.reservedUsd()).compareTo(amount(q.inputTokenProxy(),q.outputAllowance()))==0);
                total=total.add(new BigDecimal(q.reservedUsd()));
            }
            require(total.compareTo(new BigDecimal(header.capUsd()))<=0
                    &&total.add(new BigDecimal(header.priorReservedUsd())).compareTo(new BigDecimal("3"))<=0);
            directory=directory.toAbsolutePath().normalize();Files.createDirectories(directory);
            for(Path p=directory;p!=null;p=p.getParent())require(!Files.isSymbolicLink(p));
            Path journal=directory.resolve("journal.jsonl"),lockPath=directory.resolve("run.lock");
            require(!Files.isSymbolicLink(journal)&&!Files.isSymbolicLink(lockPath));
            lockChannel=FileChannel.open(lockPath,StandardOpenOption.CREATE,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
            lock=lockChannel.tryLock();require(lock!=null);
            boolean fresh;
            try{channel=FileChannel.open(journal,StandardOpenOption.CREATE_NEW,StandardOpenOption.READ,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);fresh=true;}
            catch(FileAlreadyExistsException e){channel=FileChannel.open(journal,StandardOpenOption.READ,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);fresh=false;}
            if(fresh)append("HEADER",JSON.writeValueAsString(header));else replay();
        }catch(Exception ignored){close();throw new Blocked();}
    }
    static BigDecimal amount(long input,int output) {
        return new BigDecimal("0.55").multiply(BigDecimal.valueOf(input))
                .add(new BigDecimal("0.825").multiply(BigDecimal.valueOf(output))).movePointLeft(6);
    }
    private void replay() throws IOException {
        require(channel.size()>0&&channel.size()<=524288);var bytes=ByteBuffer.allocate((int)channel.size());
        while(bytes.hasRemaining())require(channel.read(bytes)>0);
        String content=StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes.array())).toString();
        require(content.endsWith("\n"));
        for(String line:content.split("\n")) {
            var node=JSON.readTree(line);require(node.isObject()&&node.size()==5);
            require(node.get("sequence").isIntegralNumber());
            for(var field:List.of("previous","type","data","sha256"))require(node.get(field).isString());
            var e=JSON.readValue(line,Entry.class);
            require(e.sequence()==sequence&&e.previous().equals(previous)&&e.sha256().equals(hash(e.sequence()+"\n"+e.previous()+"\n"+e.type()+"\n"+e.data())));
            apply(e.type(),e.data());previous=e.sha256();sequence++;
        }
    }
    private void append(String type,String data) {
        require(!poisoned&&channel!=null&&channel.isOpen()&&lock!=null&&lock.isValid());
        try {
            var e=new Entry(sequence,previous,type,data,hash(sequence+"\n"+previous+"\n"+type+"\n"+data));
            byte[] bytes=(JSON.writeValueAsString(e)+"\n").getBytes(StandardCharsets.UTF_8);
            require(channel.size()+bytes.length<=524288);channel.position(channel.size());var buffer=ByteBuffer.wrap(bytes);
            while(buffer.hasRemaining())channel.write(buffer);
            fault.afterWrite(type,false);channel.force(true);fault.afterWrite(type,true);
            apply(type,data);previous=e.sha256();sequence++;
        }catch(Exception ignored){poisoned=true;throw new Blocked();}
    }
    private void apply(String type,String data) {
        switch(type) {
            case "HEADER"->require(sequence==0&&JSON.writeValueAsString(header).equals(data));
            case "START"->{require(sequence==1&&!started&&data.equals(header.planSha256()));started=true;}
            case "RESERVE"->{
                require(started&&!ended&&attempts<header.quotes().size()&&outcomes.size()==attempts);
                require(data.equals(JSON.writeValueAsString(header.quotes().get(attempts))));
                reserved=reserved.add(new BigDecimal(header.quotes().get(attempts).reservedUsd()));attempts++;
            }
            case "RESULT"->{
                require(started&&!ended&&attempts==outcomes.size()+1);var o=JSON.readValue(data,Outcome.class);
                require(o.batchId().equals(header.quotes().get(attempts-1).batchId())&&o.status().matches("[A-Z_]{1,60}")
                        &&(o.responseSha256()==null||o.responseSha256().matches("[a-f0-9]{64}")));
                if(o.inputTokens()!=null)require(o.cachedTokens()!=null&&o.outputTokens()!=null&&o.reasoningTokens()!=null
                        &&o.inputTokens()>=0&&o.inputTokens()<=header.quotes().get(attempts-1).inputTokenProxy()
                        &&o.cachedTokens()>=0&&o.cachedTokens()<=o.inputTokens()&&o.outputTokens()>=0
                        &&o.outputTokens()<=header.quotes().get(attempts-1).outputAllowance()&&o.reasoningTokens()>=0&&o.reasoningTokens()<=o.outputTokens());
                else require(o.cachedTokens()==null&&o.outputTokens()==null&&o.reasoningTokens()==null);
                outcomes.add(o);
            }
            case "END"->{require(started&&!ended&&data.matches("[A-Z_]{1,60}"));ended=true;}
            default->throw new Blocked();
        }
    }
    synchronized void start(){require(!started&&!poisoned);append("START",header.planSha256());owner=true;}
    synchronized void reserve(Quote quote){require(owner&&!poisoned&&attempts<header.quotes().size()&&quote.equals(header.quotes().get(attempts)));append("RESERVE",JSON.writeValueAsString(quote));}
    synchronized void result(Outcome outcome){require(owner&&!poisoned);append("RESULT",JSON.writeValueAsString(outcome));}
    synchronized void end(String status){require(owner&&!poisoned);append("END",status);owner=false;}
    synchronized Snapshot snapshot() {
        int known=(int)outcomes.stream().filter(o->o.inputTokens()!=null).count();
        return new Snapshot(header,started,ended,attempts,known,attempts-known,reserved.toPlainString(),
                reserved.add(new BigDecimal(header.priorReservedUsd())).toPlainString(),List.copyOf(outcomes),"UNKNOWN");
    }
    @Override public synchronized void close() {
        owner=false;
        try{if(channel!=null)channel.close();}catch(IOException ignored){}
        try{if(lock!=null)lock.close();}catch(IOException ignored){}
        try{if(lockChannel!=null)lockChannel.close();}catch(IOException ignored){}
    }
}
