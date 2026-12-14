import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.config.JwtUtil;
import com.example.recommend.domain.*;
import com.example.recommend.repository.*;
import java.net.*;
import java.net.http.*;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import javax.sql.DataSource;
import org.springframework.context.annotation.*;
import org.springframework.boot.web.server.servlet.context.AnnotationConfigServletWebServerApplicationContext;
import org.springframework.web.context.support.StandardServletEnvironment;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/** Fixed synthetic classification plans through the real JWT/controller/service/JPA path. Never a model score. */
public final class ChatComparisonCapture {
    static final JsonMapper JSON=JsonMapper.builder().build();
    @Configuration(proxyBeanMethods=false) @Import(IsolatedHttpChatSmoke.Config.class)
    static class Config { @Bean @Primary Script comparisonClient(){return new Script();} }
    static class Script implements AiClient {
        JsonNode step; int classifications,selections; ChatPlan plan;
        public ChatResponse reply(List<AiMessage> m){throw new AssertionError();}
        public ChatPlan classify(List<AiMessage> m,TurnBudget b){
            classifications++; b.consume(new ChatResponse.Usage(10,3,13));
            return plan=ClassifierPlan.parseProvider(step.get("plan").toString(),m);
        }
        CatalogRationale reason(CatalogCandidate c,boolean topic){
            String quote=topic?c.overview():c.genres();
            return new CatalogRationale(quote.isBlank()?List.of():List.of(new CatalogRationale.Evidence(
                    topic?CatalogRationale.Field.OVERVIEW:CatalogRationale.Field.GENRES,quote)),"합성 카탈로그 근거를 참고한 해석이에요.");
        }
        public CatalogSelection recommendWithTools(List<AiMessage> m,CatalogTools t,TurnBudget b){
            selections++;var selected=t.candidates().stream().limit(t.presentation().count()).toList();var reasons=new HashMap<Long,CatalogRationale>();
            selected.forEach(c->reasons.put(c.id(),reason(c,t.constraints().stream().anyMatch(x->x.kind()==RecommendationConstraint.Kind.TOPIC))));
            return new CatalogSelection(selected.stream().map(CatalogCandidate::id).toList(),new ChatResponse.Usage(0,0,0),reasons);
        }
        public CatalogRationale justify(String r,String q,CatalogCandidate c,TurnBudget b){return reason(c,false);}
        public Map<Long,CatalogRationale> justifyMany(String r,String q,List<CatalogCandidate> c,TurnBudget b){var out=new HashMap<Long,CatalogRationale>();c.forEach(w->out.put(w.id(),reason(w,false)));return out;}
    }
    static int requests;
    static String activeCase="AUTH";
    static HttpClient http=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).followRedirects(HttpClient.Redirect.NEVER)
            .proxy(new IsolatedHttpChatSmoke.DirectProxy()).build();
    static JsonNode request(String base,String path,String method,String token,Object body,int expected)throws Exception{
        if(++requests>250||!path.startsWith("/api/chat/rooms")||path.contains(".."))throw new AssertionError();
        var builder=HttpRequest.newBuilder(URI.create(base+path)).timeout(Duration.ofSeconds(8));
        if(token!=null)builder.header("Authorization","Bearer "+token);
        if(body!=null)builder.header("Content-Type","application/json");
        builder.method(method,body==null?HttpRequest.BodyPublishers.noBody():HttpRequest.BodyPublishers.ofString(JSON.writeValueAsString(body)));
        var result=http.send(builder.build(),HttpResponse.BodyHandlers.ofInputStream());
        try(var in=result.body()){byte[] data=in.readNBytes(131073);if(result.statusCode()!=expected||data.length>131072)throw new AssertionError("HTTP contract "+activeCase+" status="+result.statusCode()+" expected="+expected);
            return data.length==0||expected>=400?JSON.nullNode():JSON.readTree(data);}
    }
    public static void main(String[] args)throws Exception{
        if(args.length!=2)throw new IllegalArgumentException();
        var corpus=JSON.readTree(Files.readString(Path.of(args[0])));if(corpus.get("cases").size()!=40)throw new AssertionError();
        var cases=new ArrayList<Object>();var catalog=new ArrayList<Object>();
        try(var app=new AnnotationConfigServletWebServerApplicationContext()){
            var env=new StandardServletEnvironment();env.getPropertySources().remove("systemEnvironment");env.getPropertySources().remove("systemProperties");
            app.setEnvironment(env);app.register(Config.class);app.refresh();
            try(var connection=app.getBean(DataSource.class).getConnection()){if(!connection.getMetaData().getURL().startsWith("jdbc:h2:mem:isolated_chat_"))throw new AssertionError();}
            var p=app.getBean(AiProperties.class);p.setRequestsPerMinute(6);p.setGlobalRequestsPerMinute(60);
            var repo=app.getBean(ContentRepository.class);var users=app.getBean(UserRepository.class);var fake=app.getBean(Script.class);
            String[][] data={{"요리의 하루","MOVIE","Comedy","요리를 만드는 친구들의 이야기","85","0"},
                {"긴 코미디","MOVIE","Comedy,Horror","긴 모험 이야기","120","0"},
                {"우주 탐험","MOVIE","Science Fiction","우주를 탐험하는 이야기","80","0"},
                {"짧은 일상","TV","Comedy","이웃들의 하루","0","20"}};
            for(var row:data){var c=repo.saveAndFlush(Content.builder().title(row[0]).type(row[1]).genres(row[2]).overview(row[3])
                    .runtimeMinutes(Integer.parseInt(row[4])==0?null:Integer.parseInt(row[4])).episodeRuntimeMinutes(Integer.parseInt(row[5])==0?null:Integer.parseInt(row[5])).build());
                catalog.add(CatalogCandidate.from(c));}
            if(repo.findById(1L).isEmpty())throw new AssertionError();
            String base="http://127.0.0.1:"+app.getWebServer().getPort();
            request(base,"/api/chat/rooms","POST",null,null,401);
            for(var scenario:corpus.get("cases")){
                String id=scenario.get("id").asString();activeCase=id;var owner=users.saveAndFlush(User.builder().email(id+"@example.invalid").nickname(id).password("synthetic-only").build());
                String token=app.getBean(JwtUtil.class).generateToken(owner.getEmail(),owner.getId(),0);
                var room=request(base,"/api/chat/rooms","POST",token,null,201);String path="/api/chat/rooms/"+room.get("id").asLong()+"/messages";
                var turns=new ArrayList<Object>();
                for(var step:scenario.get("turns")){
                    fake.step=step;int before=fake.classifications;long start=System.nanoTime();
                    var reply=request(base,path,"POST",token,Map.of("message",step.get("question").asString()),200);
                    long elapsed=System.nanoTime()-start;
                    var history=request(base,path,"GET",token,null,200).get("messages");
                    boolean same=history.get(history.size()-1).equals(reply.get("messages").get(1));
                    if(fake.classifications-before!=1||!same)throw new AssertionError("classification/history contract");
                    var item=new LinkedHashMap<String,Object>();item.put("question",step.get("question").asString());item.put("route",fake.plan.requests().get(0).route());
                    item.put("constraints",fake.plan.constraints());item.put("reply",reply);item.put("historyMatches",same);item.put("latencyMs",elapsed/1000000.0);turns.add(item);
                }
                request(base,"/api/chat/rooms/"+room.get("id").asLong(),"DELETE",token,null,204);
                cases.add(Map.of("id",id,"turns",turns));
            }
        }
        Files.writeString(Path.of(args[1]),JSON.writeValueAsString(Map.of("version",1,"origin","H2_FAKE_AI_HTTP",
                "semanticQuality","UNJUDGED","externalCalls",0,"httpRequests",requests,"catalog",catalog,"cases",cases)),StandardOpenOption.CREATE_NEW);
    }
}
