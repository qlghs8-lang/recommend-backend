package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.domain.RecommendationProvenance;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.service.*;
import com.openai.client.OpenAIClient;
import com.openai.core.*;
import com.openai.models.responses.*;
import com.openai.models.responses.inputtokens.InputTokenCountParams;
import com.openai.services.blocking.ResponseService;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.sun.net.httpserver.HttpServer;
import jakarta.persistence.*;
import java.lang.reflect.Proxy;
import java.math.BigDecimal;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.LongSupplier;
import javax.sql.DataSource;
import org.springframework.context.annotation.*;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.orm.jpa.*;
import org.springframework.orm.jpa.vendor.HibernateJpaVendorAdapter;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.annotation.EnableTransactionManagement;
import org.springframework.transaction.support.TransactionSynchronizationManager;

/** Test-only. No env, Boot bootstrap, service database, external URL or real key path. */
public final class ChatQualitySdkMock {
    static final com.fasterxml.jackson.databind.json.JsonMapper JSON = ObjectMappers.jsonMapper();
    static final String MODEL = "gpt-6-luna";
    static final Set<String> TOKEN_FIELDS = Set.of("model", "input", "instructions", "tools", "text",
            "reasoning", "tool_choice", "parallel_tool_calls");
    static final Set<String> BODY_FIELDS = new HashSet<>(TOKEN_FIELDS);
    static { BODY_FIELDS.addAll(Set.of("max_output_tokens", "store", "service_tier", "include")); }
    static final List<String> FAULTS = List.of("INPUT_LIMIT", "COUNT_ERROR", "COUNT_TIMEOUT", "PROVIDER_ERROR",
        "AUTH_OR_ACCESS", "INCOMPLETE_RESPONSE", "MISSING_USAGE", "INVALID_USAGE", "MODEL_DRIFT", "TIER_DRIFT",
        "UNEXPECTED_ROUTE", "UNEXPECTED_TOOL", "FABRICATED_ID", "INVALID_QUOTE", "INVALID_SCHEMA");
    static JsonNode fixture;
    static String phase = "INITIALIZE";
    static void require(boolean ok, String code) { if (!ok) throw new Stop(code); }
    static final class Stop extends RuntimeException { Stop(String code) { super(code, null, false, false); } }
    static ObjectNode project(JsonNode body) {
        ObjectNode out = JSON.createObjectNode();
        new TreeSet<>(TOKEN_FIELDS).forEach(key -> { if (body.has(key)) out.set(key, body.get(key)); });
        return out;
    }
    static JsonNode tree(Object value) { return JSON.valueToTree(value); }
    static JsonNode publicTree(Object value) {
        try { return JSON.readTree(tools.jackson.databind.json.JsonMapper.builder().build().writeValueAsString(value)); }
        catch(Exception e) { throw new Stop("SCHEMA_OR_GROUNDING"); }
    }
    static byte[] bytes(Object value) throws Exception { return JSON.writeValueAsBytes(value); }
    static void exclusive(Path path, Object value) throws Exception {
        Files.write(path, bytes(value), StandardOpenOption.CREATE_NEW);
    }
    static AiProperties properties() {
        var p = new AiProperties();p.setEnabled(true);p.setApiKey("synthetic-sdk-mock-only");p.setModel(MODEL);
        p.setTimeoutSeconds(20);p.setMaxOutputTokens(800);return p;
    }

