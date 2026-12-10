package com.example.recommend.chat.config;

import com.openai.client.OpenAIClientImpl;
import com.openai.core.*;
import com.openai.core.http.*;
import com.openai.errors.*;
import com.openai.models.responses.*;
import java.io.*;
import java.math.*;
import java.net.Proxy;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static com.example.recommend.chat.config.CandidateRankingAuditTest.sha;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.*;
import static com.example.recommend.chat.config.EvidenceSingleQuoteJournal.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;

/** Separate opt-in evaluator. No application beans or live behavior is added to the frozen rehearsal runner. */
final class EvidenceSingleQuoteEvaluation {
    static final Path SOURCE=Path.of("C:/Users/jaehyeon/recommend-backend"),EXECUTION=Path.of("C:/Users/jaehyeon/eclipse-workspace/recommend");
    static final String POLICY="src/test/resources/chat/evidence-single-quote-v1.json";
    static final Path CANONICAL_JOURNAL=SOURCE.resolve("target/evidence-single-quote-20261127/paid");
    record Limits(int maxAttempts,int maxTotalChars,int maxOutputTokens,long maxReservationUnits,
                  Duration perRequestTimeout,Duration runTimeout){
        Limits {
            need(maxAttempts==20&&maxTotalChars==196608&&maxOutputTokens==4096&&maxReservationUnits==2000000,"FIXED_LIMITS_REQUIRED");
            need(perRequestTimeout!=null&&!perRequestTimeout.isZero()&&!perRequestTimeout.isNegative()
                    &&perRequestTimeout.compareTo(Duration.ofSeconds(20))<=0
                    &&runTimeout!=null&&!runTimeout.isZero()&&!runTimeout.isNegative()
                    &&runTimeout.compareTo(Duration.ofSeconds(420))<=0,"TIME_LIMIT_INVALID");
        }
        static Limits defaults(){return new Limits(20,196608,4096,2000000,Duration.ofSeconds(20),Duration.ofSeconds(420));}
    }
    record Prepared(Plan plan,Header header) { }
    record Tokens(long input,long cached,long output,long reasoning) { }
    record Payload(String status,String text,Tokens usage) { }
    record CheckedBatch(String batchId,String status,EvidenceUnionPrototype.Checked checked,
                        EvidenceContractDiagnostics.Failure diagnostic,String rejectedResponse) { }
    record RunReport(String protocol,String domain,String status,List<PlannedCase> cases,List<CheckedBatch> batches,
                     int plannedBatches,int unattemptedBatches,int localHttpCallsStarted,Snapshot accounting,String semanticQuality,
                     boolean applicationEligible,boolean meaningCertified) { }
    static final class Stop extends RuntimeException {
        final String code;Stop(String code){super("Evidence evaluation: "+code);this.code=code;}
    }
    private static void need(boolean condition,String code){if(!condition)throw new Stop(code);}
    static Prepared preflight(Path source,Path execution,Instant now,String domain) {
        // Current calls require a fresh price review; historical replay retains its original price snapshot.
        try {
            var policy=JSON.readTree(Files.readString(source.resolve(POLICY)));
            need(sha(source.resolve(POLICY)).equals(sha(execution.resolve(POLICY))),"CHECKOUT_DRIFT");
            verifyPricing(policy.get("pricing"),now);
            // This builds/verifies frozen public inputs and past receipts only; it never dispatches HTTP.
            var base=EvidenceRetryEvaluation.preflight(source,execution,Instant.parse("2026-11-27T14:00:00Z"),domain);
            need(policy.get("protocol").asString().equals("EVIDENCE_SINGLE_QUOTE_V1")
                    &&policy.get("model").asString().equals(EvidenceSdkAdapter.MODEL)
                    &&policy.get("priorReservedUsd").asString().equals("1.345262950")
                    &&policy.get("maxEvidencePerArray").asInt()==1&&policy.get("runTimeoutSeconds").asInt()==420
                    &&policy.get("maxAttempts").asInt()==20&&policy.get("maxOutputTokens").asInt()==4096
                    &&policy.get("perRequestTimeoutSeconds").asInt()==20&&policy.get("automaticRetries").asInt()==0
                    &&policy.get("capUsd").asString().equals("0.50")&&policy.get("approvedUsd").asString().equals("3"),"RETRY_POLICY_INVALID");
            for(var root:List.of(source,execution))for(var pin:policy.get("inputsSha256").properties())
                need(sha(root.resolve(pin.getKey())).equals(pin.getValue().asString()),"RETRY_INPUT_DRIFT");
            var prior=verifiedPrior(source,policy,base.header().planSha256());
            var quotes=new ArrayList<Quote>();
            for(var batch:base.plan().batches()){
                var bytes=wire(new Call(batch.id(),batch.context().requestJson(),4096,Duration.ofSeconds(20)));
                quotes.add(new Quote(batch.id(),hash(new String(bytes,StandardCharsets.UTF_8)),bytes.length,bytes.length+16384L,4096,amount(bytes.length+16384L,4096).toPlainString()));
            }
            return new Prepared(base.plan(),new Header("EVIDENCE_SINGLE_QUOTE_V1",domain,sha(source.resolve(POLICY)),hash(JSON.writeValueAsString(base.plan().cases())+JSON.writeValueAsString(quotes)),
                    hash(base.header().historySha256()+JSON.writeValueAsString(policy.get("priorRun"))),prior,"0.50",quotes));
        }catch(EvidenceRetryEvaluation.Stop e){throw new Stop(e.code);}
        catch(Stop e){throw e;}catch(Exception ignored){throw new Stop("RETRY_PREFLIGHT_FAILED");}
    }
    static void verifyPricing(tools.jackson.databind.JsonNode pricing,Instant now){
        try {
            need(pricing!=null&&pricing.isObject(),"PRICE_REVIEW_REQUIRED");
            var checked=Instant.parse(pricing.get("checkedAtUtc").asString());
            var expires=Instant.parse(pricing.get("expiresAtUtc").asString());
            var validity=Duration.between(checked,expires);
            need(!validity.isNegative()&&!validity.isZero()&&validity.compareTo(Duration.ofHours(24))<=0
                    &&!now.isBefore(checked)&&now.isBefore(expires)
                    &&pricing.get("reserveInput").asString().equals("0.55")
                    &&pricing.get("reserveOutput").asString().equals("0.825"),"PRICE_REVIEW_REQUIRED");
        }catch(Stop e){throw e;}catch(Exception ignored){throw new Stop("PRICE_REVIEW_REQUIRED");}
    }
    static String verifiedPrior(Path source,tools.jackson.databind.JsonNode policy,String planSha) throws Exception {
        Path directory=source.resolve("target/evidence-retry-20261127/paid");
        for(var name:List.of("journal.jsonl","result.json"))
            need(sha(directory.resolve(name)).equals(policy.get("priorRun").get(name).asString()),"PRIOR_RUN_DRIFT");
        var result=JSON.readValue(Files.readString(directory.resolve("result.json")),EvidenceRetryEvaluation.RunReport.class);
        need(result.status().equals("STOPPED_CONTRACT_OR_SNAPSHOT_INVALID")&&result.accounting().header().planSha256().equals(planSha),"PRIOR_RUN_INVALID");
        // Replay verifies the hash chain under its original lock, without appending or changing reservations.
        try(var journal=com.example.recommend.chat.config.EvidenceRetryJournal.open(directory,result.accounting().header())) {
            var snapshot=journal.snapshot();
            need(snapshot.started()&&snapshot.ended()&&JSON.writeValueAsString(snapshot).equals(JSON.writeValueAsString(result.accounting()))
                    &&new BigDecimal(snapshot.cumulativeReservedUsd()).compareTo(new BigDecimal("1.345262950"))==0,"PRIOR_ACCOUNTING_INVALID");
            return snapshot.cumulativeReservedUsd();
        }
    }
    static byte[] wire(Call call) {
        try{return ObjectMappers.jsonMapper().writeValueAsBytes(EvidenceSingleQuoteProtocol.parameters(call)._body());}
        catch(Exception ignored){throw new Stop("INVALID_CALL");}
    }
    static Prepared withCeiling(Prepared prepared,String ceiling) {
        if(ceiling==null||ceiling.isBlank())return prepared;
        try {
            var requested=new BigDecimal(ceiling);need(requested.signum()>0&&requested.compareTo(new BigDecimal("3"))<=0,"CEILING_INVALID");
            var h=prepared.header();var effective=requested.min(new BigDecimal(h.capUsd()));
            var total=h.quotes().stream().map(q->new BigDecimal(q.reservedUsd())).reduce(BigDecimal.ZERO,BigDecimal::add);
            need(total.compareTo(effective)<=0,"CEILING_TOO_SMALL");
            return new Prepared(prepared.plan(),new Header(h.protocol(),h.domain(),h.policySha256(),h.planSha256(),h.historySha256(),h.priorReservedUsd(),effective.toPlainString(),h.quotes()));
        }catch(Stop e){throw e;}catch(Exception ignored){throw new Stop("CEILING_INVALID");}
    }
    private static void refreshLiveBinding(Prepared prepared) {
        if(!prepared.header().domain().equals("LIVE"))return;
        var fresh=preflight(SOURCE,EXECUTION,Instant.now(),"LIVE").header();var prior=prepared.header();
        need(fresh.policySha256().equals(prior.policySha256())&&fresh.planSha256().equals(prior.planSha256())
                &&fresh.historySha256().equals(prior.historySha256()),"LIVE_BINDING_CHANGED");
    }
    static Payload decode(Response response,Quote quote) {
        try {
            need(EvidenceSdkAdapter.MODEL.equals(ObjectMappers.jsonMapper().convertValue(response.model(),String.class))
                    &&response.serviceTier().map(Response.ServiceTier.DEFAULT::equals).orElse(true),"MODEL_OR_TIER_CHANGED");
            var u=response.usage().orElseThrow();long i=u.inputTokens(),c=u.inputTokensDetails().cachedTokens(),o=u.outputTokens(),r=u.outputTokensDetails().reasoningTokens();
            need(i>=0&&i<=quote.inputTokenProxy()&&c>=0&&c<=i&&o>=0&&o<=quote.outputAllowance()&&r>=0&&r<=o&&u.totalTokens()==i+o,"USAGE_INVALID");
            var tokens=new Tokens(i,c,o,r);
            if(ResponseStatus.INCOMPLETE.equals(response.status().orElse(null)))return new Payload("OUTPUT_TRUNCATED",null,tokens);
            if(!ResponseStatus.COMPLETED.equals(response.status().orElse(null))||response.error().isPresent())return new Payload("INVALID_STATUS",null,tokens);
            var text=new StringBuilder();int messages=0;
            for(var item:response.output()) {
                if(item.isReasoning())continue;
                if(!item.isMessage())return new Payload("INVALID_OUTPUT",null,tokens);messages++;
                var message=item.asMessage();if(!ResponseOutputMessage.Status.COMPLETED.equals(message.status()))return new Payload("INVALID_OUTPUT",null,tokens);
                for(var part:message.content()) {
                    if(part.isRefusal())return new Payload("REFUSAL",null,tokens);
                    if(!part.isOutputText())return new Payload("INVALID_OUTPUT",null,tokens);
                    text.append(part.asOutputText().text());if(text.length()>65536)return new Payload("RESPONSE_TOO_LARGE",null,tokens);
                }
            }
            return messages==1&&!text.toString().isBlank()?new Payload("COMPLETE",text.toString(),tokens):new Payload("INVALID_OUTPUT",null,tokens);
        }catch(Stop e){return new Payload(e.code,null,null);}catch(Exception ignored){return new Payload("USAGE_OR_RESPONSE_INVALID",null,null);}
    }
    private record Received(Payload payload,EvidenceUnionPrototype.Checked checked,String status,EvidenceContractDiagnostics.Failure diagnostic) { }
    static RunReport run(Prepared prepared,Path directory,Gateway gateway,Limits limits) {
        need(limits.maxAttempts()==20&&limits.maxTotalChars()==196608&&limits.maxOutputTokens()==4096,"FIXED_LIMITS_REQUIRED");
        var rows=new ArrayList<CheckedBatch>();var plan=prepared.plan();String status="EVALUATION_COMPLETE_CONTRACT_ONLY";
        need(plan.batches().size()<=20&&plan.batches().stream().mapToInt(b->b.context().requestJson().length()).sum()<=196608,"PLAN_LIMIT_EXCEEDED");
        var worker=Executors.newSingleThreadExecutor(t->{var thread=new Thread(t,"evidence-live-evaluation");thread.setDaemon(true);return thread;});
        try(gateway;var journal=EvidenceSingleQuoteJournal.open(directory,prepared.header())) {
            refreshLiveBinding(prepared);journal.start();long start=System.nanoTime();
            for(int index=0;index<plan.batches().size();index++) {
                var batch=plan.batches().get(index);var quote=prepared.header().quotes().get(index);long remaining=limits.runTimeout().toNanos()-(System.nanoTime()-start);
                if(remaining<=0||Thread.currentThread().isInterrupted()){status="STOPPED_RUN_DEADLINE_OR_INTERRUPTED";break;}
                var quotedCall=new Call(batch.id(),batch.context().requestJson(),4096,Duration.ofSeconds(20));
                refreshLiveBinding(prepared);
                need(hash(new String(wire(quotedCall),StandardCharsets.UTF_8)).equals(quote.wireSha256()),"WIRE_CHANGED");
                journal.reserve(quote);
                long afterReservation=limits.runTimeout().toNanos()-(System.nanoTime()-start);
                if(afterReservation<=0||Thread.currentThread().isInterrupted()) {
                    status="STOPPED_BEFORE_DISPATCH";
                    journal.result(new Outcome(batch.id(),"NOT_DISPATCHED",null,null,null,null,null,false,false));
                    rows.add(new CheckedBatch(batch.id(),"NOT_DISPATCHED",null,null,null));break;
                }
                var timeout=Duration.ofNanos(Math.min(afterReservation,limits.perRequestTimeout().toNanos()));
                var call=new Call(batch.id(),batch.context().requestJson(),4096,timeout);
                gateway.arm(quote);
                var future=worker.submit(()->{
                    var payload=decode(gateway.create(call),quote);if(!payload.status().equals("COMPLETE"))return new Received(payload,null,payload.status(),null);
                    try {
                        var current=batch.currentCatalog().get();need(current!=null&&current.size()<=5000,"SNAPSHOT_INVALID");
                        var diagnosis=EvidenceSingleQuoteProtocol.inspect(batch.context(),payload.text(),Map.copyOf(current));
                        return new Received(payload,diagnosis.checked(),diagnosis.failure()==null?"CONTRACT_CHECKED":"CONTRACT_OR_SNAPSHOT_INVALID",diagnosis.failure());
                    }catch(Exception ignored){return new Received(payload,null,"CONTRACT_OR_SNAPSHOT_INVALID",
                            new EvidenceContractDiagnostics.Failure(EvidenceContractDiagnostics.Code.SNAPSHOT,"$.candidates"));}
                });
                Received received=null;String outcome;boolean cancel=false,terminated=false;
                try{received=future.get(timeout.toNanos(),TimeUnit.NANOSECONDS);outcome=received.status();}
                catch(TimeoutException e){outcome="TIMEOUT_OUTCOME_UNKNOWN";cancel=true;}
                catch(InterruptedException e){outcome="INTERRUPTED_OUTCOME_UNKNOWN";cancel=true;Thread.currentThread().interrupt();}
                catch(ExecutionException e){var cause=e.getCause();outcome=cause instanceof Stop s?s.code:cause instanceof RateLimitException?"RATE_LIMITED":cause instanceof OpenAIServiceException?"PROVIDER_ERROR":"TRANSPORT_OUTCOME_UNKNOWN";}
                if(cancel){gateway.cancel();future.cancel(true);terminated=gateway.awaitTermination();}
                if(outcome.equals("CONTRACT_CHECKED")&&System.nanoTime()-start>=limits.runTimeout().toNanos())outcome="RUN_DEADLINE_OUTCOME_UNKNOWN";
                var payload=received==null?null:received.payload();var u=payload==null?null:payload.usage();
                var result=new Outcome(batch.id(),outcome,payload!=null&&payload.text()!=null?hash(payload.text()):null,
                        u==null?null:u.input(),u==null?null:u.cached(),u==null?null:u.output(),u==null?null:u.reasoning(),cancel,terminated);
                journal.result(result);rows.add(new CheckedBatch(batch.id(),outcome,outcome.equals("CONTRACT_CHECKED")?received.checked():null,
                        received==null?null:received.diagnostic(),received!=null&&received.diagnostic()!=null?payload.text():null));
                if(!outcome.equals("CONTRACT_CHECKED")){status="STOPPED_"+outcome;break;}
            }
            journal.end(status);
            return new RunReport("EVIDENCE_SINGLE_QUOTE_V1",prepared.header().domain(),status,plan.cases(),List.copyOf(rows),plan.batches().size(),
                    plan.batches().size()-rows.size(),gateway.totalStarted.get(),journal.snapshot(),"UNJUDGED",false,false);
        }finally{worker.shutdownNow();}
    }
    /** Actual SDK/OkHttp path. Loopback factory accepts only a numeric loopback port and a synthetic key. */
    static final class Gateway implements AutoCloseable {
        private final okhttp3.OkHttpClient http;
        private final com.openai.client.OpenAIClient sdk;
        private final AtomicReference<okhttp3.Call> active=new AtomicReference<>();
        private final AtomicBoolean stopped=new AtomicBoolean();
        private final AtomicInteger totalStarted=new AtomicInteger();
        private volatile CountDownLatch terminal=new CountDownLatch(0);
        private volatile Quote quote;private final AtomicInteger dispatches=new AtomicInteger();
        static Gateway provider(String key){need(key!=null&&!key.isBlank(),"KEY_REQUIRED");return new Gateway("https://api.openai.com/v1",key);}
        static Gateway loopback(int port){need(port>0&&port<=65535,"INVALID_PORT");return new Gateway("http://127.0.0.1:"+port+"/v1","synthetic-loopback-key");}
        private Gateway(String base,String key) {
            http=new okhttp3.OkHttpClient.Builder().retryOnConnectionFailure(false).followRedirects(false).followSslRedirects(false).proxy(Proxy.NO_PROXY)
                    .eventListener(new okhttp3.EventListener(){
                        public void callStart(okhttp3.Call call){totalStarted.incrementAndGet();active.set(call);if(stopped.get())call.cancel();}
                        public void callEnd(okhttp3.Call call){active.compareAndSet(call,null);terminal.countDown();}
                        public void callFailed(okhttp3.Call call,IOException error){active.compareAndSet(call,null);terminal.countDown();}
                    }).build();
            var delegate=new com.openai.client.okhttp.OkHttpClient(http);
            HttpClient bounded=new HttpClient(){
                public HttpResponse execute(HttpRequest request,RequestOptions options) {
                    need(!stopped.get()&&request.url().equals(base+"/responses")&&request.method()==HttpMethod.POST&&quote!=null&&dispatches.incrementAndGet()==1,"DISPATCH_REJECTED");
                    var bytes=new ByteArrayOutputStream();request.body().writeTo(bytes);
                    need(hash(bytes.toString(StandardCharsets.UTF_8)).equals(quote.wireSha256()),"WIRE_CHANGED");
                    try(var response=delegate.execute(request,options);var input=response.body()) {
                        byte[] body=input.readNBytes(EvidenceSdkAdapter.MAX_HTTP_BYTES+1);need(body.length<=EvidenceSdkAdapter.MAX_HTTP_BYTES,"RESPONSE_TOO_LARGE");
                        int status=response.statusCode();var headers=response.headers();
                        return new HttpResponse(){final InputStream stream=new ByteArrayInputStream(body);
                            public int statusCode(){return status;}public Headers headers(){return headers;}public InputStream body(){return stream;}
                            public void close(){try{stream.close();}catch(IOException ignored){}}};
                    }catch(Stop e){throw e;}catch(Exception ignored){throw new Stop("TRANSPORT_OUTCOME_UNKNOWN");}
                }
                public HttpResponse execute(HttpRequest request){return execute(request,RequestOptions.none());}
                public CompletableFuture<HttpResponse> executeAsync(HttpRequest r,RequestOptions o){throw new UnsupportedOperationException("Synchronous evaluation only");}
                public CompletableFuture<HttpResponse> executeAsync(HttpRequest r){return executeAsync(r,RequestOptions.none());}
                public void close(){delegate.close();}
            };
            sdk=new OpenAIClientImpl(ClientOptions.builder().apiKey(key).baseUrl(base).httpClient(bounded).maxRetries(0).logLevel(LogLevel.OFF).build());
        }
        void arm(Quote quote){need(active.get()==null,"PREVIOUS_CALL_ACTIVE");this.quote=quote;dispatches.set(0);terminal=new CountDownLatch(1);}
        Response create(Call call){return sdk.responses().create(EvidenceSingleQuoteProtocol.parameters(call),RequestOptions.builder().timeout(Timeout.builder()
                .connect(call.timeout()).read(call.timeout()).write(call.timeout()).request(call.timeout()).build()).build());}
        void cancel(){stopped.set(true);var call=active.get();if(call!=null)call.cancel();http.dispatcher().cancelAll();}
        boolean awaitTermination(){try{return terminal.await(750,TimeUnit.MILLISECONDS);}catch(InterruptedException e){Thread.currentThread().interrupt();return false;}}
        @Override public void close(){cancel();sdk.close();http.connectionPool().evictAll();http.dispatcher().executorService().shutdownNow();}
    }
}
