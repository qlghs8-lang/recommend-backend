package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.openai.client.OpenAIClient;
import com.openai.models.responses.Response;
import com.openai.models.responses.ResponseCreateParams;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;
import java.lang.reflect.*;
import java.math.BigDecimal;
import java.net.URI;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.function.LongSupplier;

/** Test-only SDK boundary. No live factory, environment/key lookup or product bean. */
final class ExternalIntegrationGuard implements AutoCloseable {
    static final JsonMapper JSON=JsonMapper.builder().build();
    static final String MODEL="gpt-6-luna";
    static final BigDecimal CAP=new BigDecimal("1.50"),CLASSIFY=new BigDecimal("0.02"),WEB=new BigDecimal("0.23");
    record Scenario(String id,String room,String question,String purpose) {}
    static List<Scenario> scenarios(){
        try(var in=ExternalIntegrationGuard.class.getResourceAsStream("/chat/external-integration-v1.json")){
            var list=new ArrayList<Scenario>();
            for(var r:JSON.readTree(in).path("scenarios"))list.add(new Scenario(r.path("id").asString(),r.path("room").asString(),r.path("question").asString(),r.path("purpose").isNull()?null:r.path("purpose").asString()));
            return List.copyOf(list);
        }catch(Exception e){throw new IllegalStateException("Protocol unavailable");}
    }
    static final class Stopped extends IllegalStateException {Stopped(String code){super(code);}}
    final Path folder;
    private final FileChannel journal;
    private final LongSupplier clock;
    private final long started;
    private final Deque<Long> window=new ArrayDeque<>();
    private final List<Scenario> protocol=scenarios();
    private Scenario current;
    private WebSearchRequest.OttWork target;
    private int index,classifications,webCalls,turnCalls,requestAllowance,inputAllowance;
    private long turnOutput;
    private boolean stopped,pending;
    private BigDecimal reserved=BigDecimal.ZERO;

