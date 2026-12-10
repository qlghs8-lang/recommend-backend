package com.example.recommend.chat.config;

import com.openai.client.OpenAIClientImpl;
import com.openai.core.*;
import com.openai.core.http.*;
import com.openai.errors.*;
import com.openai.models.responses.*;
import java.io.*;
import java.math.BigDecimal;
import java.net.Proxy;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static com.example.recommend.chat.config.CandidateRankingAuditTest.sha;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.hash;
import static com.example.recommend.chat.config.EvidenceResponsibilityJournal.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;

/** New opt-in public-development evaluator. No bean or automatic provider call; previous paid protocols are frozen. */
final class EvidenceResponsibilityEvaluation {
    static final Path SOURCE=EvidenceSingleQuoteEvaluation.SOURCE,EXECUTION=EvidenceSingleQuoteEvaluation.EXECUTION;
    static final String POLICY="src/test/resources/chat/evidence-responsibility-live-v1.json";
    static final Path CANONICAL_JOURNAL=SOURCE.resolve("target/evidence-responsibility-live-20261129/paid");
    record Batch(EvidenceEvaluationRunner.Batch original,EvidenceResponsibilityContract.Prepared context) { }
    record Prepared(EvidenceEvaluationRunner.Plan original,List<Batch> batches,Header header) {
        Prepared {batches=List.copyOf(batches);}
    }
    record Limits(Duration request,Duration run) {
        Limits {need(request!=null&&!request.isZero()&&!request.isNegative()&&request.compareTo(Duration.ofSeconds(20))<=0
                &&run!=null&&!run.isZero()&&!run.isNegative()&&run.compareTo(Duration.ofSeconds(420))<=0,"TIME_LIMIT_INVALID");}
        static Limits defaults(){return new Limits(Duration.ofSeconds(20),Duration.ofSeconds(420));}
    }
    record CheckedBatch(String batchId,String caseId,String status,EvidenceResponsibilityContract.Checked checked,
                        String rejectedPublicResponse) { }
    record Report(String protocol,String domain,String status,List<CheckedBatch> batches,int unattemptedBatches,
                  int localHttpCallsStarted,Snapshot accounting,String semanticQuality,int independentHumanReviews,
                  boolean wholeRequestVerified,boolean applicationEligible,boolean meaningCertified) { }
    static final class Stop extends RuntimeException {final String code;Stop(String code){super("Split evaluation: "+code);this.code=code;}}
    private static void need(boolean value,String code){if(!value)throw new Stop(code);}
    static EvidenceResponsibilitySdkAdapter.Call call(Batch b,Duration timeout) {
        return new EvidenceResponsibilitySdkAdapter.Call(b.original().id(),b.context(),4096,timeout);
    }
    static Step step(Batch b) {
        if(b.context().request().groups().isEmpty())return new Step(b.original().id(),b.context().request().fingerprint(),true,null,0,0,0,"0");
        byte[] wire=EvidenceResponsibilitySdkAdapter.wire(call(b,Duration.ofSeconds(20)));
        return new Step(b.original().id(),b.context().request().fingerprint(),false,hash(new String(wire,StandardCharsets.UTF_8)),
                wire.length,wire.length+16384L,4096,amount(wire.length+16384L,4096).toPlainString());
    }
    static Prepared bind(EvidenceEvaluationRunner.Plan base,String domain,String policySha,String historySha,String cap) {
        var batches=base.batches().stream().map(b->new Batch(b,EvidenceResponsibilityContract.prepare(b.context()))).toList();
        var steps=batches.stream().map(EvidenceResponsibilityEvaluation::step).toList();
        var contexts=batches.stream().map(b->hash(b.context().json())).toList();
        var h=new Header(PROTOCOL,domain,policySha,hash(JSON.writeValueAsString(base.cases())+JSON.writeValueAsString(contexts)+JSON.writeValueAsString(steps)),
                historySha,PRIOR,cap,steps);EvidenceResponsibilityJournal.validate(h);
        need(batches.size()<=20&&batches.stream().mapToInt(b->b.context().json().length()).sum()<=196608
                &&steps.stream().mapToLong(s->s.inputTokenProxy()+2L*s.outputAllowance()).sum()<=2000000,"PLAN_LIMIT_EXCEEDED");
        return new Prepared(base,batches,h);
    }
    static Prepared preflight(Path source,Path execution,Instant now,String domain) {
        try {
            var policy=JSON.readTree(Files.readString(source.resolve(POLICY)));
            need(sha(source.resolve(POLICY)).equals(sha(execution.resolve(POLICY))),"CHECKOUT_DRIFT");
            EvidenceSingleQuoteEvaluation.verifyPricing(policy.get("pricing"),now);
            need(policy.get("protocol").asString().equals(PROTOCOL)&&policy.get("model").asString().equals(EvidenceSdkAdapter.MODEL)
                    &&policy.get("priorReservedUsd").asString().equals(PRIOR)&&policy.get("capUsd").asString().equals("0.50")
                    &&policy.get("approvedUsd").asString().equals("3")&&policy.get("maxAttempts").asInt()==17
                    &&policy.get("serverOnlyBatches").asInt()==3&&policy.get("maxOutputTokens").asInt()==4096
                    &&policy.get("perRequestTimeoutSeconds").asInt()==20&&policy.get("runTimeoutSeconds").asInt()==420
                    &&policy.get("automaticRetries").asInt()==0,"POLICY_INVALID");
            for(var root:List.of(source,execution))for(var pin:policy.get("inputsSha256").properties())
                need(sha(root.resolve(pin.getKey())).equals(pin.getValue().asString()),"INPUT_DRIFT");
            // Original time is used only for read-only historical reconstruction, never for a new dispatch.
            var old=EvidenceSingleQuoteEvaluation.preflight(source,execution,Instant.parse("2026-11-28T18:06:10Z"),"TEST");
            var priorDir=source.resolve("target/evidence-single-quote-20261127/paid");
            for(var name:List.of("journal.jsonl","result.json"))need(sha(priorDir.resolve(name)).equals(policy.get("priorRun").get(name).asString()),"PRIOR_RUN_DRIFT");
            var report=JSON.readValue(Files.readString(priorDir.resolve("result.json")),EvidenceSingleQuoteEvaluation.RunReport.class);
            need(report.status().equals("EVALUATION_COMPLETE_CONTRACT_ONLY")&&report.domain().equals("LIVE")
                    &&report.accounting().header().planSha256().equals(old.header().planSha256()),"PRIOR_RUN_INVALID");
            try(var journal=EvidenceSingleQuoteJournal.open(priorDir,report.accounting().header())) {
                var s=journal.snapshot();need(s.started()&&s.ended()&&s.attempts()==20
                        &&JSON.writeValueAsString(s).equals(JSON.writeValueAsString(report.accounting()))&&s.cumulativeReservedUsd().equals(PRIOR),"PRIOR_ACCOUNTING_INVALID");
            }
            var p=bind(old.plan(),domain,sha(source.resolve(POLICY)),hash(old.header().historySha256()+JSON.writeValueAsString(policy.get("priorRun"))),"0.50");
            need(p.original().cases().size()==8&&p.batches().size()==20&&p.header().steps().stream().filter(Step::serverOnly).count()==3
                    &&p.original().cases().stream().mapToInt(c->c.candidateIds().size()).sum()==73,"FIXED_PLAN_INVALID");return p;
        }catch(EvidenceSingleQuoteEvaluation.Stop e){throw new Stop(e.code);}
        catch(Stop e){throw e;}catch(Exception ignored){throw new Stop("PREFLIGHT_FAILED");}
    }
    static Prepared withCeiling(Prepared p,String ceiling) {
        if(ceiling==null||ceiling.isBlank())return p;
        try {
            var requested=new BigDecimal(ceiling);need(requested.signum()>0&&requested.compareTo(new BigDecimal("3"))<=0,"CEILING_INVALID");
            var h=p.header();String cap=requested.min(new BigDecimal(h.capUsd())).toPlainString();
            var lowered=new Header(h.protocol(),h.domain(),h.policySha256(),h.planSha256(),h.historySha256(),h.priorReservedUsd(),cap,h.steps());
            try{EvidenceResponsibilityJournal.validate(lowered);}catch(Exception ignored){throw new Stop("CEILING_TOO_SMALL");}
            return new Prepared(p.original(),p.batches(),lowered);
        }catch(Stop e){throw e;}catch(Exception ignored){throw new Stop("CEILING_INVALID");}
    }
    private static void refresh(Prepared p) {
        if(!p.header().domain().equals("LIVE"))return;
        var fresh=preflight(SOURCE,EXECUTION,Instant.now(),"LIVE").header();var h=p.header();
        need(h.policySha256().equals(fresh.policySha256())&&h.planSha256().equals(fresh.planSha256())&&h.historySha256().equals(fresh.historySha256()),"LIVE_BINDING_CHANGED");
    }
    static EvidenceSingleQuoteJournal.Quote quote(Step s) {
        return new EvidenceSingleQuoteJournal.Quote(s.batchId(),s.wireSha256(),s.wireBytes(),s.inputTokenProxy(),s.outputAllowance(),s.reservedUsd());
    }
    private record Received(EvidenceSingleQuoteEvaluation.Payload payload,String status,EvidenceResponsibilityContract.Checked checked) { }
    static Report run(Prepared p,Path directory,Gateway gateway,Limits limits) {
        var bound=bind(p.original(),p.header().domain(),p.header().policySha256(),p.header().historySha256(),p.header().capUsd());
        need(bound.equals(p),"PLAN_CHANGED");
        need(p.header().domain().equals("LIVE")==gateway.live,"TRANSPORT_MODE_MISMATCH");
        if(p.header().domain().equals("LIVE"))need(directory.toAbsolutePath().normalize().equals(CANONICAL_JOURNAL),"SHARED_JOURNAL_REQUIRED");
        var rows=new ArrayList<CheckedBatch>();String status="EVALUATION_COMPLETE_CONTRACT_ONLY";
        var worker=Executors.newSingleThreadExecutor(r->{var t=new Thread(r,"split-live-evaluation");t.setDaemon(true);return t;});
        try(gateway) {
            refresh(p);
            try(var journal=EvidenceResponsibilityJournal.open(directory,p.header())) {
                refresh(p);journal.start();long start=System.nanoTime();
                for(int i=0;i<p.batches().size();i++) {
                    var b=p.batches().get(i);var s=p.header().steps().get(i);
                    long remaining=limits.run().toNanos()-(System.nanoTime()-start);
                    if(remaining<=0||Thread.currentThread().isInterrupted()){status="STOPPED_RUN_DEADLINE_OR_INTERRUPTED";break;}
                    refresh(p);need(s.equals(step(b)),"WIRE_CHANGED");
                    if(s.serverOnly()) {
                        var bypass=worker.submit(()->EvidenceResponsibilityContract.serverOnly(b.context(),b.original().currentCatalog().get()));
                        try {
                            var checked=bypass.get(Math.max(1,Math.min(limits.request().toNanos(),limits.run().toNanos()-(System.nanoTime()-start))),TimeUnit.NANOSECONDS);
                            need(System.nanoTime()-start<limits.run().toNanos(),"RUN_DEADLINE");journal.bypass(s);
                            rows.add(new CheckedBatch(s.batchId(),b.original().caseId(),"SERVER_ONLY",checked,null));continue;
                        }catch(InterruptedException e){Thread.currentThread().interrupt();status="STOPPED_SERVER_INTERRUPTED";break;}
                        catch(TimeoutException e){status="STOPPED_SERVER_TIMEOUT";break;}
                        catch(Exception ignored){status="STOPPED_SERVER_SNAPSHOT_INVALID";break;}
                        finally{if(!bypass.isDone())bypass.cancel(true);}
                    }
                    journal.reserve(s);long available=limits.run().toNanos()-(System.nanoTime()-start);
                    if(available<=0||Thread.currentThread().isInterrupted()) {
                        journal.result(new Outcome(s.batchId(),"NOT_DISPATCHED",null,null,null,null,null,false,false));
                        rows.add(new CheckedBatch(s.batchId(),b.original().caseId(),"NOT_DISPATCHED",null,null));status="STOPPED_BEFORE_DISPATCH";break;
                    }
                    var timeout=Duration.ofNanos(Math.min(available,limits.request().toNanos()));gateway.arm(s);
                    var future=worker.submit(()->{
                        var payload=EvidenceSingleQuoteEvaluation.decode(gateway.create(call(b,timeout)),quote(s));
                        if(!payload.status().equals("COMPLETE"))return new Received(payload,payload.status(),null);
                        try{return new Received(payload,"CONTRACT_CHECKED",EvidenceResponsibilityContract.check(b.context(),payload.text(),b.original().currentCatalog().get()));}
                        catch(Exception ignored){return new Received(payload,"CONTRACT_OR_SNAPSHOT_INVALID",null);}
                    });
                    Received received=null;String outcome;boolean cancel=false,terminated=false;
                    try{received=future.get(timeout.toNanos(),TimeUnit.NANOSECONDS);outcome=received.status();}
                    catch(TimeoutException e){outcome="TIMEOUT_OUTCOME_UNKNOWN";cancel=true;}
                    catch(InterruptedException e){outcome="INTERRUPTED_OUTCOME_UNKNOWN";cancel=true;Thread.currentThread().interrupt();}
                    catch(ExecutionException e){var cause=e.getCause();outcome=cause instanceof Stop stop?stop.code:cause instanceof RateLimitException?"RATE_LIMITED":cause instanceof OpenAIServiceException?"PROVIDER_ERROR":"TRANSPORT_OUTCOME_UNKNOWN";}
                    if(cancel){gateway.cancel();future.cancel(true);terminated=gateway.awaitTermination();}
                    if(outcome.equals("CONTRACT_CHECKED")&&System.nanoTime()-start>=limits.run().toNanos())outcome="RUN_DEADLINE_OUTCOME_UNKNOWN";
                    var payload=received==null?null:received.payload();var u=payload==null?null:payload.usage();
                    journal.result(new Outcome(s.batchId(),outcome,payload!=null&&payload.text()!=null?hash(payload.text()):null,
                            u==null?null:u.input(),u==null?null:u.cached(),u==null?null:u.output(),u==null?null:u.reasoning(),cancel,terminated));
                    rows.add(new CheckedBatch(s.batchId(),b.original().caseId(),outcome,outcome.equals("CONTRACT_CHECKED")?received.checked():null,
                            outcome.equals("CONTRACT_OR_SNAPSHOT_INVALID")?payload.text():null));
                    if(!outcome.equals("CONTRACT_CHECKED")){status="STOPPED_"+outcome;break;}
                }
                journal.end(status);return new Report(PROTOCOL,p.header().domain(),status,List.copyOf(rows),p.batches().size()-rows.size(),
                        gateway.started.get(),journal.snapshot(),"UNJUDGED",0,false,false,false);
            }
        }finally{worker.shutdownNow();}
    }
    /** No redirects, proxies, connection retry or arbitrary remote endpoint. Provider factory requires explicit launch. */
    static final class Gateway implements AutoCloseable {
        private final boolean live;
        private final okhttp3.OkHttpClient http;private final com.openai.client.OpenAIClient sdk;
        private final AtomicReference<okhttp3.Call> active=new AtomicReference<>();private final AtomicBoolean stopped=new AtomicBoolean();
        private final AtomicInteger started=new AtomicInteger(),dispatches=new AtomicInteger();
        private volatile CountDownLatch terminal=new CountDownLatch(0);private volatile Step step;
        static Gateway provider(String key) {
            need(Boolean.getBoolean("evidenceResponsibilityV1")&&"EVIDENCE_RESPONSIBILITY_V1_EXPLICIT".equals(System.getenv("EVIDENCE_EVAL_LIVE_LAUNCH")),"EXPLICIT_LAUNCH_REQUIRED");
            need(key!=null&&!key.isBlank(),"KEY_REQUIRED");return new Gateway("https://api.openai.com/v1",key);
        }
        static Gateway loopback(int port){need(port>0&&port<=65535,"INVALID_PORT");return new Gateway("http://127.0.0.1:"+port+"/v1","synthetic-loopback-key");}
        private Gateway(String base,String key) {
            live=base.equals("https://api.openai.com/v1");
            http=new okhttp3.OkHttpClient.Builder().retryOnConnectionFailure(false).followRedirects(false).followSslRedirects(false).proxy(Proxy.NO_PROXY)
                    .eventListener(new okhttp3.EventListener(){
                        public void callStart(okhttp3.Call c){started.incrementAndGet();active.set(c);if(stopped.get())c.cancel();}
                        public void callEnd(okhttp3.Call c){active.compareAndSet(c,null);terminal.countDown();}
                        public void callFailed(okhttp3.Call c,IOException e){active.compareAndSet(c,null);terminal.countDown();}
                    }).build();
            var delegate=new com.openai.client.okhttp.OkHttpClient(http);
            HttpClient bounded=new HttpClient(){
                public HttpResponse execute(HttpRequest request,RequestOptions options) {
                    need(!stopped.get()&&step!=null&&!step.serverOnly()&&request.url().equals(base+"/responses")&&request.method()==HttpMethod.POST&&dispatches.incrementAndGet()==1,"DISPATCH_REJECTED");
                    var bytes=new ByteArrayOutputStream();request.body().writeTo(bytes);need(hash(bytes.toString(StandardCharsets.UTF_8)).equals(step.wireSha256()),"WIRE_CHANGED");
                    try(var response=delegate.execute(request,options);var input=response.body()) {
                        byte[] body=input.readNBytes(262145);need(body.length<=262144,"RESPONSE_TOO_LARGE");int status=response.statusCode();var headers=response.headers();
                        return new HttpResponse(){final InputStream stream=new ByteArrayInputStream(body);
                            public int statusCode(){return status;}public Headers headers(){return headers;}public InputStream body(){return stream;}
                            public void close(){try{stream.close();}catch(IOException ignored){}}};
                    }catch(Stop e){throw e;}catch(Exception ignored){throw new Stop("TRANSPORT_OUTCOME_UNKNOWN");}
                }
                public HttpResponse execute(HttpRequest r){return execute(r,RequestOptions.none());}
                public CompletableFuture<HttpResponse> executeAsync(HttpRequest r,RequestOptions o){throw new UnsupportedOperationException("Synchronous evaluation only");}
                public CompletableFuture<HttpResponse> executeAsync(HttpRequest r){return executeAsync(r,RequestOptions.none());}
                public void close(){delegate.close();}
            };
            sdk=new OpenAIClientImpl(ClientOptions.builder().apiKey(key).baseUrl(base).httpClient(bounded).maxRetries(0).logLevel(LogLevel.OFF).build());
        }
        void arm(Step s){need(active.get()==null&&!s.serverOnly(),"PREVIOUS_CALL_ACTIVE");step=s;dispatches.set(0);terminal=new CountDownLatch(1);}
        Response create(EvidenceResponsibilitySdkAdapter.Call c){return sdk.responses().create(EvidenceResponsibilitySdkAdapter.parameters(c),RequestOptions.builder().timeout(Timeout.builder()
                .connect(c.timeout()).read(c.timeout()).write(c.timeout()).request(c.timeout()).build()).build());}
        void cancel(){stopped.set(true);var c=active.get();if(c!=null)c.cancel();http.dispatcher().cancelAll();}
        boolean awaitTermination(){try{return terminal.await(750,TimeUnit.MILLISECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();return false;}}
        public void close(){cancel();sdk.close();http.connectionPool().evictAll();http.dispatcher().executorService().shutdownNow();}
    }
}
