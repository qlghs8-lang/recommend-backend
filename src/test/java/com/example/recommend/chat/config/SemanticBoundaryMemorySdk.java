package com.example.recommend.chat.config;

import com.openai.client.*;
import com.openai.core.*;
import com.openai.core.http.*;
import com.openai.errors.*;
import com.openai.models.responses.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import tools.jackson.databind.JsonNode;
import static com.example.recommend.chat.config.EvidenceUnionPrototype.JSON;

/** Test-only pinned SDK over owned memory HTTP. Returns decoded, bound text;
 * Python performs the full declaration-consistency check after this codec step.
 * No live factory, secrets, sockets, database or money ledger. */
final class SemanticBoundaryMemorySdk implements AutoCloseable {
    static final String PROTOCOL="OFFLINE_SEMANTIC_BOUNDARY_COMPACT_V1";
    static final Path BASE=Path.of("target/semantic-boundary-memory-sdk-20261129");
    static final String PLAN_PIN="2f4a228ba0f80fd9257f53dbdcd650b95993386ec1bbc384918493c5b70d0e97";
    static final String ENDPOINT="https://semantic-compact.invalid/v1/responses";
    static final int MAX_CONTEXT_UTF16=196608,MAX_WIRE_BYTES=262144,MAX_HTTP_BYTES=262144,MAX_OUTPUT_BYTES=65536;
    enum Problem { INPUT, CLOSED, BUSY, LIMIT, TIMEOUT, INTERRUPTED, RATE_LIMITED, PROVIDER_ERROR, RESPONSE, USAGE, MODEL, BINDING }
    static final class Rejected extends RuntimeException {
        final Problem problem;
        Rejected(Problem p){super("Offline compact memory SDK: "+p);problem=p;}
    }
    private static void need(boolean condition,Problem p){if(!condition)throw new Rejected(p);}
    record Data(Map<String,String> requests,Map<String,String> fixtures) { }
    record Reply(int status,String body) { }
    @FunctionalInterface interface Responder {Reply respond(String wire);}
    record Tokens(long input,long cached,long output,long reasoning) { }
    record Result(String state,String raw,Tokens usage) { }
    record Accounting(int attempts,int clients,int known,int unknown,int contextUtf16,long wireBytes,
                      long simulatedInputProxy,long simulatedOutputAllowance,long input,long cached,long output,long reasoning,
                      int providerCalls,String semanticQuality,boolean meaningCertified) { }

