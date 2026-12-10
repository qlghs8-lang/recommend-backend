package com.example.recommend.chat.config;

import com.example.recommend.chat.client.CatalogCandidate;
import com.example.recommend.chat.service.RecommendationCriteria;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.LongSupplier;
import java.util.function.Supplier;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.*;

/** Test-only evaluation orchestration. No SDK, credentials, HTTP, DB, retries, or semantic oracle. */
final class EvidenceEvaluationRunner {
    static final String PROTOCOL="EVIDENCE_EVALUATION_REHEARSAL_V1";
    enum Mode { PREPARE_ONLY, SYNTHETIC_REHEARSAL, LIVE }
    enum Failure { RATE_LIMITED, PROVIDER_ERROR }
    record Limits(int maxAttempts,int maxTotalChars,int maxOutputTokens,long maxReservationUnits,
                  Duration perRequestTimeout,Duration runTimeout) {
        Limits {
            require(maxAttempts>=1&&maxAttempts<=20&&maxTotalChars>=1&&maxTotalChars<=196608
                    &&maxOutputTokens>=16&&maxOutputTokens<=4096&&maxReservationUnits>=1&&maxReservationUnits<=2000000
                    &&perRequestTimeout!=null&&!perRequestTimeout.isNegative()&&!perRequestTimeout.isZero()
                    &&perRequestTimeout.compareTo(Duration.ofSeconds(20))<=0
                    &&runTimeout!=null&&!runTimeout.isNegative()&&!runTimeout.isZero()
                    &&runTimeout.compareTo(Duration.ofSeconds(120))<=0);
        }
        static Limits defaults() {return new Limits(20,196608,4096,2000000,Duration.ofSeconds(20),Duration.ofSeconds(120));}
    }
    record CaseInput(String id,String question,RecommendationCriteria criteria,List<Long> baseline,List<Long> expansion,
                     Map<Long,CatalogCandidate> initialCatalog,Supplier<Map<Long,CatalogCandidate>> currentCatalog) { }
    record PlannedCase(String id,String poolState,String fingerprint,List<Long> candidateIds) { }
    record Batch(String id,String caseId,String parentFingerprint,Context context,
                 Supplier<Map<Long,CatalogCandidate>> currentCatalog) { }
    record Plan(List<PlannedCase> cases,List<Batch> batches) { }
    record Call(String batchId,String requestJson,int maxOutputTokens,Duration timeout) { }
    record Usage(long inputTokens,long outputTokens) { }
    record Completion(String text,boolean truncated,Usage usage) { }
    private record Received(Completion completion,Map<Long,CatalogCandidate> current,boolean snapshotReadFailed) { }
    interface Transport {Completion complete(Call call) throws Exception;}
    static final class TransportFailure extends Exception {
        final Failure kind;
        TransportFailure(Failure kind) {super("Synthetic transport failure");this.kind=Objects.requireNonNull(kind);}
    }
    record Attempt(String batchId,String caseId,String fingerprint,List<Long> candidateIds,String status,
                   long elapsedNanos,long reservedInputTokenProxy,int reservedOutputTokens,long reservedCostUnits,
                   boolean usageKnown,Usage usage,String responseSha256,Checked checked) { }
    record Report(String protocol,Mode mode,String status,List<PlannedCase> cases,List<Attempt> attempts,
                  int plannedBatches,int unattemptedBatches,int casesWithCompleteContractCoverage,int emptyCases,
                  int contractCheckedBatches,int failedBatches,int timeoutAttempts,long sumAttemptElapsedNanos,
                  int declaredSupported,int unknown,int insufficient,int contradicted,
                  int uncertainScope,long reservedInputTokenProxy,long reservedOutputTokens,long reservedCostUnits,
                  long observedInputTokens,long observedOutputTokens,long observedCostUnits,
                  int usageKnownAttempts,int usageUnknownAttempts,String costBasis,String actualBilledUsd,
                  int providerCalls,int retryRequests,String semanticQuality,int independentHumanReviews,
                  boolean applicationEligible,boolean meaningCertified) { }
    private static void require(boolean condition) {
        if(!condition)throw new IllegalArgumentException("Invalid evaluation preparation or limits");
    }
    static String hash(String input) {
        try {return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(input.getBytes(StandardCharsets.UTF_8)));}
        catch(Exception error) {throw new IllegalStateException("Cannot bind evaluation batch",error);}
    }
    static Plan prepare(List<CaseInput> inputs) {
        require(inputs!=null&&!inputs.isEmpty()&&inputs.size()<=8);
        var seen=new HashSet<String>();var cases=new ArrayList<PlannedCase>();var batches=new ArrayList<Batch>();
        for(var input:inputs) {
            require(input!=null&&input.id()!=null&&input.id().matches("[A-Za-z0-9_-]{1,40}")&&seen.add(input.id())
                    &&input.question()!=null&&!input.question().isBlank()
                    &&input.question().codePointCount(0,input.question().length())<=MAX_QUESTION
                    &&input.initialCatalog()!=null&&input.initialCatalog().size()<=MAX_CATALOG&&input.currentCatalog()!=null);
            var initial=Map.copyOf(input.initialCatalog());
            var pool=union(input.criteria(),input.baseline(),input.expansion(),initial);
            var ids=pool.entries().stream().map(e->e.snapshot().id()).toList();
            if(!pool.state().equals("DIAGNOSTIC_UNION")) {
                cases.add(new PlannedCase(input.id(),pool.state(),null,ids));continue;
            }
            var full=EvidenceUnionPrototype.prepare(input.question(),input.criteria(),input.baseline(),input.expansion(),initial);
            cases.add(new PlannedCase(input.id(),pool.state(),full.request().fingerprint(),ids));
            for(int start=0;start<pool.entries().size();start+=4) {
                var part=pool.entries().subList(start,Math.min(start+4,pool.entries().size()));
                var baseline=part.stream().filter(e->e.baselineRank()!=null).map(e->e.snapshot().id()).toList();
                var expansion=part.stream().filter(e->e.expansionRank()!=null)
                        .sorted(Comparator.comparingInt(Entry::expansionRank)).map(e->e.snapshot().id()).toList();
                var base=EvidenceUnionPrototype.prepare(input.question(),input.criteria(),baseline,expansion,initial);
                String batchId=input.id()+"-B"+String.format(Locale.ROOT,"%02d",start/4+1);
                var old=base.request();String fingerprint=hash(PROTOCOL+":"+full.request().fingerprint()+":"+batchId+":"+old.fingerprint());
                var request=new Request(old.protocol(),fingerprint,old.question(),old.conditions(),old.groups(),old.candidates(),old.instruction(),old.responseContract());
                String json=JSON.writeValueAsString(request);require(json.length()<=MAX_REQUEST);
                var context=new Context(base.criteria(),base.pool(),request,json);
                require(context.request().candidates().stream().map(CatalogCandidate::id).toList()
                        .equals(part.stream().map(e->e.snapshot().id()).toList()));
                batches.add(new Batch(batchId,input.id(),full.request().fingerprint(),context,input.currentCatalog()));
            }
        }
        return new Plan(List.copyOf(cases),List.copyOf(batches));
    }
    private static final class Ledger {
        int attempts,chars,known;
        long inputProxy,outputReserved,reservedUnits,inputObserved,outputObserved,observedUnits;
        boolean reserve(int length,Limits limits) {
            long input=4L*length+4096,units=input+2L*limits.maxOutputTokens(); // Synthetic units; no provider price assumption.
            if(length<1||length>MAX_REQUEST||attempts>=limits.maxAttempts()||chars+length>limits.maxTotalChars()
                    ||reservedUnits+units>limits.maxReservationUnits())return false;
            attempts++;chars+=length;inputProxy+=input;outputReserved+=limits.maxOutputTokens();reservedUnits+=units;return true;
        }
        boolean observe(Usage usage,long inputBound,int outputBound) {
            if(usage==null)return true;
            if(usage.inputTokens()<0||usage.outputTokens()<0||usage.inputTokens()>inputBound||usage.outputTokens()>outputBound)return false;
            known++;inputObserved+=usage.inputTokens();outputObserved+=usage.outputTokens();
            observedUnits+=usage.inputTokens()+2*usage.outputTokens();return true;
        }
    }
    static Report run(Plan plan,Mode mode,boolean liveOptIn,Transport transport,Limits limits,LongSupplier clock) {
        Objects.requireNonNull(plan);Objects.requireNonNull(mode);Objects.requireNonNull(limits);Objects.requireNonNull(clock);
        var ledger=new Ledger();var attempts=new ArrayList<Attempt>();
        // There is deliberately no installed live adapter. Flags cannot turn a rehearsal into a provider run.
        if(mode==Mode.LIVE)return report(plan,mode,liveOptIn?"LIVE_ADAPTER_REQUIRED":"LIVE_DISABLED",attempts,ledger);
        if(mode==Mode.PREPARE_ONLY)return report(plan,mode,"PREPARED_NOT_RUN",attempts,ledger);
        Objects.requireNonNull(transport);
        if(plan.batches().isEmpty())return report(plan,mode,"NO_CALLABLE_BATCHES",attempts,ledger);
        long started=clock.getAsLong();String status="TECHNICAL_REHEARSAL_COMPLETE";
        var executor=Executors.newSingleThreadExecutor(task->{var thread=new Thread(task,"evidence-evaluation-rehearsal");thread.setDaemon(true);return thread;});
        try {
            for(var batch:plan.batches()) {
                long before=clock.getAsLong(),elapsed=before-started;
                if(elapsed<0||elapsed>=limits.runTimeout().toNanos()) {status="STOPPED_RUN_DEADLINE";break;}
                if(Thread.currentThread().isInterrupted()) {status="STOPPED_INTERRUPTED";break;}
                String request=batch.context().requestJson();
                if(!ledger.reserve(request.length(),limits)) {status="STOPPED_BUDGET";break;}
                long inputBound=4L*request.length()+4096,cost=inputBound+2L*limits.maxOutputTokens();
                long timeout=Math.min(limits.perRequestTimeout().toNanos(),limits.runTimeout().toNanos()-elapsed);
                var call=new Call(batch.id(),request,limits.maxOutputTokens(),Duration.ofNanos(timeout));
                Future<Received> future=executor.submit(()->{
                    var completion=transport.complete(call);Map<Long,CatalogCandidate> current=null;boolean readFailed=false;
                    if(completion!=null&&!completion.truncated()&&completion.text()!=null&&completion.text().length()<=MAX_RESPONSE)
                        try {
                            var read=batch.currentCatalog().get();require(read!=null&&read.size()<=MAX_CATALOG);current=Map.copyOf(read);
                        }catch(RuntimeException error) {readFailed=true;}
                    return new Received(completion,current,readFailed);
                });
                String outcome="CONTRACT_CHECKED",responseHash=null;Usage usage=null;boolean known=false;Checked checked=null;
                try {
                    var received=future.get(timeout,TimeUnit.NANOSECONDS);var completion=received.completion();
                    if(completion==null)outcome="RESPONSE_INVALID";
                    else {
                        usage=completion.usage();
                        if(!ledger.observe(usage,inputBound,limits.maxOutputTokens())) {usage=null;outcome="USAGE_INVALID";}
                        else {
                            known=usage!=null;
                            if(completion.text()!=null&&completion.text().length()<=MAX_RESPONSE)responseHash=hash(completion.text());
                            if(clock.getAsLong()-started>=limits.runTimeout().toNanos())outcome="RUN_DEADLINE";
                            else if(completion.truncated())outcome="OUTPUT_TRUNCATED";
                            else if(completion.text()==null)outcome="RESPONSE_INVALID";
                            else if(completion.text().length()>MAX_RESPONSE)outcome="RESPONSE_TOO_LARGE";
                            else {
                                Map<Long,CatalogCandidate> current=received.current();
                                if(received.snapshotReadFailed())outcome="SNAPSHOT_READ_FAILED";
                                if(outcome.equals("CONTRACT_CHECKED")) {
                                    if(current==null||!unchanged(batch,current))outcome="SNAPSHOT_CHANGED";
                                    else try {checked=check(batch.context(),completion.text(),current);}
                                    catch(RuntimeException error) {outcome="CONTRACT_INVALID";}
                                }
                            }
                        }
                    }
                } catch(TimeoutException error) {future.cancel(true);outcome="REQUEST_TIMEOUT";}
                catch(InterruptedException error) {future.cancel(true);Thread.currentThread().interrupt();outcome="INTERRUPTED";}
                catch(ExecutionException error) {
                    outcome=error.getCause() instanceof TransportFailure failure?failure.kind.name():"TRANSPORT_ERROR";
                }
                if(outcome.equals("CONTRACT_CHECKED")&&clock.getAsLong()-started>=limits.runTimeout().toNanos()) {
                    outcome="RUN_DEADLINE";checked=null;
                }
                attempts.add(new Attempt(batch.id(),batch.caseId(),batch.context().request().fingerprint(),
                        batch.context().request().candidates().stream().map(CatalogCandidate::id).toList(),outcome,
                        Math.max(0,clock.getAsLong()-before),inputBound,limits.maxOutputTokens(),cost,known,usage,responseHash,checked));
                // Reservations are never refunded, including timeout/exception/invalid/no-usage. No retries or partial continuation.
                if(!outcome.equals("CONTRACT_CHECKED")) {status="STOPPED_"+outcome;break;}
            }
        } finally {executor.shutdownNow();}
        return report(plan,mode,status,attempts,ledger);
    }
    private static boolean unchanged(Batch batch,Map<Long,CatalogCandidate> current) {
        return batch.context().pool().entries().stream().allMatch(e->e.snapshot().equals(current.get(e.snapshot().id())));
    }
    private static Report report(Plan plan,Mode mode,String status,List<Attempt> attempts,Ledger ledger) {
        int checked=0,supported=0,unknown=0,insufficient=0,contradicted=0,uncertain=0,complete=0,empty=0;
        var covered=new HashMap<String,Set<Long>>();
        for(var attempt:attempts)if(attempt.checked()!=null) {
            checked++;var ids=covered.computeIfAbsent(attempt.caseId(),ignored->new HashSet<>());
            for(var review:attempt.checked().reviews()) {
                require(ids.add(review.id()));
                switch(review.decision()) {case SUPPORTED->supported++;case UNKNOWN->unknown++;case INSUFFICIENT_EVIDENCE->insufficient++;case CONTRADICTED->contradicted++;}
                if(review.scope()==Scope.UNCERTAIN)uncertain++;
            }
        }
        for(var c:plan.cases()) {
            if(c.candidateIds().isEmpty()) {empty++;continue;}
            if(new HashSet<>(c.candidateIds()).equals(covered.get(c.id())))complete++;
        }
        return new Report(PROTOCOL,mode,status,plan.cases(),List.copyOf(attempts),plan.batches().size(),
                plan.batches().size()-attempts.size(),complete,empty,checked,attempts.size()-checked,
                (int)attempts.stream().filter(a->a.status().equals("REQUEST_TIMEOUT")).count(),
                attempts.stream().mapToLong(Attempt::elapsedNanos).sum(),supported,unknown,insufficient,contradicted,uncertain,
                ledger.inputProxy,ledger.outputReserved,ledger.reservedUnits,ledger.inputObserved,ledger.outputObserved,ledger.observedUnits,
                ledger.known,ledger.attempts-ledger.known,"SYNTHETIC_UNITS_INPUT_1_OUTPUT_2_NOT_PROVIDER_PRICES","UNKNOWN",0,0,
                "UNJUDGED",0,false,false);
    }
}