    ExternalIntegrationGuard(Path folder,LongSupplier clock){
        this.folder=folder;this.clock=clock;started=clock.getAsLong();
        try{
            Files.createDirectories(folder);
            // Persistent marker survives close/crash; never deleted to permit replay.
            try(var lock=FileChannel.open(folder.resolve("run.lock"),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
                lock.write(ByteBuffer.wrap("OFFLINE_ONLY_V1".getBytes(StandardCharsets.UTF_8)));lock.force(true);
            }
            journal=FileChannel.open(folder.resolve("journal.jsonl"),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);
        }catch(Exception e){throw new Stopped("DUPLICATE_OR_UNWRITABLE_RUN");}
    }
    synchronized void begin(Scenario scenario,WebSearchRequest.OttWork work){
        require(!stopped&&!pending&&current==null,"RUN_STOPPED_OR_ACTIVE");
        require(index<protocol.size()&&protocol.get(index).equals(scenario),"SCENARIO_ORDER");
        if(scenario.purpose()!=null)require(work!=null,"MISSING_PUBLIC_IDENTITY");
        current=scenario;target=work;turnCalls=0;turnOutput=0;event("PREPARED",Map.of());
    }
    synchronized void finish(){
        require(!stopped&&!pending&&current!=null&&turnCalls==(current.purpose()==null?1:2),"TURN_INCOMPLETE");
        event("OFFLINE_SAVED",Map.of());index++;current=null;target=null;
    }
    synchronized void reserve(ResponseCreateParams params){
        require(!stopped&&!pending&&current!=null,"NO_ACTIVE_SCENARIO");
        try{
            String wire=com.openai.core.ObjectMappers.jsonMapper().writeValueAsString(params._body());
            JsonNode r=JSON.readTree(wire);
            require(MODEL.equals(r.path("model").asString())&&r.has("store")&&!r.path("store").asBoolean(),"REQUEST_MODEL_OR_STORAGE");
            require(!r.has("stream")||!r.path("stream").asBoolean(),"UNREVIEWED_STREAM");
            require(!r.has("previous_response_id")&&!r.has("conversation")&&!r.has("service_tier")&&!r.has("prompt_cache_retention"),"UNREVIEWED_OPTIONS");
            require(r.path("max_output_tokens").isIntegralNumber()&&r.path("max_output_tokens").asLong()>=16
                    &&r.path("max_output_tokens").asLong()<=800-turnOutput,"OUTPUT_LIMIT");
            boolean isWeb=turnCalls==1&&current.purpose()!=null;
            if(!isWeb){
                require(turnCalls==0&&!r.has("tools")&&"chat_intent".equals(r.path("text").path("format").path("name").asString())
                        &&r.path("text").path("format").path("strict").asBoolean(),"UNEXPECTED_GENERATION");
                require(wire.getBytes(StandardCharsets.UTF_8).length<=50000,"CLASSIFICATION_BYTES");
                var input=r.path("input");require(input.isArray()&&!input.isEmpty(),"CLASSIFICATION_INPUT");
                var last=input.get(input.size()-1);
                require("user".equals(last.path("role").asString())&&current.question().equals(last.path("content").asString()),"QUESTION_DRIFT");
                require(classifications<11,"CLASSIFICATION_COUNT");
            }else{
                require(webCalls<5&&wire.getBytes(StandardCharsets.UTF_8).length<=12000,"WEB_COUNT_OR_BYTES");
                require(r.path("max_tool_calls").asInt()==1&&r.has("parallel_tool_calls")&&!r.path("parallel_tool_calls").asBoolean()
                        &&"required".equals(r.path("tool_choice").asString())&&r.path("tools").size()==1,"WEB_TOOL_LIMIT");
                var tool=r.path("tools").get(0);
                require("web_search".equals(tool.path("type").asString())&&"low".equals(tool.path("search_context_size").asString()),"WEB_TOOL_TYPE");
                var purpose=WebSearchRequest.Purpose.valueOf(current.purpose());
                Set<String> expected=ResearchSources.domains(purpose,DOMAINS);
                var domains=new HashSet<String>();for(var d:tool.path("filters").path("allowed_domains"))domains.add(d.asString());
                require(domains.equals(expected)&&domains.size()==tool.path("filters").path("allowed_domains").size(),"DOMAIN_DRIFT");
                var input=JSON.readTree(r.path("input").asString());
                Set<String> fields=new HashSet<>();for(var p:input.properties())fields.add(p.getKey());
                require(fields.equals(purpose==WebSearchRequest.Purpose.OTT_KR?Set.of("purpose","region","question","work"):Set.of("purpose","region","question","work","asOfDate")),"PRIVATE_WEB_FIELDS");
                require(current.purpose().equals(input.path("purpose").asString())&&"KR".equals(input.path("region").asString())
                        &&(purpose==WebSearchRequest.Purpose.OTT_KR?"한국 OTT 작품 페이지와 승인된 보조자료 확인":"확정된 작품의 한국 보조자료 확인").equals(input.path("question").asString()),"WEB_SCOPE");
                var w=input.path("work");require(w.size()==3&&target.title().equals(w.path("title").asString())
                        &&target.media().equals(w.path("media").asString())&&target.releaseDate().equals(w.path("releaseDate").asString()),"IDENTITY_DRIFT");
            }
            require(classifications+webCalls<16,"HTTP_COUNT");
            long now=clock.getAsLong();require(now-started<Duration.ofMinutes(15).toNanos(),"RUN_DEADLINE");
            while(!window.isEmpty()&&now-window.peekFirst()>=Duration.ofMinutes(1).toNanos())window.removeFirst();
            require(window.size()<6,"RATE_LIMIT");
            BigDecimal cost=isWeb?WEB:CLASSIFY;require(reserved.add(cost).compareTo(CAP)<=0,"RESERVATION_CAP");
            // fsync must succeed before the underlying SDK may send.
            requestAllowance=r.path("max_output_tokens").asInt();inputAllowance=isWeb?1050000:50000;
            reserved=reserved.add(cost);if(isWeb)webCalls++;else classifications++;turnCalls++;pending=true;window.addLast(now);
            event("RESERVED_BEFORE_SDK",Map.of("kind",isWeb?"WEB":"CLASSIFY","reservedUsd",reserved.toPlainString(),
                    "requestSha256",HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(wire.getBytes(StandardCharsets.UTF_8)))));
        }catch(Stopped e){throw e;}catch(Exception e){stop("REQUEST_VALIDATION_FAILED");}
    }
    synchronized void observed(Response response){
        require(!stopped&&pending,"UNRESERVED_RESPONSE");
        try{
            var u=response.usage().orElseThrow();
            require(response.status().map(v->v.toString().equals("completed")).orElse(false)&&response.error().isEmpty()
                    &&response.incompleteDetails().isEmpty(),"INCOMPLETE_RESPONSE");
            require(u.inputTokens()>=0&&u.inputTokens()<=inputAllowance&&u.outputTokens()>=0&&u.outputTokens()<=requestAllowance&&u.outputTokens()<=800-turnOutput
                    &&u.totalTokens()==u.inputTokens()+u.outputTokens(),"USAGE_UNKNOWN_OR_INVALID");
            if(turnCalls==2){
                var purpose=WebSearchRequest.Purpose.valueOf(current.purpose());
                var a=WebSearchEvidence.inspect(response,ResearchSources.domains(purpose,DOMAINS),new ChatResponse.Usage(u.inputTokens(),u.outputTokens(),u.totalTokens()),purpose);
                require(a.reportedBillableSearches()!=null&&a.reportedBillableSearches()==1L,"SEARCH_BILLING_UNKNOWN_OR_MULTIPLE");
                require(a.reason().name().equals("ACCEPTED"),"WEB_RESPONSE_CONTRACT");
            }else require(response.output().stream().allMatch(v->v.message().isPresent()||v.reasoning().isPresent()),"CLASSIFIER_OUTPUT_SHAPE");
            turnOutput+=u.outputTokens();pending=false;
            var metadata=new LinkedHashMap<String,Object>();metadata.put("inputTokens",u.inputTokens());metadata.put("outputTokens",u.outputTokens());metadata.put("totalTokens",u.totalTokens());
            if(response.id().matches("resp_[A-Za-z0-9_-]{1,100}"))metadata.put("responseId",response.id());
            metadata.put("responseStatus","completed");if(turnCalls==2)metadata.put("reportedBillableSearches",1);
            var usage=JSON.readTree(com.openai.core.ObjectMappers.jsonMapper().writeValueAsString(u));
            for(String field:List.of("input_tokens_details","output_tokens_details")){
                String token=field.equals("input_tokens_details")?"cached_tokens":"reasoning_tokens";var n=usage.path(field).path(token);
                if(n.isIntegralNumber()){require(n.asLong()>=0&&n.asLong()<=(token.equals("cached_tokens")?u.inputTokens():u.outputTokens()),"INVALID_USAGE_DETAILS");metadata.put(token,n.asLong());}
            }
            event("RECEIVED",metadata);
        }catch(Stopped e){throw e;}catch(Exception e){stop("USAGE_UNKNOWN_OR_INVALID");}
    }
    synchronized void unknown(){if(!stopped){stopped=true;event("SDK_EXCEPTION_BILLING_UNKNOWN",Map.of());}}
    synchronized void assertOpen(){require(!stopped,"RUN_STOPPED");}
    synchronized int requestCount(){return classifications+webCalls;}
    synchronized BigDecimal reserved(){return reserved;}
    private void require(boolean ok,String code){if(!ok)stop(code);}
    private void stop(String code){stopped=true;event("STOPPED_REVIEW_REQUIRED",Map.of("reason",code));throw new Stopped(code);}
    private void event(String stage,Map<String,Object> extra){
        try{
            var row=new LinkedHashMap<String,Object>();row.put("stage",stage);row.put("scenario",current==null?"NONE":current.id());row.put("elapsedNanos",clock.getAsLong()-started);
            row.put("offline",true);row.put("actualBilling","UNKNOWN");row.put("classificationRequests",classifications);row.put("webRequests",webCalls);row.putAll(extra);
            ByteBuffer bytes=ByteBuffer.wrap((JSON.writeValueAsString(row)+"\n").getBytes(StandardCharsets.UTF_8));
            while(bytes.hasRemaining())journal.write(bytes);journal.force(true);
        }catch(Exception e){stopped=true;throw new Stopped("JOURNAL_UNWRITABLE");}
    }
    static final List<String> DOMAINS=List.of("netflix.com","tv.apple.com","namu.wiki","kobis.or.kr","kofic.or.kr","pedia.watcha.com");
    static OpenAIClient offlineSdk(AiProperties properties,String base,ExternalIntegrationGuard guard){
        URI uri=URI.create(base);
        if(!"http".equals(uri.getScheme())||!"127.0.0.1".equals(uri.getHost())||uri.getPort()<1||!"/v1".equals(uri.getRawPath())
                ||uri.getRawQuery()!=null||uri.getRawFragment()!=null||uri.getRawUserInfo()!=null
                ||!"synthetic-external-integration-only".equals(properties.getApiKey())||!MODEL.equals(properties.getModel()))throw new Stopped("OFFLINE_TRANSPORT_REQUIRED");
        // The installed SDK follows redirects by default. An offline test must never follow one to a remote origin.
        OpenAIClient sdk=com.openai.client.okhttp.OpenAIOkHttpClient.builder().apiKey(properties.getApiKey()).baseUrl(base)
                .maxRetries(0).followRedirects(false).proxy(java.net.Proxy.NO_PROXY).timeout(Duration.ofSeconds(properties.getTimeoutSeconds()))
                .logLevel(com.openai.core.LogLevel.OFF).build();
        return (OpenAIClient)Proxy.newProxyInstance(OpenAIClient.class.getClassLoader(),new Class<?>[]{OpenAIClient.class},(proxy,m,args)->{
            if(m.getName().equals("close")){sdk.close();return null;}
            if(!m.getName().equals("responses")||args!=null&&args.length!=0){guard.stop("SDK_OPERATION_NOT_ALLOWED");throw new Stopped("SDK_OPERATION_NOT_ALLOWED");}
            Object service=invoke(sdk,m,args);
            return Proxy.newProxyInstance(m.getReturnType().getClassLoader(),new Class<?>[]{m.getReturnType()},(p,op,a)->{
                if(!op.getName().equals("create")||a==null||a.length!=2||!(a[0] instanceof ResponseCreateParams params)){guard.stop("SDK_OPERATION_NOT_ALLOWED");throw new Stopped("SDK_OPERATION_NOT_ALLOWED");}
                guard.reserve(params);
                try{Object result=invoke(service,op,a);guard.observed((Response)result);return result;}
                catch(Throwable error){guard.unknown();throw new Stopped("SDK_STOPPED_DETAILS_WITHHELD");}
            });
        });
    }
    private static Object invoke(Object target,Method method,Object[] args)throws Throwable{
        try{return method.invoke(target,args);}catch(InvocationTargetException e){throw e.getCause();}
    }
    @Override public synchronized void close(){try{journal.close();}catch(Exception e){throw new Stopped("JOURNAL_CLOSE_FAILED");}}
}