    static String hash(byte[] raw) {
        try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw));}
        catch(Exception e){throw new IllegalStateException("SHA-256 unavailable");}
    }
    static String hash(String raw){return hash(raw.getBytes(StandardCharsets.UTF_8));}
    static byte[] pinned(Path relative,String digest) {
        try {
            Path root=Path.of("").toRealPath(),path=root.resolve(relative).normalize();
            need(!Files.isSymbolicLink(path)&&path.toRealPath().startsWith(root)&&Files.size(path)<=8_000_000,Problem.INPUT);
            byte[] raw=Files.readAllBytes(path);need(hash(raw).equals(digest),Problem.INPUT);return raw;
        }catch(Rejected e){throw e;}catch(Exception e){throw new Rejected(Problem.INPUT);}
    }
    static Data load() {
        var plan=JSON.readTree(pinned(BASE.resolve("prepared-v1/memory-plan.json"),PLAN_PIN));
        need(PROTOCOL.equals(plan.get("protocol").asString())&&"TEST_SYNTHETIC_MEMORY_ONLY".equals(plan.get("domain").asString()),Problem.INPUT);
        for(var pin:plan.get("sourcePins").properties())pinned(Path.of(pin.getKey()),pin.getValue().asString());
        var files=new HashMap<String,byte[]>();
        for(var pin:plan.get("filesSha256").properties())
            files.put(pin.getKey(),pinned(BASE.resolve("prepared-v1").resolve(pin.getKey()),pin.getValue().asString()));
        var requests=new LinkedHashMap<String,String>();var fixtures=new LinkedHashMap<String,String>();
        for(var r:JSON.readTree(files.get("requests.json"))) {
            need(requests.put(r.get("batchId").asString(),JSON.writeValueAsString(r.get("request")))==null,Problem.INPUT);
        }
        for(var r:JSON.readTree(files.get("response-fixtures.json"))) {
            need("TEST_SYNTHETIC_NOT_MODEL_OUTPUT".equals(r.get("origin").asString()),Problem.INPUT);
            need(fixtures.put(r.get("batchId").asString(),JSON.writeValueAsString(r.get("response")))==null,Problem.INPUT);
        }
        need(requests.size()==17&&requests.keySet().equals(fixtures.keySet()),Problem.INPUT);
        return new Data(Collections.unmodifiableMap(requests),Collections.unmodifiableMap(fixtures));
    }

    static ResponseCreateParams parameters(String wire) {
        var body=JSON.readTree(wire);var context=JSON.readTree(body.get("input").get(0).get("content").asString());
        need(PROTOCOL.equals(context.get("protocol").asString())&&context.get("groups").size()>0,Problem.INPUT);
        var format=body.get("text").get("format");
        var schema=ResponseFormatTextJsonSchemaConfig.Schema.builder();
        for(var p:format.get("schema").properties())
            schema.putAdditionalProperty(p.getKey(),JsonValue.from(JSON.convertValue(p.getValue(),Object.class)));
        var params=ResponseCreateParams.builder().model(body.get("model").asString())
                .instructions(body.get("instructions").asString())
                .inputOfResponse(List.of(ResponseInputItem.ofEasyInputMessage(EasyInputMessage.builder()
                        .role(EasyInputMessage.Role.USER).content(body.get("input").get(0).get("content").asString()).build())))
                .text(ResponseTextConfig.builder().format(ResponseFormatTextJsonSchemaConfig.builder()
                        .name(format.get("name").asString()).strict(true).schema(schema.build()).build()).build())
                .store(false).background(false).putAdditionalBodyProperty("stream",JsonValue.from(false))
                .serviceTier(ResponseCreateParams.ServiceTier.DEFAULT).maxOutputTokens(body.get("max_output_tokens").asInt()).build();
        try {
            var actual=JSON.readTree(ObjectMappers.jsonMapper().writeValueAsBytes(params._body()));
            need(body.equals(actual),Problem.INPUT); // Full schema, flags and exact input text, not byte-order equality.
            return params;
        }catch(Rejected e){throw e;}catch(Exception e){throw new Rejected(Problem.INPUT);}
    }

    private static final class Operation {
        final String wireHash;final long deadline;final AtomicBoolean active=new AtomicBoolean(true);
        final AtomicInteger dispatches=new AtomicInteger();volatile Future<Response> future;
        Operation(String wireHash,long deadline){this.wireHash=wireHash;this.deadline=deadline;}
    }
    private final Data data;
    private final Responder responder;
    private final Set<String> consumed=new HashSet<>();
    private final AtomicBoolean busy=new AtomicBoolean(),closed=new AtomicBoolean();
    private final AtomicReference<Operation> operation=new AtomicReference<>();
    private final ExecutorService worker=Executors.newSingleThreadExecutor(r->{var t=new Thread(r,"compact-memory-sdk");t.setDaemon(true);return t;});
    private OpenAIClient client;
    private int attempts,clients,known,chars;private long bytes,proxy,allowance,input,cached,output,reasoning;
    private SemanticBoundaryMemorySdk(Responder responder){data=load();this.responder=Objects.requireNonNull(responder);}
    static SemanticBoundaryMemorySdk offline(Responder responder){return new SemanticBoundaryMemorySdk(responder);}
    synchronized Accounting accounting(){return new Accounting(attempts,clients,known,attempts-known,chars,bytes,proxy,allowance,input,cached,output,reasoning,0,"UNJUDGED",false);}
    private synchronized void admit(String batch,String wire,String context,int cap) {
        int size=wire.getBytes(StandardCharsets.UTF_8).length;long reserved=size+16384L;
        need(!closed.get(),Problem.CLOSED);
        need(!consumed.contains(batch)&&attempts<17&&chars+context.length()<=MAX_CONTEXT_UTF16&&size<=MAX_WIRE_BYTES
                &&bytes+size<=2097152&&proxy+reserved+2*(allowance+cap)<=2000000,Problem.LIMIT);
        consumed.add(batch);attempts++;chars+=context.length();bytes+=size;proxy+=reserved;allowance+=cap;
    }
    private synchronized OpenAIClient client() {
        need(!closed.get(),Problem.CLOSED);
        if(client==null) {
            client=new OpenAIClientImpl(ClientOptions.builder().apiKey("synthetic-compact-memory-key")
                    .baseUrl("https://semantic-compact.invalid/v1").httpClient(new MemoryHttp())
                    .maxRetries(0).logLevel(LogLevel.OFF).build());clients++;
        }
        return client;
    }
    private static String output(Response response) {
        need(response.error().isEmpty()&&ResponseStatus.COMPLETED.equals(response.status().orElse(null)),Problem.RESPONSE);
        StringBuilder raw=new StringBuilder();int count=0;
        for(var item:response.output()) {
            if(item.isReasoning())continue;
            need(item.isMessage(),Problem.RESPONSE);count++;
            need(ResponseOutputMessage.Status.COMPLETED.equals(item.asMessage().status()),Problem.RESPONSE);
            for(var p:item.asMessage().content()) {
                need(p.isOutputText()&&!p.isRefusal(),Problem.RESPONSE);raw.append(p.asOutputText().text());
                need(raw.length()<=MAX_OUTPUT_BYTES&&raw.toString().getBytes(StandardCharsets.UTF_8).length<=MAX_OUTPUT_BYTES,Problem.RESPONSE);
            }
        }
        need(count==1&&!raw.toString().isBlank(),Problem.RESPONSE);return raw.toString();
    }
    private static void bind(String raw,String request) {
        try {
            var context=JSON.readTree(JSON.readTree(request).get("input").get(0).get("content").asString());
            var result=JSON.readTree(raw);
            need(result.size()==4&&PROTOCOL.equals(result.get("protocol").asString())
                    &&"OFFLINE_UNJUDGED_DECLARATION".equals(result.get("domain").asString())
                    &&context.get("fingerprint").asString().equals(result.get("fingerprint").asString()),Problem.BINDING);
            var expected=new HashMap<Long,String>();
            for(var s:context.get("snapshotBindings"))expected.put(s.get("id").asLong(),s.get("sha256").asString());
            var rows=result.get("judgments");need(rows.isArray()&&rows.size()==expected.size(),Problem.BINDING);
            var seen=new HashSet<Long>();
            for(var row:rows) {
                var id=row.get("id");need(id!=null&&id.isIntegralNumber()&&id.canConvertToLong(),Problem.BINDING);
                need(expected.containsKey(id.asLong())&&seen.add(id.asLong())
                        &&expected.get(id.asLong()).equals(row.get("snapshotSha256").asString()),Problem.BINDING);
            }
        }catch(Rejected e){throw e;}catch(Exception e){throw new Rejected(Problem.BINDING);}
    }
    Result evaluate(String batch,Duration timeout) {
        need(!closed.get(),Problem.CLOSED);need(busy.compareAndSet(false,true),Problem.BUSY);Operation op=null;
        try {
            need(!Thread.currentThread().isInterrupted(),Problem.INTERRUPTED);
            need(batch!=null&&data.requests().containsKey(batch)&&timeout!=null&&!timeout.isZero()&&!timeout.isNegative()
                    &&timeout.compareTo(Duration.ofSeconds(20))<=0,Problem.INPUT);
            long deadline=System.nanoTime()+timeout.toNanos();need(data.equals(load()),Problem.INPUT);
            String original=data.requests().get(batch);var params=parameters(original);
            String wire=ObjectMappers.jsonMapper().writeValueAsString(params._body());var request=JSON.readTree(wire);
            need(System.nanoTime()<deadline,Problem.TIMEOUT);
            admit(batch,wire,request.get("input").get(0).get("content").asString(),request.get("max_output_tokens").asInt());
            op=new Operation(hash(wire),deadline);operation.set(op);var active=client();
            var options=RequestOptions.builder().timeout(Timeout.builder().connect(timeout).read(timeout).write(timeout)
                    .request(Duration.ofNanos(Math.max(1,deadline-System.nanoTime()))).build()).build();
            op.future=worker.submit(()->active.responses().create(params,options));
            var response=op.future.get(Math.max(1,deadline-System.nanoTime()),TimeUnit.NANOSECONDS);
            need(op.active.get()&&!closed.get()&&System.nanoTime()<deadline,Problem.TIMEOUT);
            need(request.get("model").asString().equals(ObjectMappers.jsonMapper().convertValue(response.model(),String.class))
                    &&response.serviceTier().map(Response.ServiceTier.DEFAULT::equals).orElse(true),Problem.MODEL);
            Tokens tokens;
            try {
                var u=response.usage().orElseThrow();long i=u.inputTokens(),c=u.inputTokensDetails().cachedTokens(),o=u.outputTokens(),r=u.outputTokensDetails().reasoningTokens();
                need(i>=0&&i<=wire.getBytes(StandardCharsets.UTF_8).length+16384L&&c>=0&&c<=i&&o>=0
                        &&o<=request.get("max_output_tokens").asInt()&&r>=0&&r<=o&&u.totalTokens()==i+o,Problem.USAGE);
                tokens=new Tokens(i,c,o,r);
            }catch(Exception e){throw new Rejected(Problem.USAGE);}
            String raw=output(response);bind(raw,original);need(data.equals(load()),Problem.INPUT);
            synchronized(this) {
                need(op.active.get()&&!closed.get()&&System.nanoTime()<deadline,Problem.TIMEOUT);
                known++;input+=tokens.input();cached+=tokens.cached();output+=tokens.output();reasoning+=tokens.reasoning();
            }
            return new Result("MEMORY_SDK_DECODED_BOUND_NOT_ENTAILED",raw,tokens);
        }catch(Rejected e){closed.set(true);throw e;}
        catch(TimeoutException e){closed.set(true);throw new Rejected(Problem.TIMEOUT);}
        catch(InterruptedException e){closed.set(true);Thread.currentThread().interrupt();throw new Rejected(Problem.INTERRUPTED);}
        catch(ExecutionException e) {
            closed.set(true);var cause=e.getCause();
            if(cause instanceof Rejected r)throw r;
            if(cause instanceof RateLimitException)throw new Rejected(Problem.RATE_LIMITED);
            if(cause instanceof OpenAIServiceException)throw new Rejected(Problem.PROVIDER_ERROR);
            throw new Rejected(Problem.RESPONSE);
        }catch(Exception e){closed.set(true);throw new Rejected(Problem.RESPONSE);}
        finally {if(op!=null){op.active.set(false);if(op.future!=null&&!op.future.isDone())op.future.cancel(true);}busy.set(false);}
    }
    @Override public void close() {
        Operation op;OpenAIClient sdk;
        synchronized(this){closed.set(true);op=operation.get();if(op!=null)op.active.set(false);sdk=client;}
        if(op!=null&&op.future!=null)op.future.cancel(true);worker.shutdownNow();if(sdk!=null)sdk.close();
    }
    private final class MemoryHttp implements HttpClient {
        public HttpResponse execute(HttpRequest request,RequestOptions options) {
            var op=operation.get();need(op!=null&&op.active.get()&&!closed.get()&&System.nanoTime()<op.deadline,Problem.CLOSED);
            need(ENDPOINT.equals(request.url())&&request.method()==HttpMethod.POST,Problem.INPUT);
            var bytes=new ByteArrayOutputStream();request.body().writeTo(bytes);String wire=bytes.toString(StandardCharsets.UTF_8);
            need(hash(wire).equals(op.wireHash)&&op.dispatches.incrementAndGet()==1,Problem.INPUT);
            var reply=responder.respond(wire);need(op.active.get()&&!closed.get()&&System.nanoTime()<op.deadline,Problem.TIMEOUT);
            need(reply!=null&&reply.body()!=null&&reply.status()>=100&&reply.status()<=599,Problem.RESPONSE);
            need(reply.body().length()<=MAX_HTTP_BYTES,Problem.RESPONSE);byte[] body=reply.body().getBytes(StandardCharsets.UTF_8);
            need(body.length<=MAX_HTTP_BYTES,Problem.RESPONSE);
            return new HttpResponse() {
                final InputStream input=new ByteArrayInputStream(body);
                public int statusCode(){return reply.status();}
                public Headers headers(){return Headers.builder().put("content-type","application/json").put("x-should-retry","true").build();}
                public InputStream body(){return input;}
                public void close(){try{input.close();}catch(IOException ignored){}}
            };
        }
        public HttpResponse execute(HttpRequest request){return execute(request,RequestOptions.none());}
        public CompletableFuture<HttpResponse> executeAsync(HttpRequest request,RequestOptions options){throw new UnsupportedOperationException("Memory synchronous only");}
        public CompletableFuture<HttpResponse> executeAsync(HttpRequest request){return executeAsync(request,RequestOptions.none());}
        public void close(){ }
    }
}