    @Configuration(proxyBeanMethods=false) @EnableTransactionManagement
    @EnableJpaRepositories(basePackages={"com.example.recommend.repository", "com.example.recommend.chat.repository"})
    @Import({CatalogDetails.class, CatalogRecommendations.class, CatalogRetriever.class,
        CatalogToolService.class, ChatInteractionReader.class})
    static class Config {
        @Bean DataSource dataSource() {
            var d = new DriverManagerDataSource();d.setDriverClassName("org.h2.Driver");
            d.setUrl("jdbc:h2:mem:sdk_mock_"+UUID.randomUUID().toString().replace("-", "")+";DB_CLOSE_DELAY=-1;DB_CLOSE_ON_EXIT=FALSE");
            d.setUsername("sa");d.setPassword("");return d;
        }
        @Bean LocalContainerEntityManagerFactoryBean entityManagerFactory(DataSource d) {
            var f=new LocalContainerEntityManagerFactoryBean();f.setDataSource(d);
            f.setPackagesToScan("com.example.recommend.domain", "com.example.recommend.chat.domain");
            f.setPersistenceUnitName("sdk-mock");f.setJpaVendorAdapter(new HibernateJpaVendorAdapter());
            f.setJpaPropertyMap(Map.of("hibernate.hbm2ddl.auto","create-drop","hibernate.dialect","org.hibernate.dialect.H2Dialect",
                "hibernate.show_sql","false","hibernate.archive.autodetection","none"));return f;
        }
        @Bean @Primary EntityManager entityManager(EntityManagerFactory f) { return SharedEntityManagerCreator.createSharedEntityManager(f); }
        @Bean PlatformTransactionManager transactionManager(EntityManagerFactory f) { return new JpaTransactionManager(f); }
        @Bean AiProperties aiProperties() { return properties(); }
        @Bean Adapter adapter() { return new Adapter(); }
        @Bean ChatRouter router(Adapter a, CatalogRecommendations r, ChatInteractionReader i, CatalogDetails d, AiProperties p) {
            return new ChatRouter(a,r,i,d,p);
        }
    }

    static final class Adapter implements AiClient {
        Guard guard;
        public ChatResponse reply(List<AiMessage> messages) { throw new Stop("UNEXPECTED_ROUTE"); }
        public ChatPlan classify(List<AiMessage> messages, TurnBudget budget) {
            guard.visibleContext = messages.stream().map(m -> Map.of("role",m.role().name(),"text",m.text(),"contentIds",m.contentIds())).toList();
            var plan=guard.product.classify(messages,budget);
            var intent=plan.requests().get(0);
            String route=guard.turn==0?"RECOMMEND":guard.turn==1?"CLARIFY":guard.turn==2?"DETAIL":"RATIONALE";
            require(plan.requests().size()==1 && !plan.comparison() && intent.route().name().equals(route),"UNEXPECTED_ROUTE");
            if (guard.turn==1) require(plan.clarification()!=null && plan.clarification().reason()==Clarification.Reason.TV_DURATION_UNIT
                && messages.get(messages.size()-1).text().contains(plan.clarification().source()),"UNEXPECTED_ROUTE");
            if (guard.turn>=2) require(Objects.equals(intent.referenceTurn(),1)
                && Objects.equals(intent.referencePosition(),guard.turn==2?2:1),"UNEXPECTED_ROUTE");
            guard.plan=tree(Map.of("route",route,"comparison",false,"requests",1,"constraints",publicTree(plan.constraints()),
                "referenceTurn",intent.referenceTurn()==null?0:intent.referenceTurn(),
                "referencePosition",intent.referencePosition()==null?0:intent.referencePosition()));
            return plan;
        }
        public CatalogSelection recommendWithTools(List<AiMessage> messages, CatalogTools tools, TurnBudget budget) {
            guard.visibleCandidates=publicTree(tools.candidates());
            return guard.product.recommendWithTools(messages,new CatalogTools() {
                public List<CatalogCandidate> candidates() { return tools.candidates(); }
                public List<RecommendationConstraint> constraints() { return tools.constraints(); }
                public Map<String,List<Long>> referenceScope() { return tools.referenceScope(); }
                public String execute(String name,String arguments) {
                    guard.time();require(Set.of("search_catalog","get_content").contains(name),"UNEXPECTED_TOOL");
                    require(guard.turn==0 && guard.tools.size()<3,"RESERVATION_LIMIT");
                    String result=tools.execute(name,arguments);
                    require(result.length()<=24000,"SCHEMA_OR_GROUNDING");
                    guard.tools.add(Map.of("name",name,"arguments",arguments,"result",result));return result;
                }
            },budget);
        }
        public CatalogRationale justify(String original,String question,CatalogCandidate work,TurnBudget budget) {
            require(guard.turn==3 && original.equals("우주 배경") && work.id()==102,"UNEXPECTED_ROUTE");
            guard.visibleCandidates=publicTree(List.of(work));return guard.product.justify(original,question,work,budget);
        }
    }

