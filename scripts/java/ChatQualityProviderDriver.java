package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.domain.RecommendationProvenance;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.service.*;
import com.fasterxml.jackson.databind.JsonNode;
import com.sun.net.httpserver.HttpServer;
import jakarta.persistence.*;
import java.net.InetSocketAddress;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import javax.sql.DataSource;
import org.springframework.context.annotation.*;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.orm.jpa.*;
import org.springframework.orm.jpa.vendor.HibernateJpaVendorAdapter;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.annotation.EnableTransactionManagement;

/** Complete isolated evaluation flow. Default invocation performs fake transport only. */
public final class ChatQualityProviderDriver {
    static final com.fasterxml.jackson.databind.json.JsonMapper JSON=QualityProviderSession.JSON;
    static Path root,work;static JsonNode binding,fixture;static String phase="INITIALIZE";
    static final List<String> FAULTS=List.of("NONE","INPUT_LIMIT","COUNT_ERROR","COUNT_TIMEOUT","PROVIDER_ERROR","AUTH_OR_ACCESS",
        "INCOMPLETE_RESPONSE","MISSING_USAGE","INVALID_USAGE","MODEL_DRIFT","TIER_DRIFT","UNEXPECTED_ROUTE","UNEXPECTED_TOOL",
        "FABRICATED_ID","INVALID_QUOTE","INVALID_SCHEMA","LATE_ROUTE","PAYLOAD_DRIFT","AFTER_COUNT_DEADLINE","GENERATION_TIMEOUT");
    static void need(boolean v,String code){QualityProviderSession.need(v,code);}
    static JsonNode publicTree(Object value) throws Exception {
        return JSON.readTree(tools.jackson.databind.json.JsonMapper.builder().build().writeValueAsString(value));
    }
    @Configuration(proxyBeanMethods=false) @EnableTransactionManagement
    @EnableJpaRepositories(basePackages={"com.example.recommend.repository","com.example.recommend.chat.repository"})
    @Import({CatalogDetails.class,CatalogRecommendations.class,CatalogRetriever.class,CatalogToolService.class,ChatInteractionReader.class})
    static class Config {
        @Bean DataSource dataSource(){var d=new DriverManagerDataSource();d.setDriverClassName("org.h2.Driver");
            d.setUrl("jdbc:h2:mem:provider_eval_"+UUID.randomUUID().toString().replace("-","")+";DB_CLOSE_DELAY=-1;DB_CLOSE_ON_EXIT=FALSE");d.setUsername("sa");d.setPassword("");return d;}
        @Bean LocalContainerEntityManagerFactoryBean entityManagerFactory(DataSource d){var f=new LocalContainerEntityManagerFactoryBean();f.setDataSource(d);
            f.setPackagesToScan("com.example.recommend.domain","com.example.recommend.chat.domain");f.setPersistenceUnitName("provider-evaluation-only");
            f.setJpaVendorAdapter(new HibernateJpaVendorAdapter());f.setJpaPropertyMap(Map.of("hibernate.hbm2ddl.auto","create-drop",
                "hibernate.dialect","org.hibernate.dialect.H2Dialect","hibernate.show_sql","false","hibernate.archive.autodetection","none"));return f;}
        @Bean @Primary EntityManager entityManager(EntityManagerFactory f){return SharedEntityManagerCreator.createSharedEntityManager(f);}
        @Bean PlatformTransactionManager transactionManager(EntityManagerFactory f){return new JpaTransactionManager(f);}
        @Bean AiProperties properties(){return QualityProviderSession.properties();}
        @Bean Adapter adapter(){return new Adapter();}
        @Bean ChatRouter router(Adapter a,CatalogRecommendations r,ChatInteractionReader i,CatalogDetails d,AiProperties p){return new ChatRouter(a,r,i,d,p);}
    }
    static final class Adapter implements AiClient {
        QualityProviderSession session;
        public ChatResponse reply(List<AiMessage> context){throw new QualityProviderSession.Stop("UNEXPECTED_ROUTE");}
        public ChatPlan classify(List<AiMessage> context,TurnBudget budget){
            try {var plan=session.product.classify(context,budget);session.classified(plan);return plan;}
            catch(QualityProviderSession.Stop e){throw e;}catch(Exception e){throw new QualityProviderSession.Stop("SCHEMA_OR_GROUNDING");}
        }
        public CatalogSelection recommendWithTools(List<AiMessage> context,CatalogTools tools,TurnBudget budget){
            try {session.event("CANDIDATES_RECORDED",Map.of("turnIndex",session.turn,"candidates",publicTree(tools.candidates()),"constraints",publicTree(tools.constraints())));
                return session.product.recommendWithTools(context,new CatalogTools(){
                    public List<CatalogCandidate> candidates(){return tools.candidates();}
                    public List<RecommendationConstraint> constraints(){return tools.constraints();}
                    public Map<String,List<Long>> referenceScope(){return tools.referenceScope();}
                    public String execute(String name,String arguments){try{return session.tool(name,arguments,()->tools.execute(name,arguments));}
                        catch(QualityProviderSession.Stop e){throw e;}catch(Exception e){throw new QualityProviderSession.Stop("SCHEMA_OR_GROUNDING");}}
                },budget);
            }catch(QualityProviderSession.Stop e){throw e;}catch(Exception e){throw new QualityProviderSession.Stop("SCHEMA_OR_GROUNDING");}
        }
        public CatalogRationale justify(String original,String question,CatalogCandidate candidate,TurnBudget budget){
            need(session.turn==3&&original.equals("우주 배경")&&candidate.id()==102,"UNEXPECTED_ROUTE");
            try {session.event("CANDIDATES_RECORDED",Map.of("turnIndex",session.turn,"candidates",publicTree(List.of(candidate)),"originalRequest",original));}
            catch(Exception e){throw new QualityProviderSession.Stop("EVIDENCE_WRITE_FAILED");}
            return session.product.justify(original,question,candidate,budget);
        }
    }
    static final class Fake implements AutoCloseable {
        final String fault;final HttpServer server;final ExecutorService executor=Executors.newCachedThreadPool();
        QualityProviderSession session;volatile JsonNode body,count;int turn,stage,countCalls,generationCalls;String error="";
        Fake(String fault)throws Exception {
            this.fault=fault;server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);server.setExecutor(executor);
            server.createContext("/v1/responses",exchange->{try{
                byte[] raw=exchange.getRequestBody().readNBytes(524289);need(raw.length<=524288,"FAKE_PAYLOAD_LIMIT");
                boolean counting=exchange.getRequestURI().toString().equals("/v1/responses/input_tokens");
                need(exchange.getRequestMethod().equals("POST")&&(counting||exchange.getRequestURI().toString().equals("/v1/responses")),"FAKE_PATH");
                need(QualityProviderSession.parse(raw).equals(counting?count:body),"FAKE_PAYLOAD_DRIFT");
                Object response;int status=200;
                if(counting){countCalls++;if(fault.equals("COUNT_TIMEOUT"))Thread.sleep(3200);
                    if(fault.equals("COUNT_ERROR"))status=500;
                    response=Map.of("object","response.input_tokens","input_tokens",fault.equals("INPUT_LIMIT")?20001:100);
                    if(fault.equals("AFTER_COUNT_DEADLINE")){long now=session.turnStarted+20_000_000_001L;session.clock=()->now;}
                }else {generationCalls++;if(fault.equals("GENERATION_TIMEOUT"))Thread.sleep(800);
                    if(fault.equals("PROVIDER_ERROR"))status=429;if(fault.equals("AUTH_OR_ACCESS"))status=401;response=response();}
                if(status!=200)response=Map.of("error",Map.of("message","synthetic failure","type","mock_error"));
                byte[] reply=JSON.writeValueAsBytes(response);exchange.getResponseHeaders().set("Content-Type","application/json");
                exchange.getResponseHeaders().set("x-should-retry","true");exchange.sendResponseHeaders(status,reply.length);exchange.getResponseBody().write(reply);
            }catch(InterruptedException e){Thread.currentThread().interrupt();}
             catch(java.io.IOException e){if(!Set.of("COUNT_TIMEOUT","GENERATION_TIMEOUT").contains(fault))error="FAKE_IO";}
             catch(Exception e){error=e instanceof QualityProviderSession.Stop?((QualityProviderSession.Stop)e).code:"FAKE_CONTRACT";}finally{exchange.close();}});server.start();
        }
        void attach(QualityProviderSession s){
            session=s;var props=QualityProviderSession.properties();props.setApiKey("synthetic-provider-dry-run-only");
            s.attach(AiConfig.createSdk(props,"http://127.0.0.1:"+server.getAddress().getPort()+"/v1"));
            if(fault.equals("GENERATION_TIMEOUT"))s.generationTimeoutCap=500_000_000L;
            s.prepared=(b,c,t,step)->{body=b;count=c;turn=t;stage=step;
                if(fault.equals("PAYLOAD_DRIFT"))((com.fasterxml.jackson.databind.node.ObjectNode)b).put("instructions","DRY_RUN_CHANGED_AFTER_RESERVATION");};
        }
        Object response(){
            boolean classify=stage==1;Object output;
            if(!classify&&turn==0&&stage<5&&!Set.of("FABRICATED_ID","INVALID_QUOTE","INVALID_SCHEMA").contains(fault)){
                String name=fault.equals("UNEXPECTED_TOOL")?"get_my_interactions":stage==2?"search_catalog":"get_content";
                String args=name.equals("search_catalog")?"{\"query\":\"요리\"}":name.equals("get_my_interactions")?"{\"contentIds\":[101]}":"{\"contentId\":101}";
                output=Map.of("id","fc_"+stage,"type","function_call","call_id","call_"+stage,"name",name,"arguments",args,"status","completed");
            }else{
                String text=classify?classification():turn==3?"{\"evidence\":[{\"field\":\"OVERVIEW\",\"quote\":\"우주 신호\"}],\"interpretation\":\"우주 배경 요청과 연결돼요.\"}":
                    "{\"recommendations\":[{\"contentId\":"+(fault.equals("FABRICATED_ID")?999999:101)+",\"evidence\":[{\"field\":\"OVERVIEW\",\"quote\":\""+
                    (fault.equals("INVALID_QUOTE")?"없는 구절":"음식을 만들며")+"\"}],\"interpretation\":\"요리 과정이 담겨 있어요.\"}]}";
                if(!classify&&fault.equals("INVALID_SCHEMA"))text="{}";
                output=Map.of("id","msg_mock","type","message","role","assistant","status","completed","content",List.of(Map.of("type","output_text","text",text,"annotations",List.of())));
            }
            var out=new LinkedHashMap<String,Object>();out.put("id","resp_mock");out.put("object","response");out.put("created_at",1);
            out.put("model",fault.equals("MODEL_DRIFT")?"other-model":QualityProviderSession.MODEL);out.put("service_tier",fault.equals("TIER_DRIFT")?"priority":"default");
            out.put("status",fault.equals("INCOMPLETE_RESPONSE")?"incomplete":"completed");out.put("output",List.of(output));
            if(!fault.equals("MISSING_USAGE"))out.put("usage",Map.of("input_tokens",100,"output_tokens",10,"total_tokens",fault.equals("INVALID_USAGE")?111:110,
                "input_tokens_details",Map.of("cached_tokens",0),"output_tokens_details",Map.of("reasoning_tokens",0)));
            return out;
        }
        String classification(){
            String operation=turn==0?(fault.equals("UNEXPECTED_ROUTE")?"{\"route\":\"PERSONALIZED\",\"media\":\"ANY\",\"mediaSource\":null}":
                "{\"route\":\"RECOMMEND\",\"media\":\"MOVIE\",\"mediaSource\":\"영화\"}"):
                turn==1?(fault.equals("LATE_ROUTE")?"{\"route\":\"GREETING\"}":"{\"route\":\"CLARIFY\",\"reason\":\"TV_DURATION_UNIT\",\"source\":\"짧은 시리즈\"}"):
                turn==2?"{\"route\":\"DETAIL\",\"media\":\"ANY\",\"title\":null,\"contentId\":null,\"releaseYear\":null,\"referenceTurn\":1,\"referencePosition\":2}":
                "{\"route\":\"RATIONALE\",\"referenceTurn\":1,\"referencePosition\":1}";
            String constraints=turn==0?"[{\"kind\":\"MINUTES_MAX\",\"value\":\"100\",\"source\":\"100분 이하\",\"terms\":[]},{\"kind\":\"TOPIC\",\"value\":\"요리\",\"source\":\"요리가 중심\",\"terms\":[\"요리\",\"음식\"]}]":"[]";
            return "{\"composition\":{\"requests\":["+operation+"],\"comparison\":false,\"splitAfter\":null},\"constraints\":"+constraints+"}";
        }
        public void close(){server.stop(0);executor.shutdownNow();}
    }
    static void seed(AnnotationConfigApplicationContext context)throws Exception {
        DataSource ds=context.getBean(DataSource.class);try(var c=ds.getConnection()){need(c.getMetaData().getURL().startsWith("jdbc:h2:mem:provider_eval_"),"DATABASE_SCOPE");}
        var jdbc=new JdbcTemplate(ds);
        for(var c:fixture.get("catalog"))jdbc.update("insert into contents(id,title,type,overview,runtimeMinutes,episodeRuntimeMinutes) values(?,?,?,?,?,?)",
            c.get("id").asLong(),c.get("title").asText(),c.get("type").asText(),c.get("overview").asText(),c.get("runtimeMinutes").isNull()?null:c.get("runtimeMinutes").asInt(),
            c.get("episodeRuntimeMinutes").isNull()?null:c.get("episodeRuntimeMinutes").asInt());
    }
    static String question(int index){String id=index==0?"Q01":index==1?"Q03":"Q07";for(var c:fixture.get("cases"))if(c.get("id").asText().equals(id))return c.get("turns").get(index==3?1:0).asText();throw new AssertionError();}
    static void flow(QualityProviderSession s,AnnotationConfigApplicationContext context)throws Exception {
        context.getBean(Adapter.class).session=s;var history=new ArrayList<AiMessage>();
        var base=new RecommendationProvenance("우주 배경",null,List.of(new RecommendationProvenance.Basis(101,null,List.of()),new RecommendationProvenance.Basis(102,null,List.of())));
        Map<Integer,RecommendationProvenance> provenance=Map.of();
        for(int index=0;index<4;index++){
            if(index<3)history.clear();
            if(index==2){history.add(new AiMessage(AiMessage.Role.USER,"우주 배경"));history.add(new AiMessage(AiMessage.Role.ASSISTANT,"공개 합성 추천. 본문 ID999999는 신뢰 참조가 아님.",List.of(101L,102L)));provenance=Map.of(1,base);}
            history.add(new AiMessage(AiMessage.Role.USER,question(index)));
            try {
                s.begin(index,Map.of("question",question(index),"context",history.stream().map(m->Map.of("role",m.role().name(),"text",m.text(),"contentIds",m.contentIds())).toList(),
                    "trustedProvenance",publicTree(provenance)));
                var answer=context.getBean(ChatRouter.class).reply(1,List.copyOf(history),provenance);s.finish(answer);
                if(index>=2){history.add(new AiMessage(AiMessage.Role.ASSISTANT,answer.message(),answer.contentIds()));provenance=Map.of(1,base,history.size()-1,base.select(List.of(102L)));}
                if(index<3)Thread.sleep(1000);
            }catch(Exception error){String code=error instanceof QualityProviderSession.Stop?((QualityProviderSession.Stop)error).code:"SCHEMA_OR_GROUNDING";s.turnFailed(code);break;}
        }
        s.end();
    }
    static int child(String...arguments)throws Exception {
        var options=new ArrayList<String>(List.of("-Xmx256m","-XX:+DisableAttachMechanism","-XX:-UsePerfData","-classpath",System.getProperty("java.class.path"),ChatQualityProviderDriver.class.getName()));
        options.addAll(List.of(arguments));var text=new StringBuilder();for(String option:options){need(!option.contains("\n")&&!option.contains("\r")&&!option.contains("\""),"POLICY_TEST");text.append('"').append(option.replace('\\','/')).append("\"\n");}
        Path args=work.resolve("child-"+UUID.randomUUID()+".args");Files.writeString(args,text.toString(),StandardOpenOption.CREATE_NEW);
        var p=new ProcessBuilder(Path.of(System.getProperty("java.home"),"bin","java.exe").toString(),"@"+args.toString()).redirectOutput(ProcessBuilder.Redirect.DISCARD).redirectError(ProcessBuilder.Redirect.DISCARD).start();
        if(!p.waitFor(20,TimeUnit.SECONDS)){p.destroyForcibly();throw new AssertionError();}return p.exitValue();
    }
    static void childMode(String[] args)throws Exception {
        String operation=args[1];Path common=work.resolve("child-locks"),directory=work.resolve("child-"+args[2]);
        try(var session=QualityProviderSession.dry(root,common,directory,binding,operation)){
            if(args[0].equals("--claim"))return;
            session.begin(0,Map.of("question",question(0)));session.activeRequest=1;session.requests=1;
            session.crashAfter=args[3];
            session.event("RESERVED",Map.of("request",1,"turnIndex",0,"stage","CRASH_PROBE","reservedInput",20000,"reservedOutput",544,
                "reservationUsd","0.00579920","probeOnly",true));
            session.event("COUNT_ATTEMPTED",Map.of("request",1));session.event("COUNT_RECORDED",Map.of("request",1,"inputTokens",100,"latencyNanos",1));
            session.event("GENERATION_ATTEMPTED",Map.of("request",1));session.event("RESPONSE_RECORDED",Map.of("request",1,"probeOnly",true));
        }catch(QualityProviderSession.Stop e){if(e.code.equals("DUPLICATE_RUN"))System.exit(73);throw e;}
    }
    static void policyChecks()throws Exception {
        int[] keyReads={0};try{QualityProviderSession.provider(null,work.resolve("unauthorized"),()->{keyReads[0]++;return "NEVER_READ";});throw new AssertionError();}
        catch(QualityProviderSession.Stop e){need(e.code.equals("AUTHORIZATION_REQUIRED"),"POLICY_TEST");}need(keyReads[0]==0,"POLICY_TEST");
        var changed=binding.deepCopy();((com.fasterxml.jackson.databind.node.ObjectNode)changed.path("sourceSha256")).put("src/main/java/com/example/recommend/chat/client/OpenAiClient.java","0".repeat(64));
        try{QualityProviderSession.dry(root,work.resolve("no-lock"),work.resolve("source-drift"),changed,"source-drift");throw new AssertionError();}
        catch(QualityProviderSession.Stop e){need(e.code.equals("SOURCE_OR_PAYLOAD_DRIFT"),"POLICY_TEST");}
        need(!Files.exists(work.resolve("source-drift"))&&!Files.exists(work.resolve("no-lock")),"POLICY_TEST");
        Path denied=work.resolve("denied-plan");Files.createDirectory(denied);QualityProviderSession.write(denied.resolve("execution-plan.json"),binding);
        try{QualityProviderSession.Grant.load(root,denied,QualityProviderSession.sha(Files.readAllBytes(denied.resolve("execution-plan.json"))),"0".repeat(64),"0".repeat(64),System.currentTimeMillis());throw new AssertionError();}
        catch(QualityProviderSession.Stop e){need(e.code.equals(root.equals(QualityProviderSession.WORKING)?"AUTHORIZATION_REQUIRED":"WORKING_CHECKOUT_ONLY"),"POLICY_TEST");}
        need(child("--claim","same-approval","first")==0,"POLICY_TEST");need(child("--claim","same-approval","new-uuid")==73,"POLICY_TEST");
        need(child("--claim","same-approval","third-process")==73,"POLICY_TEST");
        for(String stage:List.of("RESERVED","COUNT_ATTEMPTED","COUNT_RECORDED","GENERATION_ATTEMPTED","RESPONSE_RECORDED")){
            need(child("--crash","crash-"+stage,stage,stage)==86,"POLICY_TEST");
            need(child("--claim","crash-"+stage,stage+"-replay")==73,"POLICY_TEST");
        }
        QualityProviderSession.write(work.resolve("policy-result.json"),Map.of("missingApprovalKeyReads",0,"crossProcessDuplicatesRejected",2,"crashStages",5,"crashReplaysRejected",5,"sourceDriftRejectedBeforeLock",true,"dryPlanCannotAuthorizeProvider",true));
        connectionPolicyChecks();
    }
    static void connectionPolicyChecks()throws Exception {
        String pin="a".repeat(64);
        var receipt=JSON.valueToTree(Map.ofEntries(Map.entry("protocol","CHAT_QUALITY_CONNECTION_V1"),Map.entry("origin","PROVIDER"),
            Map.entry("status","PASS_CONNECTION_PROBE"),Map.entry("planSha256",pin),Map.entry("model","gpt-6-luna"),Map.entry("serviceTier","default"),
            Map.entry("countAttempts",1),Map.entry("generationAttempts",1),Map.entry("countedInput",8),
            Map.entry("usage",Map.of("input_tokens",8,"output_tokens",1,"total_tokens",9)),Map.entry("text","OK"),
            Map.entry("reservationUsd","0.00035200"),Map.entry("countBilling","UNKNOWN"),Map.entry("actualBilling","UNKNOWN"),Map.entry("finishedAtMillis",1400)));
        QualityProviderSession.connection(receipt,pin,1500);int rejected=0;
        for(String field:List.of("origin","status","model","serviceTier","planSha256","countAttempts","generationAttempts","countedInput","text","reservationUsd","countBilling","finishedAtMillis")){
            var changed=receipt.deepCopy();((com.fasterxml.jackson.databind.node.ObjectNode)changed).put(field,"INVALID");
            try{QualityProviderSession.connection(changed,pin,1500);throw new AssertionError();}
            catch(QualityProviderSession.Stop e){need(e.code.equals("CONNECTIVITY_REQUIRED"),"POLICY_TEST");rejected++;}
        }
        if(root.equals(QualityProviderSession.WORKING)){
            var plan=(com.fasterxml.jackson.databind.node.ObjectNode)binding.deepCopy();plan.put("kind","EXECUTION_PLAN");plan.put("offlineVerified",true);
            plan.put("pricingCheckedAtMillis",1000);plan.put("connectivityReservationUsd","0.00035200");
            Path classes=Path.of(QualityProviderSession.class.getProtectionDomain().getCodeSource().getLocation().toURI());var pins=new TreeMap<String,String>();
            try(var files=Files.walk(classes)){for(Path p:files.filter(Files::isRegularFile).toList())pins.put(classes.relativize(p).toString().replace('\\','/'),QualityProviderSession.sha(Files.readAllBytes(p)));}
            plan.set("adapterClasses",JSON.valueToTree(pins));byte[] raw=QualityProviderSession.encode(plan);String planPin=QualityProviderSession.sha(raw);
            ((com.fasterxml.jackson.databind.node.ObjectNode)receipt).put("planSha256",planPin);String receiptPin=QualityProviderSession.digest(receipt);
            var clearance=Map.of("planSha256",planPin,"accountAccess","VERIFIED","countBilling","UNKNOWN","pricing","VERIFIED","checkedAtMillis",1000);
            String clearancePin=QualityProviderSession.digest(clearance);
            for(int mode=0;mode<3;mode++){
                Path directory=work.resolve("synthetic-connection-authorization-"+mode);Files.createDirectory(directory);
                QualityProviderSession.write(directory.resolve("execution-plan.json"),plan);QualityProviderSession.write(directory.resolve("clearance.json"),clearance);
                QualityProviderSession.write(directory.resolve("connectivity-report.json"),receipt);
                var approval=new LinkedHashMap<String,Object>();approval.put("decision","APPROVE_SINGLE_RUN");approval.put("planSha256",planPin);
                approval.put("clearanceSha256",clearancePin);approval.put("issuedAtMillis",1400);approval.put("expiresAtMillis",2000);
                approval.put("countBillingRiskAccepted",mode!=1);approval.put("connectivityReportSha256",mode==2?"0".repeat(64):receiptPin);
                QualityProviderSession.write(directory.resolve("approval.json"),approval);
                try{QualityProviderSession.Grant.load(root,directory,planPin,clearancePin,QualityProviderSession.digest(approval),1500);need(mode==0,"POLICY_TEST");}
                catch(QualityProviderSession.Stop e){need(mode!=0&&Set.of("AUTHORIZATION_REQUIRED","SOURCE_OR_PAYLOAD_DRIFT").contains(e.code),"POLICY_TEST");}
            }
        }
        QualityProviderSession.write(work.resolve("connection-policy-result.json"),Map.of("syntheticParserFixtureOnly",true,"keyReads",0,
            "validReceipt",true,"rejectedReceiptMutations",rejected,"unknownGrantValidated",root.equals(QualityProviderSession.WORKING)));
    }
    public static void main(String[] args)throws Exception {
        root=Path.of(".").toAbsolutePath().normalize();
        // The launcher sets cwd to the isolated run; a bounded copied binding carries its checkout.
        JsonNode local=QualityProviderSession.parse(Files.readAllBytes(Path.of("binding.json")));
        root=Path.of(local.path("checkoutRoot").asText()).toAbsolutePath().normalize();work=Path.of(".").toAbsolutePath().normalize();
        binding=local;byte[] fixtureRaw=QualityProviderSession.read(Path.of("fixture.json"),150000);
        need(QualityProviderSession.sha(fixtureRaw).equals(binding.path("fixtureSha256").asText()),"SOURCE_OR_PAYLOAD_DRIFT");fixture=QualityProviderSession.parse(fixtureRaw);
        try {
            if(args.length>0&&(args[0].equals("--claim")||args[0].equals("--crash"))){childMode(args);return;}
            if(args.length>0&&args[0].equals("--provider")){
                need(args.length==4,"AUTHORIZATION_REQUIRED");
                var grant=QualityProviderSession.Grant.load(root,work,args[1],args[2],args[3],System.currentTimeMillis());
                need(local.equals(grant.plan),"SOURCE_OR_PAYLOAD_DRIFT");
                try(var s=QualityProviderSession.provider(grant,work.resolve("provider-journal"),()->System.getenv("OPENAI_API_KEY"));var context=new AnnotationConfigApplicationContext(Config.class)){
                    seed(context);flow(s,context);
                }return;
            }
            need(args.length==0,"INVALID_ARGUMENTS");phase="CONTEXT";
            var reports=new ArrayList<Object>();
            try(var context=new AnnotationConfigApplicationContext(Config.class)){
                seed(context);
                for(String fault:FAULTS){phase=fault;
                    try(var s=QualityProviderSession.dry(root,work.resolve("dry-locks"),work.resolve(fault),binding,fault);var fake=new Fake(fault)){
                        fake.attach(s);flow(s,context);need(fake.error.isEmpty(),"FAKE_FAILURE");
                        reports.add(Map.of("scenario",fault,"journal",fault,"countHttpRequests",fake.countCalls,"generationHttpRequests",fake.generationCalls));
                    }
                }
            }
            phase="POLICY";policyChecks();QualityProviderSession.write(work.resolve("driver-result.json"),Map.of("origin","MOCK_SDK","scenarios",reports,"actualExternalCalls",0));
        }catch(Throwable e){QualityProviderSession.write(work.resolve("failure.json"),Map.of("phase",phase,"exceptionClass",e.getClass().getSimpleName(),
            "failureCode",e instanceof QualityProviderSession.Stop?((QualityProviderSession.Stop)e).code:"UNCLASSIFIED"));throw new IllegalStateException("PROVIDER_DRIVER_FAILED");}
    }
}
