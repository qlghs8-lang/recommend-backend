package com.example.recommend.chat.config;

import com.openai.client.OpenAIClient;
import com.openai.client.OpenAIClientImpl;
import com.openai.core.*;
import com.openai.core.http.*;
import com.openai.errors.RateLimitException;
import com.openai.errors.OpenAIServiceException;
import com.openai.models.responses.*;
import java.io.*;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.Consumer;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.*;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;

/** SDK compatibility adapter in test sources only. No environment, live transport, key or bean factory. */
final class EvidenceSdkAdapter implements Transport, AutoCloseable {
    static final String MODEL="gpt-6-luna";
    static final int MAX_HTTP_BYTES=262144;
    enum Problem { INVALID_CALL, BUDGET, JOURNAL, TIMEOUT, INTERRUPTED, CLOSED, RATE_LIMITED,
        PROVIDER_ERROR, TRANSPORT_OR_RESPONSE_ERROR, RESPONSE_TOO_LARGE, INVALID_STATUS,
        REFUSAL, INVALID_OUTPUT, INVALID_USAGE, INVALID_MODEL_OR_TIER }
    static final class Rejected extends RuntimeException {
        final Problem problem;
        Rejected(Problem problem) {super("Evidence SDK adapter: "+problem);this.problem=problem;}
    }
    record Reservation(String batchId,String wireSha256,int wireBytes,long inputTokenProxy,int outputAllowance,
                       BigDecimal simulatedReservedUsd) { }
    record Accounting(BigDecimal approvedUsd,BigDecimal priorReservedUsd,BigDecimal sessionCapUsd,
                      BigDecimal simulatedSessionReservedUsd,BigDecimal simulatedCumulativeReservedUsd,
                      int attempts,int usageKnown,int usageUnknown,long observedInputTokens,long observedCachedTokens,
                      long observedOutputTokens,long observedReasoningTokens,BigDecimal standardTokenEstimateUsd,
                      String actualBilledUsd,int externalProviderCalls,List<Reservation> reservations) { }
    /** Dry-run copy, NOT the historical or a live spending ledger. All failed/unknown attempts retain reservations. */
    static final class DryRunLedger {
        static final BigDecimal APPROVED=new BigDecimal("3"), PRIOR=new BigDecimal("1.1838605");
        // Official 2026-11-27 Standard long-context maximum cache-write/input and output rates +10% region uplift.
        // Proxy, not a certified token count or a guaranteed bill ceiling. Live use remains unavailable.
        static final BigDecimal RESERVE_INPUT=new BigDecimal("0.55"), RESERVE_OUTPUT=new BigDecimal("0.825");
        private final BigDecimal cap;
        private final Consumer<Accounting> journal;
        private final List<Reservation> reservations=new ArrayList<>();
        private BigDecimal reserved=BigDecimal.ZERO,estimate=BigDecimal.ZERO;
        private int known; private long input,cached,output,reasoning;
        DryRunLedger(BigDecimal cap,Consumer<Accounting> journal) {
            need(cap!=null&&cap.signum()>0&&cap.compareTo(new BigDecimal("0.50"))<=0&&journal!=null,Problem.BUDGET);
            this.cap=cap;this.journal=journal;
        }
        synchronized Reservation reserve(Call call,byte[] wire) {
            long proxy=wire.length+16384L;
            var amount=cost(proxy,RESERVE_INPUT,call.maxOutputTokens(),RESERVE_OUTPUT);
            need(proxy<=272000&&reservations.size()<20&&reserved.add(amount).compareTo(cap)<=0
                    &&PRIOR.add(reserved).add(amount).compareTo(APPROVED)<=0,Problem.BUDGET);
            var row=new Reservation(call.batchId(),hash(new String(wire,StandardCharsets.UTF_8)),wire.length,
                    proxy,call.maxOutputTokens(),amount);
            reservations.add(row);reserved=reserved.add(amount);
            // Journal failure blocks dispatch; the in-memory reservation is deliberately retained.
            try {journal.accept(snapshot());}catch(Exception ignored){throw new Rejected(Problem.JOURNAL);}
            return row;
        }
        synchronized void observe(long i,long c,long o,long r) {
            known++;input+=i;cached+=c;output+=o;reasoning+=r;
            // Cached input and reasoning are subsets, never additional tokens. Cache writes/tier billing remain UNKNOWN.
            estimate=estimate.add(cost(i-c,new BigDecimal("0.10"),o,new BigDecimal("0.50")))
                    .add(cost(c,new BigDecimal("0.01"),0,BigDecimal.ZERO));
        }
        synchronized Accounting snapshot() {
            return new Accounting(APPROVED,PRIOR,cap,reserved,PRIOR.add(reserved),reservations.size(),known,
                    reservations.size()-known,input,cached,output,reasoning,estimate,"UNKNOWN",0,List.copyOf(reservations));
        }
    }
    private static BigDecimal cost(long input,BigDecimal inputRate,long output,BigDecimal outputRate) {
        return inputRate.multiply(BigDecimal.valueOf(input)).add(outputRate.multiply(BigDecimal.valueOf(output))).movePointLeft(6);
    }
    private static void need(boolean condition,Problem problem) {if(!condition)throw new Rejected(problem);}
    private record Observed(long input,long cached,long output,long reasoning) { }
    private static Observed usage(Response response,Reservation reservation,int allowance) {
        try {
            var usage=response.usage().orElseThrow();
            long i=usage.inputTokens(),o=usage.outputTokens(),c=usage.inputTokensDetails().cachedTokens(),r=usage.outputTokensDetails().reasoningTokens();
            need(i>=0&&i<=reservation.inputTokenProxy()&&o>=0&&o<=allowance
                    &&c>=0&&c<=i&&r>=0&&r<=o&&usage.totalTokens()==i+o,Problem.INVALID_USAGE);
            return new Observed(i,c,o,r);
        }catch(Exception ignored){throw new Rejected(Problem.INVALID_USAGE);}
    }
    private static final class Operation {
        final String wireHash;final long deadline;final AtomicBoolean active=new AtomicBoolean(true);
        final AtomicInteger dispatches=new AtomicInteger();volatile Future<Response> future;
        Operation(String wireHash,long deadline){this.wireHash=wireHash;this.deadline=deadline;}
    }
    private final OpenAIClient sdk;
    private final DryRunLedger ledger;
    private final ExecutorService worker=Executors.newSingleThreadExecutor(task->{
        var t=new Thread(task,"evidence-sdk-offline");t.setDaemon(true);return t;
    });
    private final AtomicReference<Operation> operation=new AtomicReference<>();
    private final AtomicBoolean busy=new AtomicBoolean(),closed=new AtomicBoolean();