    /** Fail-closed SDK create interceptor. It only owns a loopback SDK created in this class. */
    static final class Guard implements AutoCloseable {
        final Path directory;final String fault;final HttpServer server;final OpenAIClient sdk;final OpenAiClient product;
        final List<Map<String,Object>> requests=new ArrayList<>(),tools=new ArrayList<>(),turns=new ArrayList<>();
        final AtomicBoolean inFlight=new AtomicBoolean();
        LongSupplier clock=System::nanoTime;
        long started=clock.getAsLong(),turnStarted=started;
        int turn=-1,usedOutput,stageCalls,wireCount,wireGeneration;
        BigDecimal reserved=BigDecimal.ZERO;
        JsonNode pendingBody,pendingCount,plan,visibleCandidates=JSON.createArrayNode();
        List<Map<String,Object>> visibleContext=List.of();
        volatile String serverError="";
        String failure="";
        String checkpoint="START";
        long requestStarted;
        Guard(Path directory,String fault) throws Exception {
            this.directory=directory;this.fault=fault;Files.createDirectory(directory);
            exclusive(directory.resolve("run.lock"),Map.of("origin","MOCK_SDK","executionAuthority","NONE"));
            server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
            server.createContext("/v1/responses",exchange -> {
                try {
                    require(exchange.getRequestMethod().equals("POST"),"SOURCE_OR_PAYLOAD_DRIFT");
                    byte[] raw=exchange.getRequestBody().readNBytes(524289);require(raw.length<=524288,"SOURCE_OR_PAYLOAD_DRIFT");
                    var body=JSON.readTree(raw);String path=exchange.getRequestURI().toString();
                    boolean count=path.equals("/v1/responses/input_tokens");
                    require(count||path.equals("/v1/responses"),"SOURCE_OR_PAYLOAD_DRIFT");
                    require(body.equals(count?pendingCount:pendingBody),"SOURCE_OR_PAYLOAD_DRIFT");
                    Map<String,Object> row=requests.get(requests.size()-1);
                    row.put(count?"countWire":"generationWire",body);
                    int status=200;Object response;
                    if (count) {
                        wireCount++;
                        if (fault.equals("COUNT_TIMEOUT")) Thread.sleep(3200);
                        if (fault.equals("COUNT_ERROR")) status=500;
                        response=Map.of("object","response.input_tokens","input_tokens",fault.equals("INPUT_LIMIT")?20001:100);
                    } else {
                        wireGeneration++;
                        if (fault.equals("PROVIDER_ERROR")) status=429;
                        if (fault.equals("AUTH_OR_ACCESS")) status=401;
                        response=fakeResponse();row.put("responseWire",response);
                    }
                    if(status!=200) response=Map.of("error",Map.of("message","synthetic failure","type","mock_error"));
                    byte[] reply=bytes(response);
                    exchange.getResponseHeaders().set("Content-Type","application/json");
                    exchange.getResponseHeaders().set("x-should-retry","true");
                    exchange.sendResponseHeaders(status,reply.length);exchange.getResponseBody().write(reply);
                } catch (Stop e) {serverError=e.getMessage();}
                  catch (Exception e) { if(!fault.equals("COUNT_TIMEOUT"))serverError="FAKE_HTTP_FAILURE"; }
                finally {exchange.close();}
            });server.start();
            sdk=AiConfig.createSdk(properties(),"http://127.0.0.1:"+server.getAddress().getPort()+"/v1");
            var responses=(ResponseService)Proxy.newProxyInstance(ResponseService.class.getClassLoader(),new Class<?>[]{ResponseService.class},
                (proxy,method,args) -> {
                    require(method.getName().equals("create") && args!=null && args.length==2
                        && args[0] instanceof ResponseCreateParams,"UNEXPECTED_ROUTE");
                    return create((ResponseCreateParams)args[0]);
                });
            var guarded=(OpenAIClient)Proxy.newProxyInstance(OpenAIClient.class.getClassLoader(),new Class<?>[]{OpenAIClient.class},
                (proxy,method,args) -> {require(method.getName().equals("responses"),"UNEXPECTED_ROUTE");return responses;});
            product=new OpenAiClient(guarded,properties());
        }
        void time() {
            long now=clock.getAsLong();
            require(now>=started && now-started<150_000_000_000L && now-turnStarted<20_000_000_000L,"DEADLINE");
        }
        void begin(int index) {
            require(failure.isEmpty() && index==turn+1 && index<4,"DUPLICATE_RUN");
            turn=index;turnStarted=clock.getAsLong();usedOutput=0;stageCalls=0;plan=null;visibleCandidates=JSON.createArrayNode();time();
        }
        Duration remaining(long ceiling) {
            time();long now=clock.getAsLong();
            return Duration.ofNanos(Math.min(ceiling,Math.min(20_000_000_000L-(now-turnStarted),150_000_000_000L-(now-started))));
        }
        Response create(ResponseCreateParams original) throws Exception {
            require(inFlight.compareAndSet(false,true),"DUPLICATE_RUN");
            try { return dispatch(original); } finally { inFlight.set(false); }
        }
        Response dispatch(ResponseCreateParams original) throws Exception {
            time();require(turn>=0 && failure.isEmpty(),"DUPLICATE_RUN");
            require(original.serviceTier().isEmpty() || original.serviceTier().get().equals(ResponseCreateParams.ServiceTier.DEFAULT),"MODEL_OR_TIER_DRIFT");
            var params=original.toBuilder().serviceTier(ResponseCreateParams.ServiceTier.DEFAULT).build();
            ObjectNode body=(ObjectNode)JSON.readTree(bytes(params._body()));
            require(BODY_FIELDS.containsAll(new HashSet<>(body.properties().stream().map(Map.Entry::getKey).toList())),"SOURCE_OR_PAYLOAD_DRIFT");
            require(body.path("model").asText().equals(MODEL) && body.path("service_tier").asText().equals("default"),"MODEL_OR_TIER_DRIFT");
            require(body.has("store") && !body.get("store").asBoolean() && !body.has("reasoning"),"SOURCE_OR_PAYLOAD_DRIFT");
            require(body.path("text").path("format").path("strict").asBoolean(),"SOURCE_OR_PAYLOAD_DRIFT");
            String format=body.path("text").path("format").path("name").asText();
            require(stageCalls==0?format.equals("chat_intent"):
                turn==0?format.equals("catalog_recommendations")&&stageCalls<=4:
                turn==3&&format.equals("catalog_rationale")&&stageCalls==1,"UNEXPECTED_ROUTE");
            int max=body.path("max_output_tokens").asInt();
            require(max>0 && max<=800-usedOutput && (stageCalls!=0 || max==544),"RESERVATION_LIMIT");
            require(requests.size()<9,"RESERVATION_LIMIT");
            BigDecimal amount=new BigDecimal("20000").multiply(new BigDecimal("0.25"))
                .add(BigDecimal.valueOf(max).multiply(new BigDecimal("0.50"))).divide(new BigDecimal("1000000")).multiply(new BigDecimal("1.10"));
            require(reserved.add(amount).compareTo(new BigDecimal("0.20"))<=0,"RESERVATION_LIMIT");
            reserved=reserved.add(amount);stageCalls++;
            var row=new LinkedHashMap<String,Object>();row.put("sequence",requests.size()+1);row.put("turnIndex",turn);
            row.put("stage",format);row.put("reservedInput",20000);row.put("reservedOutput",max);
            row.put("reservationUsd",amount.toPlainString());row.put("reservationRetained",true);
            row.put("status","RESERVED");row.put("countAttempted",false);row.put("generationAttempted",false);
            requests.add(row);exclusive(directory.resolve("sdk-"+requests.size()+".lock"),row);
            long callStart=clock.getAsLong();requestStarted=callStart;
            pendingBody=body;pendingCount=project(body);
            var counter=InputTokenCountParams.builder();
            pendingCount.properties().forEach(entry -> counter.putAdditionalBodyProperty(entry.getKey(),
                JsonValue.from(JSON.convertValue(entry.getValue(),Object.class))));
            row.put("countAttempted",true);
            long count;
            try {count=sdk.responses().inputTokens().count(counter.build(),RequestOptions.builder().timeout(remaining(3_000_000_000L)).build()).inputTokens();}
            catch(Exception e) {throw new Stop("INPUT_COUNT_ERROR");}
            row.put("countLatencyNanos",clock.getAsLong()-callStart);
            row.put("countedInput",count);time();
            require(count>=0 && count<=20000,"INPUT_LIMIT");
            require(body.equals(JSON.readTree(bytes(params._body()))) && pendingCount.equals(project(body)),"SOURCE_OR_PAYLOAD_DRIFT");
            row.put("generationAttempted",true);
            Response response;
            try {response=sdk.responses().create(params,RequestOptions.builder().timeout(remaining(Long.MAX_VALUE)).build());}
            catch(com.openai.errors.OpenAIServiceException e) {throw new Stop(e.statusCode()==401||e.statusCode()==403?"AUTH_OR_ACCESS":"PROVIDER_ERROR");}
            catch(Exception e) {throw new Stop("PROVIDER_ERROR");}
            row.put("latencyNanos",clock.getAsLong()-callStart);time();
            checkpoint="RESPONSE_MODEL";
            require(tree(response.model()).asText().equals(MODEL),"MODEL_OR_TIER_DRIFT");
            checkpoint="RESPONSE_TIER";
            require(response.serviceTier().filter(Response.ServiceTier.DEFAULT::equals).isPresent(),"MODEL_OR_TIER_DRIFT");
            checkpoint="RESPONSE_STATUS";
            require(response.status().filter(ResponseStatus.COMPLETED::equals).isPresent(),"INCOMPLETE_RESPONSE");
            checkpoint="RESPONSE_USAGE";
            var usage=response.usage().orElseThrow(()->new Stop("MISSING_OR_INVALID_USAGE"));
            require(usage.inputTokens()>=0 && usage.inputTokens()<=count && usage.outputTokens()>=0 && usage.outputTokens()<=max
                && usage.totalTokens()==usage.inputTokens()+usage.outputTokens(),"MISSING_OR_INVALID_USAGE");
            usedOutput+=Math.toIntExact(usage.outputTokens());require(usedOutput<=800,"RESERVATION_LIMIT");
            row.put("usage",Map.of("inputTokens",usage.inputTokens(),"outputTokens",usage.outputTokens(),"totalTokens",usage.totalTokens()));
            for(var output:response.output()) if(output.functionCall().isPresent()) {
                require(turn==0 && Set.of("search_catalog","get_content").contains(output.functionCall().get().name()),"UNEXPECTED_TOOL");
            }
            row.put("status","SDK_VALIDATED");return response;
        }
        Object fakeResponse() {
            Object output;
            boolean classifier=stageCalls==1;
            if(!classifier && turn==0 && stageCalls<5 && !Set.of("FABRICATED_ID","INVALID_QUOTE","INVALID_SCHEMA").contains(fault)) {
                String name=fault.equals("UNEXPECTED_TOOL")?"get_my_interactions":stageCalls==2?"search_catalog":"get_content";
                String args=name.equals("search_catalog")?"{\"query\":\"요리\"}":name.equals("get_my_interactions")?"{\"contentIds\":[101]}":"{\"contentId\":101}";
                output=Map.of("id","fc_"+stageCalls,"type","function_call","name",name,"call_id","call_"+stageCalls,"arguments",args,"status","completed");
            } else {
                String text;
                if(classifier) text=classification();
                else if(turn==3) text="{\"evidence\":[{\"field\":\"OVERVIEW\",\"quote\":\"우주 신호\"}],\"interpretation\":\"우주 배경 요청과 연결돼요.\"}";
                else text="{\"recommendations\":[{\"contentId\":"+(fault.equals("FABRICATED_ID")?999999:101)+",\"evidence\":[{\"field\":\"OVERVIEW\",\"quote\":\""+(fault.equals("INVALID_QUOTE")?"없는 구절":"음식을 만들며")+"\"}],\"interpretation\":\"요리 과정이 담겨 있어요.\"}]}";
                if(fault.equals("INVALID_SCHEMA")&&!classifier)text="{}";
                output=Map.of("id","msg_mock","type","message","role","assistant","status","completed",
                    "content",List.of(Map.of("type","output_text","text",text,"annotations",List.of())));
            }
            var response=new LinkedHashMap<String,Object>();response.put("id","resp_mock_"+requests.size());response.put("object","response");
            response.put("created_at",1);response.put("model",fault.equals("MODEL_DRIFT")?"other-model":MODEL);
            response.put("service_tier",fault.equals("TIER_DRIFT")?"priority":"default");
            response.put("status",fault.equals("INCOMPLETE_RESPONSE")?"incomplete":"completed");response.put("output",List.of(output));
            if(!fault.equals("MISSING_USAGE"))response.put("usage",Map.of("input_tokens",100,"output_tokens",10,
                "total_tokens",fault.equals("INVALID_USAGE")?111:110,"input_tokens_details",Map.of("cached_tokens",0),
                "output_tokens_details",Map.of("reasoning_tokens",0)));
            return response;
        }
        String classification() {
            String operation=turn==0?(fault.equals("UNEXPECTED_ROUTE")?"{\"route\":\"PERSONALIZED\",\"media\":\"ANY\",\"mediaSource\":null}":
                "{\"route\":\"RECOMMEND\",\"media\":\"MOVIE\",\"mediaSource\":\"영화\"}"):
                turn==1?"{\"route\":\"CLARIFY\",\"reason\":\"TV_DURATION_UNIT\",\"source\":\"짧은 시리즈\"}":
                turn==2?"{\"route\":\"DETAIL\",\"media\":\"ANY\",\"title\":null,\"contentId\":null,\"releaseYear\":null,\"referenceTurn\":1,\"referencePosition\":2}":
                "{\"route\":\"RATIONALE\",\"referenceTurn\":1,\"referencePosition\":1}";
            String constraints=turn==0?"[{\"kind\":\"MINUTES_MAX\",\"value\":\"100\",\"source\":\"100분 이하\",\"terms\":[]},{\"kind\":\"TOPIC\",\"value\":\"요리\",\"source\":\"요리가 중심\",\"terms\":[\"요리\",\"음식\"]}]":"[]";
            return "{\"composition\":{\"requests\":["+operation+"],\"comparison\":false,\"splitAfter\":null},\"constraints\":"+constraints+"}";
        }
        void fail(String code) {
            failure=code;
            if(!requests.isEmpty()) {
                var row=requests.get(requests.size()-1);row.put("status","FAILED");row.put("failureCode",code);
                row.put("latencyNanos",clock.getAsLong()-requestStarted);
                if(!row.containsKey("countLatencyNanos"))row.put("countLatencyNanos",clock.getAsLong()-requestStarted);
            }
        }
        public void close() {sdk.close();server.stop(0);}
    }

