package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.openai.client.OpenAIClient;
import com.openai.core.*;
import com.openai.models.responses.*;
import com.openai.models.responses.inputtokens.InputTokenCountParams;
import com.openai.services.blocking.ResponseService;
import com.fasterxml.jackson.databind.JsonNode;
import java.lang.reflect.Proxy;
import java.math.BigDecimal;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.security.MessageDigest;
import java.time.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.*;

/** Evaluation adapter only. No application bootstrap or implicit authority. */
public final class QualityProviderSession implements AutoCloseable {
    static final com.fasterxml.jackson.databind.json.JsonMapper JSON = ObjectMappers.jsonMapper();
    static final com.fasterxml.jackson.databind.json.JsonMapper EVIDENCE = com.fasterxml.jackson.databind.json.JsonMapper.builder().build();
    static final Path WORKING=Path.of("C:/Users/jaehyeon/recommend-backend").toAbsolutePath().normalize();
    static final String MODEL="gpt-6-luna",ZERO="0".repeat(64);
    static final Set<String> TOKENS=Set.of("model","input","instructions","tools","text","reasoning","tool_choice","parallel_tool_calls");
    static final Set<String> BODY=new HashSet<>(TOKENS);
    static {BODY.addAll(Set.of("max_output_tokens","store","service_tier","include"));}
    public static final class Stop extends RuntimeException {
        final String code;Stop(String code){super(code,null,false,false);this.code=code;}
    }
    static void need(boolean value,String code){if(!value)throw new Stop(code);}
    static Object plain(JsonNode node){
        if(node.isObject()){var out=new TreeMap<String,Object>();node.properties().forEach(e->out.put(e.getKey(),plain(e.getValue())));return out;}
        if(node.isArray()){var out=new ArrayList<Object>();node.forEach(n->out.add(plain(n)));return out;}
        if(node.isTextual())return node.asText();if(node.isNull())return null;
        if(node.isBoolean())return node.asBoolean();need(node.isIntegralNumber(),"INVALID_EVIDENCE");return node.asLong();
    }
    static byte[] encode(Object value) throws Exception {
        byte[] raw=EVIDENCE.writeValueAsBytes(plain(EVIDENCE.valueToTree(value)));byte[] out=Arrays.copyOf(raw,raw.length+1);out[raw.length]=10;return out;
    }
    static String sha(byte[] raw) throws Exception {return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw));}
    static String digest(Object value) throws Exception {return sha(encode(value));}
    static Object field(JsonField<?> value){return value.isMissing()||value.isNull()?null:plain(JSON.valueToTree(value));}
    static void hex(String value){need(value!=null&&value.matches("[a-f0-9]{64}"),"INVALID_PIN");}
    static Path safe(Path path) throws Exception {
        return safe(path,new HashSet<>());
    }
    static Path safe(Path path,Set<Path> checked) throws Exception {
        path=path.toAbsolutePath().normalize();
        for(Path p=path;p!=null;p=p.getParent())if(checked.add(p)&&Files.exists(p,LinkOption.NOFOLLOW_LINKS)) {
            need(!Files.isSymbolicLink(p)&&!Files.readAttributes(p,java.nio.file.attribute.BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS).isOther(),"UNSAFE_PATH");
            need(p.toRealPath().equals(p),"UNSAFE_PATH");
        }
        return path;
    }
    static byte[] read(Path path,int cap) throws Exception {
        return read(path,cap,new HashSet<>());
    }
    static byte[] read(Path path,int cap,Set<Path> checked) throws Exception {
        safe(path,checked);need(Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS)&&Files.size(path)<=cap,"INVALID_FILE");
        try(var in=Files.newInputStream(path)){byte[] raw=in.readNBytes(cap+1);need(raw.length>0&&raw.length<=cap,"INVALID_FILE");return raw;}
    }
    static void write(Path path,Object value) throws Exception {
        safe(path);byte[] raw=encode(value);need(raw.length<=524288,"EVIDENCE_LIMIT");
        try(var channel=FileChannel.open(path,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
            var buffer=ByteBuffer.wrap(raw);while(buffer.hasRemaining())channel.write(buffer);channel.force(true);
        }
    }
    static JsonNode parse(byte[] raw) throws Exception {
        return JSON.reader().with(com.fasterxml.jackson.core.JsonParser.Feature.STRICT_DUPLICATE_DETECTION).readTree(raw);
    }
    static JsonNode pinned(Path path,String pin) throws Exception {hex(pin);byte[] raw=read(path,2*1024*1024);need(sha(raw).equals(pin),"SOURCE_OR_PAYLOAD_DRIFT");return parse(raw);}
    static JsonNode tokenBody(JsonNode body){var out=JSON.createObjectNode();new TreeSet<>(TOKENS).forEach(k->{if(body.has(k))out.set(k,body.get(k));});return out;}

    /** File hashes are external inputs; approval provenance is the trusted caller's responsibility. */
    static final class Grant {
        final JsonNode plan;final String planPin,approvalPin;final Path root;final long expires;
        private Grant(Path root,JsonNode plan,String planPin,String approvalPin,long expires){this.root=root;this.plan=plan;this.planPin=planPin;this.approvalPin=approvalPin;this.expires=expires;}
        static Grant load(Path root,Path directory,String planPin,String clearancePin,String approvalPin,long now) throws Exception {
            need(safe(root).equals(WORKING),"WORKING_CHECKOUT_ONLY");
            directory=safe(directory);need(directory.startsWith(WORKING.resolve("target/chat-quality-provider-adapter-20261211")),"UNSAFE_PATH");
            JsonNode plan=pinned(directory.resolve("execution-plan.json"),planPin);
            need(plan.path("kind").asText().equals("EXECUTION_PLAN")&&plan.path("offlineVerified").isBoolean()&&plan.path("offlineVerified").asBoolean(),"AUTHORIZATION_REQUIRED");
            need(plan.path("pricingCheckedAtMillis").isIntegralNumber()&&now>=plan.path("pricingCheckedAtMillis").asLong()
                &&now-plan.path("pricingCheckedAtMillis").asLong()<86_400_000L,"STALE_CLEARANCE");
            JsonNode clearance=pinned(directory.resolve("clearance.json"),clearancePin);
            need(clearance.properties().stream().map(Map.Entry::getKey).collect(java.util.stream.Collectors.toSet()).equals(Set.of("planSha256","accountAccess","countBilling","pricing","checkedAtMillis")),"CLEARANCE_REQUIRED");
            need(clearance.path("planSha256").asText().equals(planPin)&&clearance.path("accountAccess").asText().equals("VERIFIED")
                &&Set.of("VERIFIED","UNKNOWN").contains(clearance.path("countBilling").asText())&&clearance.path("pricing").asText().equals("VERIFIED"),"CLEARANCE_REQUIRED");
            long checked=clearance.path("checkedAtMillis").asLong(-1);
            need(clearance.path("checkedAtMillis").isIntegralNumber()&&checked>=0&&now>=checked&&now-checked<86_400_000L,"STALE_CLEARANCE");
            JsonNode approval=pinned(directory.resolve("approval.json"),approvalPin);
            var approvalKeys=new HashSet<>(Set.of("decision","planSha256","clearanceSha256","issuedAtMillis","expiresAtMillis"));
            if(clearance.path("countBilling").asText().equals("UNKNOWN")){
                approvalKeys.addAll(Set.of("countBillingRiskAccepted","connectivityReportSha256"));
                need(approval.path("countBillingRiskAccepted").isBoolean()&&approval.path("countBillingRiskAccepted").asBoolean(),"AUTHORIZATION_REQUIRED");
                JsonNode probe=pinned(directory.resolve("connectivity-report.json"),approval.path("connectivityReportSha256").asText());
                connection(probe,planPin,now);
                need(plan.path("connectivityReservationUsd").asText().equals("0.00035200"),"INVALID_PLAN");
            }
            need(approval.properties().stream().map(Map.Entry::getKey).collect(java.util.stream.Collectors.toSet()).equals(approvalKeys),"AUTHORIZATION_REQUIRED");
            need(approval.path("decision").asText().equals("APPROVE_SINGLE_RUN")&&approval.path("planSha256").asText().equals(planPin)
                &&approval.path("clearanceSha256").asText().equals(clearancePin),"AUTHORIZATION_REQUIRED");
            long issued=approval.path("issuedAtMillis").asLong(-1),expires=approval.path("expiresAtMillis").asLong(-1);
            need(approval.path("issuedAtMillis").isIntegralNumber()&&approval.path("expiresAtMillis").isIntegralNumber()
                &&issued>=0&&now>=issued&&now<expires&&expires-issued<=86_400_000L,"STALE_APPROVAL");
            checkPlan(root,plan);return new Grant(root,plan,planPin,approvalPin,expires);
        }
    }
    static void connection(JsonNode probe,String planPin,long now){
        need(probe.properties().stream().map(Map.Entry::getKey).collect(java.util.stream.Collectors.toSet()).equals(Set.of(
            "protocol","origin","status","planSha256","model","serviceTier","countAttempts","generationAttempts","countedInput",
            "usage","text","reservationUsd","countBilling","actualBilling","finishedAtMillis")),"CONNECTIVITY_REQUIRED");
        for(var e:Map.ofEntries(Map.entry("protocol","CHAT_QUALITY_CONNECTION_V1"),Map.entry("origin","PROVIDER"),
            Map.entry("status","PASS_CONNECTION_PROBE"),Map.entry("planSha256",planPin),Map.entry("model",MODEL),Map.entry("serviceTier","default"),
            Map.entry("text","OK"),Map.entry("reservationUsd","0.00035200"),Map.entry("countBilling","UNKNOWN"),Map.entry("actualBilling","UNKNOWN")).entrySet())
            need(probe.path(e.getKey()).isTextual()&&probe.path(e.getKey()).asText().equals(e.getValue()),"CONNECTIVITY_REQUIRED");
        for(String field:List.of("countAttempts","generationAttempts"))need(probe.path(field).isIntegralNumber()&&probe.path(field).asLong()==1,"CONNECTIVITY_REQUIRED");
        long count=probe.path("countedInput").asLong(-1),finished=probe.path("finishedAtMillis").asLong(-1);
        need(probe.path("countedInput").isIntegralNumber()&&count>0&&count<=1024&&probe.path("finishedAtMillis").isIntegralNumber()
            &&finished>=0&&now>=finished&&now-finished<86_400_000L,"CONNECTIVITY_REQUIRED");
        var usage=probe.path("usage");
        need(usage.properties().stream().map(Map.Entry::getKey).collect(java.util.stream.Collectors.toSet()).equals(Set.of("input_tokens","output_tokens","total_tokens")),"CONNECTIVITY_REQUIRED");
        for(String field:List.of("input_tokens","output_tokens","total_tokens"))need(usage.path(field).isIntegralNumber(),"CONNECTIVITY_REQUIRED");
        long input=usage.path("input_tokens").asLong(-1),output=usage.path("output_tokens").asLong(-1);
        need(input>0&&input<=count&&output>0&&output<=128&&usage.path("total_tokens").asLong(-1)==input+output,"CONNECTIVITY_REQUIRED");
    }
    static void checkPlan(Path root,JsonNode plan) throws Exception {
        need(plan.path("model").asText().equals(MODEL)&&plan.path("serviceTier").asText().equals("default"),"INVALID_PLAN");
        need(plan.path("ceilingUsd").asText().equals("0.20")&&plan.path("fixtureSha256").asText().matches("[a-f0-9]{64}"),"INVALID_PLAN");
        need(plan.path("selectedTurns").toString().equals("[\"Q01/1\",\"Q03/1\",\"Q07/1\",\"Q07/2\"]"),"INVALID_PLAN");
        JsonNode pins=plan.path("sourceSha256");need(pins.isObject()&&pins.size()>=5&&pins.size()<=300,"INVALID_PLAN");
        var checked=new HashSet<Path>();
        for(var e:pins.properties()){
            Path path=root.resolve(e.getKey()).toAbsolutePath().normalize();need(path.startsWith(root)&&!e.getKey().contains("\\")&&!e.getKey().contains(".."),"UNSAFE_PATH");
            need((e.getKey().startsWith("scripts/")||e.getKey().startsWith("src/main/java/")||e.getKey().startsWith("docs/")||e.getKey().equals("pom.xml")),"UNSAFE_PATH");
            need(sha(read(path,2*1024*1024,checked)).equals(e.getValue().asText()),"SOURCE_OR_PAYLOAD_DRIFT");
        }
        need(pins.has("scripts/java/QualityProviderSession.java")&&pins.has("scripts/java/ChatQualityProviderDriver.java")
            &&pins.has("src/main/java/com/example/recommend/chat/client/OpenAiClient.java"),"INVALID_PLAN");
        try(var stream=Files.walk(root.resolve("src/main/java"))){
            var actual=stream.filter(p->Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)).map(p->root.relativize(p).toString().replace('\\','/')).collect(java.util.stream.Collectors.toSet());
            need(actual.equals(pins.properties().stream().map(Map.Entry::getKey).filter(p->p.startsWith("src/main/java/")).collect(java.util.stream.Collectors.toSet())),"SOURCE_OR_PAYLOAD_DRIFT");
        }
        need(sha(read(root.resolve("docs/evaluation/chat-quality-review-v1.json"),150000)).equals(plan.path("fixtureSha256").asText()),"SOURCE_OR_PAYLOAD_DRIFT");
        if(plan.path("kind").asText().equals("EXECUTION_PLAN")){
            Path classes=safe(Path.of(QualityProviderSession.class.getProtectionDomain().getCodeSource().getLocation().toURI()));
            JsonNode compiled=plan.path("adapterClasses");need(compiled.isObject()&&compiled.size()>0,"INVALID_PLAN");
            for(var e:compiled.properties()){
                Path file=classes.resolve(e.getKey()).normalize();need(file.startsWith(classes)&&e.getKey().endsWith(".class"),"UNSAFE_PATH");
                need(sha(read(file,1024*1024,checked)).equals(e.getValue().asText()),"SOURCE_OR_PAYLOAD_DRIFT");
            }
            try(var files=Files.walk(classes)){
                need(files.filter(Files::isRegularFile).map(p->classes.relativize(p).toString().replace('\\','/')).collect(java.util.stream.Collectors.toSet())
                    .equals(compiled.properties().stream().map(Map.Entry::getKey).collect(java.util.stream.Collectors.toSet())),"SOURCE_OR_PAYLOAD_DRIFT");
            }
        }
    }
    @FunctionalInterface interface Prepared {void accept(JsonNode body,JsonNode count,int turn,int stage) throws Exception;}
    final Path root,directory;final JsonNode plan;final String planPin,approvalPin,origin;final long approvalExpires;
    final List<Map<String,Object>> events=new ArrayList<>();final AtomicBoolean active=new AtomicBoolean();
    OpenAIClient sdk;OpenAiClient product;Prepared prepared=(b,c,t,s)->{};
    LongSupplier clock=System::nanoTime;long started=clock.getAsLong(),turnStarted=started;String previous=ZERO;
    int turn=-1,stages,requests,usedOutput,toolCalls;boolean routeAccepted,stopped;int activeRequest;
    BigDecimal reservation=BigDecimal.ZERO;String lastState="",crashAfter="";long generationTimeoutCap=Long.MAX_VALUE;
    QualityProviderSession(Path root,Path common,Path directory,JsonNode plan,String planPin,String approvalPin,String origin,long expires) throws Exception {
        this.root=safe(root);this.directory=safe(directory);this.plan=plan;this.planPin=planPin;this.approvalPin=approvalPin;
        this.origin=origin;this.approvalExpires=expires;hex(planPin);hex(approvalPin);checkPlan(this.root,plan);
        common=safe(common);need(common.startsWith(this.root.resolve("target")),"UNSAFE_PATH");
        Files.createDirectories(common);safe(common);need(this.directory.startsWith(this.root.resolve("target")),"UNSAFE_PATH");
        need(!Files.exists(this.directory),"DUPLICATE_RUN");
        try {write(common.resolve("approval-"+approvalPin+".lock"),Map.of("planSha256",planPin,"approvalSha256",approvalPin,"directory",this.directory.toString(),"origin",origin));}
        catch(FileAlreadyExistsException e){throw new Stop("DUPLICATE_RUN");}
        Files.createDirectories(this.directory);safe(this.directory);
        event("RUN_STARTED",Map.of("origin",origin,"protocol","CHAT_QUALITY_PROVIDER_EVIDENCE_V1","planSha256",planPin,
            "approvalSha256",approvalPin,"fixtureSha256",plan.path("fixtureSha256").asText(),"model",MODEL,"serviceTier","default",
            "startedAtMillis",System.currentTimeMillis(),"adapterSha256",plan.path("adapterSha256").asText()));
    }
    static QualityProviderSession dry(Path root,Path common,Path directory,JsonNode plan,String operation) throws Exception {
        need(plan.path("kind").asText().equals("DRY_RUN_BINDING"),"AUTHORIZATION_REQUIRED");
        return new QualityProviderSession(root,common,directory,plan,digest(plan),digest(Map.of("dryOperation",operation)),"MOCK_SDK",Long.MAX_VALUE);
    }
    static QualityProviderSession provider(Grant grant,Path directory,Supplier<String> key) throws Exception {
        need(grant!=null,"AUTHORIZATION_REQUIRED");need(grant.root.equals(WORKING),"WORKING_CHECKOUT_ONLY");
        need(System.currentTimeMillis()<grant.expires,"STALE_APPROVAL");
        var s=new QualityProviderSession(WORKING,WORKING.resolve("target/chat-quality-provider-adapter-20261211/provider-locks"),directory,
            grant.plan,grant.planPin,grant.approvalPin,"PROVIDER",grant.expires);
        var p=properties();p.setApiKey(key.get());p.validate();
        s.attach(AiConfig.createSdk(p,"https://api.openai.com/v1"));return s;
    }
    static AiProperties properties(){var p=new AiProperties();p.setEnabled(true);p.setModel(MODEL);p.setTimeoutSeconds(20);p.setMaxOutputTokens(800);return p;}
    void attach(OpenAIClient sdk){
        this.sdk=sdk;
        var responses=(ResponseService)Proxy.newProxyInstance(ResponseService.class.getClassLoader(),new Class<?>[]{ResponseService.class},
            (p,m,a)->{need(m.getName().equals("create")&&a!=null&&a.length==2&&a[0] instanceof ResponseCreateParams,"UNEXPECTED_ROUTE");return create((ResponseCreateParams)a[0]);});
        var guarded=(OpenAIClient)Proxy.newProxyInstance(OpenAIClient.class.getClassLoader(),new Class<?>[]{OpenAIClient.class},
            (p,m,a)->{need(m.getName().equals("responses"),"UNEXPECTED_ROUTE");return responses;});
        product=new OpenAiClient(guarded,properties());
    }
    void event(String type,Object payload) throws Exception {
        var row=new LinkedHashMap<String,Object>();row.put("sequence",events.size()+1);row.put("type",type);row.put("payload",payload);row.put("previousSha256",previous);
        String pin=digest(row);row.put("sha256",pin);write(directory.resolve(String.format(Locale.ROOT,"%06d.json",events.size()+1)),row);
        events.add(row);previous=pin;
        if(type.equals(crashAfter))Runtime.getRuntime().halt(86);
    }
    void time() throws Exception {
        long now=clock.getAsLong();need(!stopped&&now>=started&&now-started<150_000_000_000L&&now-turnStarted<20_000_000_000L,"DEADLINE");
        need(System.currentTimeMillis()<approvalExpires,"STALE_APPROVAL");
    }
    Duration remaining(long cap) throws Exception {time();long now=clock.getAsLong();return Duration.ofNanos(Math.min(cap,Math.min(150_000_000_000L-now+started,20_000_000_000L-now+turnStarted)));}
    void begin(int index,Object visible) throws Exception {
        need(index==turn+1&&index<4&&!stopped,"DUPLICATE_RUN");turn=index;turnStarted=clock.getAsLong();usedOutput=0;stages=0;activeRequest=0;routeAccepted=false;time();
        event("TURN_STARTED",Map.of("turnIndex",turn,"visible",visible));
    }
    void classified(ChatPlan result) throws Exception {
        var intent=result.requests().get(0);String expected=List.of("RECOMMEND","CLARIFY","DETAIL","RATIONALE").get(turn);
        event("CLASSIFICATION_RECORDED",Map.of("turnIndex",turn,"route",intent.route().name(),"requests",result.requests().size(),"comparison",result.comparison()));
        need(result.requests().size()==1&&!result.comparison()&&intent.route().name().equals(expected),"UNEXPECTED_ROUTE");
        if(turn==1)need(result.clarification()!=null&&result.clarification().reason()==Clarification.Reason.TV_DURATION_UNIT,"UNEXPECTED_ROUTE");
        if(turn>=2)need(Objects.equals(intent.referenceTurn(),1)&&Objects.equals(intent.referencePosition(),turn==2?2:1),"UNEXPECTED_ROUTE");
        validated("CLASSIFICATION");routeAccepted=true;
    }
    void validated(String kind) throws Exception {event("PRODUCT_VALIDATED",Map.of("request",activeRequest,"kind",kind));lastState="PRODUCT_VALIDATED";}
    String tool(String name,String arguments,Supplier<String> execute) throws Exception {
        time();need(turn==0&&routeAccepted&&Set.of("search_catalog","get_content").contains(name),"UNEXPECTED_TOOL");
        need(++toolCalls<=3&&arguments!=null&&arguments.length()<=2048,"RESERVATION_LIMIT");
        event("TOOL_ATTEMPTED",Map.of("request",activeRequest,"name",name,"arguments",arguments));
        String result=execute.get();need(result.length()<=24000,"EVIDENCE_LIMIT");
        event("TOOL_RECORDED",Map.of("request",activeRequest,"name",name,"result",result));validated("TOOL");return result;
    }
    void finish(ChatResponse response) throws Exception {
        time();need(response.message().length()<=4000,"EVIDENCE_LIMIT");
        need(response.contentIds().stream().allMatch(id->id>=101&&id<=104),"SCHEMA_OR_GROUNDING");
        if(turn==1)need(response.contentIds().isEmpty(),"SCHEMA_OR_GROUNDING");
        if(turn>=2)need(response.contentIds().equals(List.of(102L)),"SCHEMA_OR_GROUNDING");
        if(!lastState.equals("PRODUCT_VALIDATED"))validated("TURN");
        event("TURN_RECORDED",Map.of("turnIndex",turn,"answer",response.message(),"selectedContentIds",response.contentIds(),
            "catalogGrounded",response.catalogGrounded(),"usage",Map.of("inputTokens",response.usage().inputTokens(),"outputTokens",response.usage().outputTokens(),"totalTokens",response.usage().totalTokens())));
    }
    Response create(ResponseCreateParams original) throws Exception {
        need(active.compareAndSet(false,true),"DUPLICATE_RUN");
        try{return dispatch(original);}finally{active.set(false);}
    }
    Response dispatch(ResponseCreateParams original) throws Exception {
        time();checkPlan(root,plan);time();need(turn>=0&&sdk!=null,"UNEXPECTED_ROUTE");
        need(original.serviceTier().isEmpty()||original.serviceTier().get().equals(ResponseCreateParams.ServiceTier.DEFAULT),"MODEL_OR_TIER_DRIFT");
        var params=original.toBuilder().serviceTier(ResponseCreateParams.ServiceTier.DEFAULT).build();
        JsonNode body=JSON.readTree(JSON.writeValueAsBytes(params._body()));
        need(BODY.containsAll(body.properties().stream().map(Map.Entry::getKey).toList()),"SOURCE_OR_PAYLOAD_DRIFT");
        need(body.path("model").asText().equals(MODEL)&&body.path("service_tier").asText().equals("default"),"MODEL_OR_TIER_DRIFT");
        need(body.has("store")&&!body.get("store").asBoolean()&&!body.has("reasoning")&&body.path("text").path("format").path("strict").asBoolean(),"SOURCE_OR_PAYLOAD_DRIFT");
        String format=body.path("text").path("format").path("name").asText();
        need(stages==0?format.equals("chat_intent"):routeAccepted&&lastState.equals("PRODUCT_VALIDATED")&&(turn==0?format.equals("catalog_recommendations")&&stages<=4:
            turn==3&&format.equals("catalog_rationale")&&stages==1),"UNEXPECTED_ROUTE");
        int max=body.path("max_output_tokens").asInt();need(max>0&&max<=800-usedOutput&&(stages!=0||max==544)&&requests<9,"RESERVATION_LIMIT");
        BigDecimal amount=new BigDecimal("5000.00").add(BigDecimal.valueOf(max).multiply(new BigDecimal("0.50"))).divide(new BigDecimal("1000000")).multiply(new BigDecimal("1.10"));
        BigDecimal prior=origin.equals("PROVIDER")?new BigDecimal(plan.path("connectivityReservationUsd").asText("0")):BigDecimal.ZERO;
        need(prior.signum()>=0&&prior.compareTo(new BigDecimal("0.00035200"))<=0
            &&reservation.add(amount).add(prior).compareTo(new BigDecimal("0.20"))<=0,"RESERVATION_LIMIT");
        reservation=reservation.add(amount);requests++;stages++;activeRequest=requests;
        JsonNode countBody=tokenBody(body);String inputPin=digest(countBody),generationPin=digest(body);
        event("RESERVED",Map.of("request",requests,"turnIndex",turn,"stage",format,"reservedInput",20000,"reservedOutput",max,
            "reservationUsd",amount.toPlainString(),"countPayload",countBody,"generationPayload",body,
            "countPayloadSha256",inputPin,"generationPayloadSha256",generationPin));lastState="RESERVED";
        var counter=InputTokenCountParams.builder();countBody.properties().forEach(e->counter.putAdditionalBodyProperty(e.getKey(),JsonValue.from(JSON.convertValue(e.getValue(),Object.class))));
        need(countBody.equals(JSON.readTree(JSON.writeValueAsBytes(counter.build()._body()))),"SOURCE_OR_PAYLOAD_DRIFT");
        prepared.accept(body,countBody,turn,stages);long callStart=clock.getAsLong();
        time();event("COUNT_ATTEMPTED",Map.of("request",requests));lastState="COUNT_ATTEMPTED";
        long count;
        try {count=sdk.responses().inputTokens().count(counter.build(),RequestOptions.builder().timeout(remaining(3_000_000_000L)).build()).inputTokens();}
        catch(Exception e){fail("INPUT_COUNT_ERROR",true);throw new Stop("INPUT_COUNT_ERROR");}
        event("COUNT_RECORDED",Map.of("request",requests,"inputTokens",count,"latencyNanos",clock.getAsLong()-callStart));lastState="COUNT_RECORDED";
        time();need(count>=0&&count<=20000,"INPUT_LIMIT");checkPlan(root,plan);time();
        need(generationPin.equals(digest(JSON.valueToTree(params._body())))&&inputPin.equals(digest(tokenBody(body))),"SOURCE_OR_PAYLOAD_DRIFT");
        time();event("GENERATION_ATTEMPTED",Map.of("request",requests));lastState="GENERATION_ATTEMPTED";
        Response response;
        try {response=sdk.responses().create(params,RequestOptions.builder().timeout(remaining(generationTimeoutCap)).build());}
        catch(com.openai.errors.OpenAIServiceException e){String code=e.statusCode()==401||e.statusCode()==403?"AUTH_OR_ACCESS":"PROVIDER_ERROR";fail(code,false);throw new Stop(code);}
        catch(Exception e){fail("PROVIDER_ERROR",true);throw new Stop("PROVIDER_ERROR");}
        // Only explicit public response fields; never SDK exception text, headers or arbitrary metadata.
        var reported=new LinkedHashMap<String,Object>();reported.put("request",requests);reported.put("latencyNanos",clock.getAsLong()-callStart);
        reported.put("model",field(response._model()));reported.put("serviceTier",field(response._serviceTier()));
        reported.put("status",field(response._status()));reported.put("usage",field(response._usage()));reported.put("output",field(response._output()));
        event("RESPONSE_RECORDED",reported);lastState="RESPONSE_RECORDED";
        time();need(JSON.valueToTree(response.model()).asText().equals(MODEL)&&response.serviceTier().filter(Response.ServiceTier.DEFAULT::equals).isPresent(),"MODEL_OR_TIER_DRIFT");
        need(response.status().filter(ResponseStatus.COMPLETED::equals).isPresent(),"INCOMPLETE_RESPONSE");
        try {
            var usage=response.usage().orElseThrow(()->new Stop("MISSING_OR_INVALID_USAGE"));
            need(usage.inputTokens()>=0&&usage.inputTokens()<=count&&usage.outputTokens()>=0&&usage.outputTokens()<=max
                &&usage.totalTokens()==usage.inputTokens()+usage.outputTokens(),"MISSING_OR_INVALID_USAGE");usedOutput+=Math.toIntExact(usage.outputTokens());
        }catch(com.openai.errors.OpenAIInvalidDataException e){throw new Stop("MISSING_OR_INVALID_USAGE");}
        for(var out:response.output())if(out.functionCall().isPresent())need(turn==0&&Set.of("search_catalog","get_content").contains(out.functionCall().get().name()),"UNEXPECTED_TOOL");
        return response;
    }
    void fail(String code,boolean unknown) throws Exception {
        if(stopped)return;
        if(activeRequest==0)event("FAILED_BEFORE_REQUEST",Map.of("turnIndex",turn,"failureCode",code,"reservationRetained",true));
        else event(unknown?"OUTCOME_UNKNOWN":"FAILED",Map.of("request",activeRequest,"turnIndex",turn,"failureCode",code,"reservationRetained",true));
        stopped=true;lastState=unknown?"OUTCOME_UNKNOWN":"FAILED";
    }
    void turnFailed(String code) throws Exception {
        if(!stopped)fail(code,false);
        event("TURN_FAILED",Map.of("turnIndex",turn,"failureCode",code));
        for(int i=turn+1;i<4;i++)event("TURN_NOT_RUN",Map.of("turnIndex",i));
    }
    void end() throws Exception {event("RUN_ENDED",Map.of("reservedUsd",reservation.toPlainString(),"requests",requests,"stopped",stopped,"semanticQuality","UNJUDGED","humanReview","PENDING","finishedAtMillis",System.currentTimeMillis()));}
    public void close(){if(sdk!=null)sdk.close();}
}
