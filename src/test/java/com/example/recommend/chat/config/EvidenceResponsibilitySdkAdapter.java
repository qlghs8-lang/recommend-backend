package com.example.recommend.chat.config;

import com.example.recommend.chat.client.CatalogCandidate;
import com.openai.client.*;
import com.openai.core.*;
import com.openai.core.http.*;
import com.openai.errors.*;
import com.openai.models.responses.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import static com.example.recommend.chat.config.EvidenceEvaluationRunner.hash;
import static com.example.recommend.chat.config.EvidenceResponsibilityContract.*;

/** Test-only real SDK codec over an owned memory transport. No key lookup, sockets, live factory or USD ledger. */
final class EvidenceResponsibilitySdkAdapter implements AutoCloseable {
    static final String PROTOCOL="EVIDENCE_RESPONSIBILITY_SDK_OFFLINE_V1";
    static final String ENDPOINT="https://evidence-responsibility.invalid/v1/responses";
    static final int MAX_HTTP_BYTES=262144,MAX_REQUEST_CHARS=196608;
    enum Problem { INVALID_CALL, SNAPSHOT_OR_BINDING, LIMIT, CLOSED, BUSY, INTERRUPTED, TIMEOUT,
        RATE_LIMITED, PROVIDER_ERROR, TRANSPORT_OR_RESPONSE, RESPONSE_TOO_LARGE, MODEL_OR_TIER,
        USAGE, INCOMPLETE, REFUSAL, STATUS_OR_OUTPUT, CONTRACT }
    static final class Rejected extends RuntimeException {
        final Problem problem;
        Rejected(Problem p){super("Offline responsibility SDK: "+p);problem=p;}
    }
    record Call(String batchId,Prepared context,int maxOutputTokens,Duration timeout) { }
    record Reply(int status,String body) { }
    @FunctionalInterface interface Responder {Reply respond(String wire);}
    record Tokens(long input,long cached,long output,long reasoning) { }
    record Result(String state,Checked checked,Tokens usage) { }
    record Accounting(int processedBatches,int serverOnlyBypasses,int sdkClientsCreated,int sdkAttempts,
                      int usageKnown,int usageUnknown,int requestUtf16,long simulatedInputProxyTokens,
                      long simulatedOutputAllowance,long observedInput,long observedCached,long observedOutput,
                      long observedReasoning,int externalProviderCalls,String actualBilledUsd) { }
    private static void need(boolean value,Problem p){if(!value)throw new Rejected(p);}
    private static void validate(Call call) {
        need(call!=null&&call.batchId()!=null&&call.batchId().matches("[A-Za-z0-9_-]{1,60}")&&call.context()!=null
                &&call.maxOutputTokens()>=16&&call.maxOutputTokens()<=4096&&call.timeout()!=null
                &&!call.timeout().isNegative()&&!call.timeout().isZero()
                &&call.timeout().compareTo(Duration.ofSeconds(20))<=0,Problem.INVALID_CALL);
        try {
            need(EvidenceResponsibilityContract.prepare(call.context().original()).equals(call.context()),Problem.SNAPSHOT_OR_BINDING);
            need(call.context().request().candidates().size()<=4,Problem.INVALID_CALL);
        }catch(Rejected e){throw e;}catch(Exception ignored){throw new Rejected(Problem.INVALID_CALL);}
    }
    private static void current(Prepared p,Map<Long,CatalogCandidate> catalog) {
        need(catalog!=null,Problem.SNAPSHOT_OR_BINDING);
        for(var c:p.request().candidates())need(c.equals(catalog.get(c.id()))&&p.structural().matches(c),Problem.SNAPSHOT_OR_BINDING);
    }
    static ResponseCreateParams parameters(Call call) {
        validate(call);need(!call.context().request().groups().isEmpty(),Problem.INVALID_CALL);
        var schema=ResponseFormatTextJsonSchemaConfig.Schema.builder();
        EvidenceResponsibilityContract.schema(call.context()).forEach((k,v)->schema.putAdditionalProperty(k,JsonValue.from(v)));
        return ResponseCreateParams.builder().model(EvidenceSdkAdapter.MODEL)
                .instructions(call.context().request().instruction())
                .inputOfResponse(List.of(ResponseInputItem.ofEasyInputMessage(EasyInputMessage.builder()
                        .role(EasyInputMessage.Role.USER).content(call.context().json()).build())))
                .text(ResponseTextConfig.builder().format(ResponseFormatTextJsonSchemaConfig.builder()
                        .name("evidence_responsibility_v1").strict(true).schema(schema.build()).build()).build())
                .store(false).background(false).putAdditionalBodyProperty("stream",JsonValue.from(false))
                .serviceTier(ResponseCreateParams.ServiceTier.DEFAULT).maxOutputTokens(call.maxOutputTokens()).build();
    }
    static byte[] wire(Call call) {
        try{return ObjectMappers.jsonMapper().writeValueAsBytes(parameters(call)._body());}
        catch(Rejected e){throw e;}catch(Exception ignored){throw new Rejected(Problem.INVALID_CALL);}
    }
    private static final class Operation {
        final String wireHash;final long deadline;
        final AtomicBoolean active=new AtomicBoolean(true);final AtomicInteger dispatches=new AtomicInteger();
        volatile Future<Response> future;
        Operation(String hash,long deadline){wireHash=hash;this.deadline=deadline;}
    }
    private final Responder responder;
    private final AtomicBoolean busy=new AtomicBoolean(),closed=new AtomicBoolean();
    private final AtomicReference<Operation> operation=new AtomicReference<>();
    private final ExecutorService worker=Executors.newSingleThreadExecutor(r->{var t=new Thread(r,"responsibility-memory-sdk");t.setDaemon(true);return t;});
    private OpenAIClient sdk;
    private int processed,bypassed,clients,attempts,known,chars;
    private long reservedInput,reservedOutput,input,cached,output,reasoning;
    private EvidenceResponsibilitySdkAdapter(Responder responder){this.responder=Objects.requireNonNull(responder);}
    static EvidenceResponsibilitySdkAdapter offline(Responder responder){return new EvidenceResponsibilitySdkAdapter(responder);}
    synchronized Accounting accounting() {
        return new Accounting(processed,bypassed,clients,attempts,known,attempts-known,chars,
                reservedInput,reservedOutput,input,cached,output,reasoning,0,"UNKNOWN");
    }
    private synchronized void admit() {
        need(!closed.get(),Problem.CLOSED);need(processed<20,Problem.LIMIT);processed++;
    }
    private synchronized void reserve(Call call,int wireBytes) {
        need(!closed.get(),Problem.CLOSED);
        long proxy=wireBytes+16384L;
        need(attempts<20&&proxy<=272000&&chars+call.context().json().length()<=MAX_REQUEST_CHARS
                &&reservedInput+proxy+2*(reservedOutput+call.maxOutputTokens())<=2000000,Problem.LIMIT);
        attempts++;chars+=call.context().json().length();reservedInput+=proxy;reservedOutput+=call.maxOutputTokens();
    }
    private synchronized OpenAIClient client() {
        need(!closed.get(),Problem.CLOSED);
        if(sdk==null) {
            sdk=new OpenAIClientImpl(ClientOptions.builder().apiKey("synthetic-responsibility-sdk-key")
                    .baseUrl("https://evidence-responsibility.invalid/v1").httpClient(new MemoryHttp())
                    .maxRetries(0).logLevel(LogLevel.OFF).build());clients++;
        }
        return sdk;
    }
    private Tokens tokens(Response response,long inputProxy,int allowance) {
        try {
            var u=response.usage().orElseThrow();long i=u.inputTokens(),c=u.inputTokensDetails().cachedTokens(),
                    o=u.outputTokens(),r=u.outputTokensDetails().reasoningTokens();
            need(i>=0&&i<=inputProxy&&c>=0&&c<=i&&o>=0&&o<=allowance&&r>=0&&r<=o&&u.totalTokens()==i+o,Problem.USAGE);
            return new Tokens(i,c,o,r);
        }catch(Exception ignored){throw new Rejected(Problem.USAGE);}
    }
    private static String output(Response response) {
        need(response.error().isEmpty(),Problem.STATUS_OR_OUTPUT);
        if(ResponseStatus.INCOMPLETE.equals(response.status().orElse(null)))throw new Rejected(Problem.INCOMPLETE);
        need(ResponseStatus.COMPLETED.equals(response.status().orElse(null)),Problem.STATUS_OR_OUTPUT);
        var text=new StringBuilder();int messages=0;
        for(var item:response.output()) {
            if(item.isReasoning())continue;
            need(item.isMessage(),Problem.STATUS_OR_OUTPUT);messages++;
            var message=item.asMessage();need(ResponseOutputMessage.Status.COMPLETED.equals(message.status()),Problem.STATUS_OR_OUTPUT);
            for(var part:message.content()) {
                need(!part.isRefusal(),Problem.REFUSAL);need(part.isOutputText(),Problem.STATUS_OR_OUTPUT);
                text.append(part.asOutputText().text());need(text.length()<=65536,Problem.RESPONSE_TOO_LARGE);
            }
        }
        need(messages==1&&!text.toString().isBlank(),Problem.STATUS_OR_OUTPUT);return text.toString();
    }
    Result evaluate(Call call,Map<Long,CatalogCandidate> catalog) {
        need(!closed.get(),Problem.CLOSED);need(busy.compareAndSet(false,true),Problem.BUSY);
        Operation op=null;
        try {
            need(!Thread.currentThread().isInterrupted(),Problem.INTERRUPTED);long start=System.nanoTime();
            validate(call);current(call.context(),catalog);admit();
            long deadline=start+call.timeout().toNanos();need(System.nanoTime()<deadline,Problem.TIMEOUT);
            if(call.context().request().groups().isEmpty()) {
                var checked=serverOnly(call.context(),catalog);
                synchronized(this){need(!closed.get(),Problem.CLOSED);need(System.nanoTime()<deadline,Problem.TIMEOUT);bypassed++;}
                return new Result("SERVER_ONLY_NO_SDK",checked,null);
            }
            var params=parameters(call);byte[] wire=ObjectMappers.jsonMapper().writeValueAsBytes(params._body());
            need(System.nanoTime()<deadline,Problem.TIMEOUT);reserve(call,wire.length);
            op=new Operation(hash(new String(wire,StandardCharsets.UTF_8)),deadline);operation.set(op);
            var options=RequestOptions.builder().timeout(Timeout.builder().connect(call.timeout()).read(call.timeout()).write(call.timeout())
                    .request(Duration.ofNanos(Math.max(1,deadline-System.nanoTime()))).build()).build();
            var activeClient=client();need(System.nanoTime()<deadline,Problem.TIMEOUT);
            op.future=worker.submit(()->activeClient.responses().create(params,options));
            var response=op.future.get(Math.max(1,deadline-System.nanoTime()),TimeUnit.NANOSECONDS);
            need(op.active.get()&&!closed.get()&&System.nanoTime()<deadline,Problem.TIMEOUT);
            need(EvidenceSdkAdapter.MODEL.equals(ObjectMappers.jsonMapper().convertValue(response.model(),String.class))
                    &&response.serviceTier().map(Response.ServiceTier.DEFAULT::equals).orElse(true),Problem.MODEL_OR_TIER);
            var usage=tokens(response,wire.length+16384L,call.maxOutputTokens());
            synchronized(this) {
                need(op.active.get()&&!closed.get()&&System.nanoTime()<deadline,Problem.TIMEOUT);
                known++;input+=usage.input();cached+=usage.cached();output+=usage.output();reasoning+=usage.reasoning();
            }
            String raw=output(response);current(call.context(),catalog);Checked checked;
            try{checked=EvidenceResponsibilityContract.check(call.context(),raw,catalog);}
            catch(Exception ignored){throw new Rejected(Problem.CONTRACT);}
            need(op.active.get()&&!closed.get()&&System.nanoTime()<deadline,Problem.TIMEOUT);
            return new Result("MEMORY_SDK_CONTRACT_CHECKED",checked,usage);
        }catch(Rejected e){closed.set(true);throw e;}
        catch(TimeoutException e){closed.set(true);throw new Rejected(Problem.TIMEOUT);}
        catch(InterruptedException e){closed.set(true);Thread.currentThread().interrupt();throw new Rejected(Problem.INTERRUPTED);}
        catch(ExecutionException e) {
            closed.set(true);var cause=e.getCause();
            if(cause instanceof Rejected r)throw r;
            if(cause instanceof RateLimitException)throw new Rejected(Problem.RATE_LIMITED);
            if(cause instanceof OpenAIServiceException)throw new Rejected(Problem.PROVIDER_ERROR);
            throw new Rejected(Problem.TRANSPORT_OR_RESPONSE);
        }catch(Exception ignored){closed.set(true);throw new Rejected(Problem.TRANSPORT_OR_RESPONSE);}
        finally {
            if(op!=null){op.active.set(false);if(op.future!=null&&!op.future.isDone())op.future.cancel(true);}
            busy.set(false);
        }
    }
    @Override public void close() {
        Operation op;OpenAIClient client;
        synchronized(this){closed.set(true);op=operation.get();if(op!=null)op.active.set(false);client=sdk;}
        if(op!=null&&op.future!=null)op.future.cancel(true);
        worker.shutdownNow();if(client!=null)client.close();
    }
    private final class MemoryHttp implements HttpClient {
        @Override public HttpResponse execute(HttpRequest request,RequestOptions options) {
            var op=operation.get();need(op!=null&&op.active.get()&&!closed.get()&&System.nanoTime()<op.deadline,Problem.CLOSED);
            need(ENDPOINT.equals(request.url())&&request.method()==HttpMethod.POST,Problem.INVALID_CALL);
            var bytes=new ByteArrayOutputStream();request.body().writeTo(bytes);String wire=bytes.toString(StandardCharsets.UTF_8);
            need(hash(wire).equals(op.wireHash)&&op.dispatches.incrementAndGet()==1,Problem.INVALID_CALL);
            var reply=responder.respond(wire);
            need(op.active.get()&&!closed.get()&&System.nanoTime()<op.deadline,Problem.TIMEOUT);
            need(reply!=null&&reply.body()!=null&&reply.status()>=100&&reply.status()<=599,Problem.TRANSPORT_OR_RESPONSE);
            need(reply.body().length()<=MAX_HTTP_BYTES,Problem.RESPONSE_TOO_LARGE);
            byte[] body=reply.body().getBytes(StandardCharsets.UTF_8);need(body.length<=MAX_HTTP_BYTES,Problem.RESPONSE_TOO_LARGE);
            return new HttpResponse() {
                final InputStream input=new ByteArrayInputStream(body);
                public int statusCode(){return reply.status();}
                public Headers headers(){return Headers.builder().put("content-type","application/json").put("x-should-retry","true").build();}
                public InputStream body(){return input;}
                public void close(){try{input.close();}catch(IOException ignored){}}
            };
        }
        @Override public HttpResponse execute(HttpRequest request){return execute(request,RequestOptions.none());}
        @Override public CompletableFuture<HttpResponse> executeAsync(HttpRequest request,RequestOptions options){throw new UnsupportedOperationException("Memory synchronous only");}
        @Override public CompletableFuture<HttpResponse> executeAsync(HttpRequest request){return executeAsync(request,RequestOptions.none());}
        @Override public void close(){ }
    }
}