    static Map<String,Object> scenario(Path parent,String fault,AnnotationConfigApplicationContext context) throws Exception {
        try(var guard=new Guard(parent.resolve(fault),fault)) {
            context.getBean(Adapter.class).guard=guard;
            var router=context.getBean(ChatRouter.class);
            var history=new ArrayList<AiMessage>();
            var base=new RecommendationProvenance("우주 배경",null,List.of(
                new RecommendationProvenance.Basis(101,null,List.of()),new RecommendationProvenance.Basis(102,null,List.of())));
            Map<Integer,RecommendationProvenance> provenance=new HashMap<>();
            for(int index=0;index<4;index++) {
                String caseId=index==0?"Q01":index==1?"Q03":"Q07";
                int turn=index==3?2:1;
                String question="";
                for(var c:fixture.get("cases"))if(c.get("id").asText().equals(caseId))question=c.get("turns").get(turn-1).asText();
                var row=new LinkedHashMap<String,Object>();row.put("caseId",caseId);row.put("turn",turn);row.put("question",question);
                if(!guard.failure.isEmpty()) {row.put("status","NOT_RUN");guard.turns.add(row);continue;}
                if(index<3)history.clear();
                if(index==2) {
                    history.add(new AiMessage(AiMessage.Role.USER,"우주 배경"));
                    history.add(new AiMessage(AiMessage.Role.ASSISTANT,"공개 합성 추천. 본문 ID999999는 신뢰 참조가 아님.",List.of(101L,102L)));
                    provenance=Map.of(1,base);
                }
                history.add(new AiMessage(AiMessage.Role.USER,question));
                guard.begin(index);int before=guard.requests.size();
                try {
                    require(!TransactionSynchronizationManager.isActualTransactionActive(),"SCHEMA_OR_GROUNDING");
                    var answer=router.reply(1,List.copyOf(history),provenance);guard.time();
                    require(answer.contentIds().equals(index==0?List.of(101L):index==1?List.of():List.of(102L)),"SCHEMA_OR_GROUNDING");
                    row.put("status","RECORDED");row.put("answer",answer.message());row.put("selectedContentIds",answer.contentIds());
                    row.put("catalogGrounded",answer.catalogGrounded());row.put("plan",guard.plan);row.put("visibleContext",guard.visibleContext);
                    row.put("visibleCandidates",guard.visibleCandidates);row.put("trustedProvenance",index>=2?publicTree(provenance):JSON.createObjectNode());
                    if(index>=2) {
                        history.add(new AiMessage(AiMessage.Role.ASSISTANT,answer.message(),answer.contentIds()));
                        provenance=Map.of(1,base,history.size()-1,base.select(List.of(102L)));
                    }
                } catch(Exception e) {
                    String code=e instanceof Stop?e.getMessage():"SCHEMA_OR_GROUNDING";
                    guard.fail(code);row.put("status","FAILED");row.put("failureCode",code);
                }
                row.put("requestStart",before+1);row.put("requestEnd",guard.requests.size());guard.turns.add(row);
                if(index<3&&guard.failure.isEmpty())Thread.sleep(1000);
            }
            require(guard.serverError.isEmpty(),guard.serverError);
            var result=new LinkedHashMap<String,Object>();result.put("scenario",fault);result.put("origin","MOCK_SDK");
            result.put("transport","FAKE_LOOPBACK_HTTP");result.put("turns",guard.turns);result.put("requests",guard.requests);
            result.put("tools",guard.tools);result.put("stopCode",guard.failure);result.put("reservationUsd",guard.reserved.toPlainString());
            result.put("countHttpRequests",guard.wireCount);result.put("generationHttpRequests",guard.wireGeneration);
            exclusive(guard.directory.resolve("evidence.json"),result);return result;
        }
    }
    static void rejected(Guard g,ResponseCreateParams params,String code,String label,List<String> done) throws Exception {
        try {g.create(params);throw new AssertionError();}
        catch(Stop e) {require(e.getMessage().equals(code),"POLICY_TEST");}
        require(g.wireCount==0 && g.wireGeneration==0,"POLICY_TEST");done.add(label);
    }
    static List<String> policyChecks(Path parent) throws Exception {
        var done=new ArrayList<String>();
        try(var g=new Guard(parent.resolve("POLICY"),"NONE")) {
            g.begin(0);long now=g.started;g.turnStarted=now;
            g.clock=()->now+20_000_000_000L;
            try {g.time();throw new AssertionError();}catch(Stop e){require(e.getMessage().equals("DEADLINE"),"POLICY_TEST");}done.add("TURN_DEADLINE");
            g.clock=()->now+150_000_000_000L;g.turnStarted=g.clock.getAsLong();
            try {g.time();throw new AssertionError();}catch(Stop e){require(e.getMessage().equals("DEADLINE"),"POLICY_TEST");}done.add("RUN_DEADLINE");
            g.clock=System::nanoTime;g.turnStarted=g.clock.getAsLong();
            try {g.begin(0);throw new AssertionError();}catch(Stop e){require(e.getMessage().equals("DUPLICATE_RUN"),"POLICY_TEST");}done.add("REPEAT_TURN");
            try {exclusive(g.directory.resolve("run.lock"),Map.of());throw new AssertionError();}catch(FileAlreadyExistsException expected){}done.add("EXCLUSIVE_RUN_LOCK");
            g.inFlight.set(true);
            try {g.create(null);throw new AssertionError();}catch(Stop e){require(e.getMessage().equals("DUPLICATE_RUN"),"POLICY_TEST");}done.add("CONCURRENT_SDK");
            g.inFlight.set(false);
            var healthy=JSON.readTree(Files.readAllBytes(parent.resolve("NONE/evidence.json")));
            var body=JSON.treeToValue(healthy.get("requests").get(0).get("generationWire"),ResponseCreateParams.Body.class);
            var params=ResponseCreateParams.builder().body(body).build();
            for(int i=0;i<9;i++)g.requests.add(new LinkedHashMap<>());
            rejected(g,params,"RESERVATION_LIMIT","REQUEST_CEILING",done);g.requests.clear();
            g.usedOutput=300;rejected(g,params,"RESERVATION_LIMIT","SHARED_OUTPUT",done);g.usedOutput=0;
            rejected(g,params.toBuilder().maxOutputTokens(545).build(),"RESERVATION_LIMIT","OUTPUT_ALLOWANCE",done);
            g.reserved=new BigDecimal("0.20");rejected(g,params,"RESERVATION_LIMIT","RESERVATION_CEILING",done);g.reserved=BigDecimal.ZERO;
            rejected(g,params.toBuilder().model("other-model").build(),"MODEL_OR_TIER_DRIFT","REQUEST_MODEL",done);
            rejected(g,params.toBuilder().serviceTier(ResponseCreateParams.ServiceTier.PRIORITY).build(),"MODEL_OR_TIER_DRIFT","REQUEST_TIER",done);
            rejected(g,params.toBuilder().store(true).build(),"SOURCE_OR_PAYLOAD_DRIFT","STORE_DISABLED",done);
            rejected(g,params.toBuilder().putAdditionalBodyProperty("new_field",JsonValue.from("drift")).build(),"SOURCE_OR_PAYLOAD_DRIFT","UNKNOWN_FIELD",done);
            g.turn=1;g.stageCalls=1;rejected(g,params,"UNEXPECTED_ROUTE","UNEXPECTED_STAGE",done);
            require(g.reserved.signum()==0 && g.requests.isEmpty(),"POLICY_TEST");
        }
        return done;
    }
    public static void main(String[] args) throws Exception {
        try {
            require(args.length==0,"INVALID_ARGUMENTS");
            fixture=JSON.readTree(Files.readAllBytes(Path.of("fixture.json")));
            var scenarios=new ArrayList<Map<String,Object>>();
            phase="CONTEXT";
            try(var context=new AnnotationConfigApplicationContext(Config.class)) {
                var ds=context.getBean(DataSource.class);
                try(var c=ds.getConnection()) {require(c.getMetaData().getURL().startsWith("jdbc:h2:mem:sdk_mock_"),"DATABASE_SCOPE");}
                var jdbc=new JdbcTemplate(ds);
                for(var c:fixture.get("catalog")) jdbc.update("insert into contents(id,title,type,overview,runtimeMinutes,episodeRuntimeMinutes) values(?,?,?,?,?,?)",
                    c.get("id").asLong(),c.get("title").asText(),c.get("type").asText(),c.get("overview").asText(),
                    c.get("runtimeMinutes").isNull()?null:c.get("runtimeMinutes").asInt(),
                    c.get("episodeRuntimeMinutes").isNull()?null:c.get("episodeRuntimeMinutes").asInt());
                phase="HEALTHY";scenarios.add(scenario(Path.of("."),"NONE",context));
                for(String fault:FAULTS) {phase=fault;scenarios.add(scenario(Path.of("."),fault,context));}
            }
            phase="POLICY";
            var result=Map.of("protocol","CHAT_QUALITY_SDK_MOCK_V1","origin","MOCK_SDK","executionAuthority","NONE",
                "actualExternalCalls",0,"serviceDatabaseAccessed",false,"semanticQuality","UNJUDGED","humanReview","PENDING",
                "scenarios",scenarios,"policyChecks",policyChecks(Path.of(".")));
            exclusive(Path.of("sdk-evidence.json"),result);
        } catch(Throwable e) {
            exclusive(Path.of("failure.json"),Map.of("phase",phase,"exceptionClass",e.getClass().getSimpleName()));
            throw new IllegalStateException("MOCK_SDK_FAILED");
        }
    }
}