    /** Only injectable in-memory HTTP is installed in this feature. The reserved .invalid URL cannot be a live endpoint. */
    static EvidenceSdkAdapter offline(HttpClient memoryHttp,DryRunLedger ledger) {
        return new EvidenceSdkAdapter(Objects.requireNonNull(memoryHttp),Objects.requireNonNull(ledger));
    }
    private EvidenceSdkAdapter(HttpClient memoryHttp,DryRunLedger ledger) {
        this.ledger=ledger;
        var options=ClientOptions.builder().apiKey("synthetic-evidence-sdk-key")
                .baseUrl("https://evidence-sdk.invalid/v1").httpClient(new BoundedHttp(memoryHttp))
                .maxRetries(0).logLevel(LogLevel.OFF).build();
        sdk=new OpenAIClientImpl(options);
    }
    static ResponseCreateParams parameters(Call call) {
        need(call!=null&&call.batchId()!=null&&call.batchId().matches("[A-Za-z0-9_-]{1,60}")
                &&call.requestJson()!=null&&call.requestJson().length()<=65536&&call.maxOutputTokens()>=16
                &&call.maxOutputTokens()<=4096&&call.timeout()!=null&&!call.timeout().isZero()&&!call.timeout().isNegative()
                &&call.timeout().compareTo(Duration.ofSeconds(20))<=0,Problem.INVALID_CALL);
        var schema=ResponseFormatTextJsonSchemaConfig.Schema.builder();
        schema(call.requestJson()).forEach((key,value)->schema.putAdditionalProperty(key,JsonValue.from(value)));
        return ResponseCreateParams.builder().model(MODEL).instructions(EvidenceUnionPrototype.INSTRUCTION+" "+EvidenceUnionPrototype.RESPONSE_CONTRACT)
                .inputOfResponse(List.of(ResponseInputItem.ofEasyInputMessage(EasyInputMessage.builder()
                        .role(EasyInputMessage.Role.USER).content(call.requestJson()).build())))
                .text(ResponseTextConfig.builder().format(ResponseFormatTextJsonSchemaConfig.builder()
                        .name("evidence_union_v1").strict(true).schema(schema.build()).build()).build())
                .store(false).background(false).putAdditionalBodyProperty("stream",JsonValue.from(false))
                .serviceTier(ResponseCreateParams.ServiceTier.DEFAULT)
                .maxOutputTokens(call.maxOutputTokens()).build();
    }
    private static Map<String,Object> obj(Object... pairs) {
        var map=new LinkedHashMap<String,Object>();for(int i=0;i<pairs.length;i+=2)map.put((String)pairs[i],pairs[i+1]);return map;
    }
    private static Map<String,Object> object(Map<String,Object> properties) {
        return obj("type","object","properties",properties,"required",List.copyOf(properties.keySet()),"additionalProperties",false);
    }
    private static Map<String,Object> enumeration(String... values){return obj("type","string","enum",List.of(values));}
    private static Map<String,Object> array(Object items,int min,int max){return obj("type","array","items",items,"minItems",min,"maxItems",max);}
    static Map<String,Object> schema(String requestJson) {
        try {
            var request=JSON.readTree(requestJson);var candidates=request.get("candidates");var groups=request.get("groups");
            need(request.get("protocol").asString().equals(EvidenceUnionPrototype.PROTOCOL)
                    &&request.get("fingerprint").asString().matches("[0-9a-f]{64}")
                    &&candidates.isArray()&&candidates.size()>=1&&candidates.size()<=4
                    &&groups.isArray()&&groups.size()<=8,Problem.INVALID_CALL);
            var ids=new ArrayList<Long>();var indices=new ArrayList<Integer>();
            for(var candidate:candidates) {
                var id=candidate.get("id");need(id.isIntegralNumber()&&id.canConvertToLong()&&id.asLong()>0&&!ids.contains(id.asLong()),Problem.INVALID_CALL);
                ids.add(id.asLong());
            }
            for(var group:groups) {need(group.get("index").isIntegralNumber()&&group.get("index").asInt()==indices.size(),Problem.INVALID_CALL);indices.add(indices.size());}
            var decision=enumeration("SUPPORTED","CONTRADICTED","INSUFFICIENT_EVIDENCE","UNKNOWN");
            var reason=obj("type","string","minLength",1,"maxLength",400);
            var evidence=array(object(obj("field",enumeration("TITLE","GENRES","OVERVIEW"),"quote",obj("type","string","minLength",1,"maxLength",160))),0,2);
            // An empty required-group list is a preserved control, not permission to invent a semantic group.
            // maxItems=0 forbids groups; a nonempty schema enum remains valid for strict provider schemas.
            var group=object(obj("index",obj("type","integer","enum",indices.isEmpty()?List.of(0):indices),"decision",decision,
                    "relationship",enumeration("SUPPORTED","CONTRADICTED","UNKNOWN","NOT_APPLICABLE"),
                    "centrality",enumeration("CENTRAL","SUPPORTING","INCIDENTAL","UNKNOWN","NOT_APPLICABLE"),"reason",reason,"evidence",evidence));
            var judgment=object(obj("id",obj("type","integer","enum",ids),"decision",decision,"scope",enumeration("COMPLETE","UNCERTAIN"),
                    "reason",reason,"evidence",evidence,"groups",array(group,groups.size(),groups.size())));
            return object(obj("fingerprint",enumeration(request.get("fingerprint").asString()),"judgments",array(judgment,ids.size(),ids.size())));
        }catch(Rejected e){throw e;}catch(Exception ignored){throw new Rejected(Problem.INVALID_CALL);}
    }
    @Override public Completion complete(Call call) {
        need(!closed.get()&&busy.compareAndSet(false,true),Problem.CLOSED);
        Operation op=null;
        try {
            need(!Thread.currentThread().isInterrupted(),Problem.INTERRUPTED);
            long start=System.nanoTime();var params=parameters(call);
            byte[] wire=ObjectMappers.jsonMapper().writeValueAsBytes(params._body());
            long deadline=start+call.timeout().toNanos();need(System.nanoTime()<deadline,Problem.TIMEOUT);
            var reservation=ledger.reserve(call,wire);
            op=new Operation(reservation.wireSha256(),deadline);operation.set(op);
            var options=RequestOptions.builder().timeout(Timeout.builder().connect(call.timeout()).read(call.timeout())
                    .write(call.timeout()).request(Duration.ofNanos(Math.max(1,deadline-System.nanoTime()))).build()).build();
            need(!closed.get()&&System.nanoTime()<deadline,Problem.TIMEOUT);
            var future=worker.submit(()->sdk.responses().create(params,options));op.future=future;
            var response=future.get(Math.max(1,deadline-System.nanoTime()),TimeUnit.NANOSECONDS);
            need(op.active.get()&&!closed.get()&&System.nanoTime()<deadline,Problem.TIMEOUT);
            need(MODEL.equals(ObjectMappers.jsonMapper().convertValue(response.model(),String.class))
                    &&response.serviceTier().map(Response.ServiceTier.DEFAULT::equals).orElse(true),Problem.INVALID_MODEL_OR_TIER);
            var usage=usage(response,reservation,call.maxOutputTokens());
            long i=usage.input(),o=usage.output();
            // Only this waiting thread updates observed accounting. A timed-out/ignored worker can never do so later.
            synchronized(op) {
                need(op.active.get()&&!closed.get()&&System.nanoTime()<deadline,Problem.TIMEOUT);
                ledger.observe(i,usage.cached(),o,usage.reasoning());
            }
            if(ResponseStatus.INCOMPLETE.equals(response.status().orElse(null)))return new Completion(null,true,new Usage(i,o));
            need(ResponseStatus.COMPLETED.equals(response.status().orElse(null))&&response.error().isEmpty(),Problem.INVALID_STATUS);
            var text=new StringBuilder();int messages=0;
            for(var item:response.output()) {
                if(item.isReasoning())continue;
                need(item.isMessage(),Problem.INVALID_OUTPUT);messages++;
                var message=item.asMessage();need(ResponseOutputMessage.Status.COMPLETED.equals(message.status()),Problem.INVALID_OUTPUT);
                for(var part:message.content()) {
                    need(!part.isRefusal(),Problem.REFUSAL);need(part.isOutputText(),Problem.INVALID_OUTPUT);
                    text.append(part.asOutputText().text());need(text.length()<=65536,Problem.RESPONSE_TOO_LARGE);
                }
            }
            need(messages==1&&!text.toString().isBlank(),Problem.INVALID_OUTPUT);
            need(op.active.get()&&!closed.get()&&System.nanoTime()<deadline,Problem.TIMEOUT);
            return new Completion(text.toString(),false,new Usage(i,o));
        }catch(Rejected e){closed.set(true);throw e;}
        catch(TimeoutException e){closed.set(true);throw new Rejected(Problem.TIMEOUT);}
        catch(InterruptedException e){closed.set(true);Thread.currentThread().interrupt();throw new Rejected(Problem.INTERRUPTED);}
        catch(ExecutionException e){closed.set(true);var cause=e.getCause();
            if(cause instanceof Rejected rejected)throw rejected;
            if(cause instanceof RateLimitException)throw new Rejected(Problem.RATE_LIMITED);
            if(cause instanceof OpenAIServiceException)throw new Rejected(Problem.PROVIDER_ERROR);
            throw new Rejected(Problem.TRANSPORT_OR_RESPONSE_ERROR);
        }catch(Exception ignored){closed.set(true);throw new Rejected(Problem.TRANSPORT_OR_RESPONSE_ERROR);}
        finally {if(op!=null){synchronized(op){op.active.set(false);}if(op.future!=null&&!op.future.isDone())op.future.cancel(true);}busy.set(false);}
    }
    @Override public void close() {
        closed.set(true);var op=operation.get();if(op!=null){synchronized(op){op.active.set(false);}if(op.future!=null)op.future.cancel(true);}
        worker.shutdownNow();sdk.close();
    }
    private final class BoundedHttp implements HttpClient {
        private final HttpClient delegate;
        BoundedHttp(HttpClient delegate){this.delegate=delegate;}
        @Override public HttpResponse execute(HttpRequest request,RequestOptions options) {
            var op=operation.get();need(op!=null&&op.active.get()&&!closed.get()&&System.nanoTime()<op.deadline,Problem.CLOSED);
            try {
                var wire=new ByteArrayOutputStream();request.body().writeTo(wire);
                need(hash(wire.toString(StandardCharsets.UTF_8)).equals(op.wireHash)&&op.dispatches.incrementAndGet()==1,Problem.INVALID_CALL);
                try(var response=delegate.execute(request,options);var body=response.body()) {
                    byte[] bytes=body.readNBytes(MAX_HTTP_BYTES+1);need(bytes.length<=MAX_HTTP_BYTES,Problem.RESPONSE_TOO_LARGE);
                    int status=response.statusCode();var headers=response.headers();
                    return new HttpResponse() {
                        final InputStream input=new ByteArrayInputStream(bytes);
                        public int statusCode(){return status;}
                        public Headers headers(){return headers;}
                        public InputStream body(){return input;}
                        public void close(){try{input.close();}catch(IOException ignored){}}
                    };
                }
            }catch(Rejected e){throw e;}catch(Exception ignored){throw new Rejected(Problem.TRANSPORT_OR_RESPONSE_ERROR);}
        }
        @Override public HttpResponse execute(HttpRequest request){return execute(request,RequestOptions.none());}
        @Override public CompletableFuture<HttpResponse> executeAsync(HttpRequest request,RequestOptions options){throw new UnsupportedOperationException("Offline synchronous adapter only");}
        @Override public CompletableFuture<HttpResponse> executeAsync(HttpRequest request){return executeAsync(request,RequestOptions.none());}
        @Override public void close(){delegate.close();}
    }
}
