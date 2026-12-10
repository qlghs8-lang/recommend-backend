import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.service.*;
import com.example.recommend.domain.Content;
import com.example.recommend.domain.User;
import com.example.recommend.repository.ContentRepository;
import com.example.recommend.repository.UserRepository;
import jakarta.persistence.EntityManager;
import jakarta.persistence.EntityManagerFactory;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.sql.DataSource;
import org.springframework.context.annotation.*;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.orm.jpa.*;
import org.springframework.orm.jpa.vendor.HibernateJpaVendorAdapter;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.annotation.EnableTransactionManagement;
import org.springframework.transaction.support.TransactionSynchronizationManager;

/** Explicit test context only: no Boot app, property file, HTTP server or SDK. */
public final class IsolatedChatSmoke {
    private static final String URL = "jdbc:h2:mem:isolated_chat_" + UUID.randomUUID().toString().replace("-", "")
        + ";DB_CLOSE_DELAY=-1;DB_CLOSE_ON_EXIT=FALSE";
    private static String stage = "CONTEXT";

    @Configuration(proxyBeanMethods = false)
    @EnableTransactionManagement
    @EnableJpaRepositories(basePackages = {"com.example.recommend.repository", "com.example.recommend.chat.repository"})
    @Import({ChatHistoryStore.class, ConversationService.class, ChatRouter.class, CatalogDetails.class,
        CatalogRecommendations.class, CatalogRetriever.class, CatalogToolService.class,
        ChatInteractionReader.class, ChatRequestLimiter.class})
    static class Config {
        @Bean DataSource dataSource() {
            var d = new DriverManagerDataSource();d.setDriverClassName("org.h2.Driver");
            d.setUrl(URL);d.setUsername("sa");d.setPassword("");return d;
        }
        @Bean LocalContainerEntityManagerFactoryBean entityManagerFactory(DataSource dataSource) {
            var f = new LocalContainerEntityManagerFactoryBean();f.setDataSource(dataSource);
            f.setPackagesToScan("com.example.recommend.domain", "com.example.recommend.chat.domain");
            f.setPersistenceUnitName("isolated-chat-only");f.setJpaVendorAdapter(new HibernateJpaVendorAdapter());
            f.setJpaPropertyMap(Map.of("hibernate.hbm2ddl.auto", "create-drop", "hibernate.dialect", "org.hibernate.dialect.H2Dialect",
                "hibernate.show_sql", "false", "hibernate.archive.autodetection", "none"));return f;
        }
        @Bean @Primary EntityManager entityManager(EntityManagerFactory factory) { return SharedEntityManagerCreator.createSharedEntityManager(factory); }
        @Bean PlatformTransactionManager transactionManager(EntityManagerFactory factory) { return new JpaTransactionManager(factory); }
        @Bean AiProperties properties() {
            var p = new AiProperties();p.setEnabled(true);p.setRequestsPerMinute(60);p.setGlobalRequestsPerMinute(600);return p;
        }
        @Bean ScriptedAi client() { return new ScriptedAi(); }
    }

    static final class ScriptedAi implements AiClient {
        int classifications, recommendations, lastContext;
        long content;
        String mode = "RECOMMEND";
        public ChatResponse reply(List<AiMessage> context) { throw new AssertionError(); }
        public ChatPlan classify(List<AiMessage> context, TurnBudget budget) {
            check(!TransactionSynchronizationManager.isActualTransactionActive());classifications++;lastContext=context.size();
            if (mode.equals("ERROR")) throw ChatException.unavailable();
            budget.consume(new ChatResponse.Usage(10,3,13));
            return ChatPlan.single(mode.equals("DETAIL")
                ? new ChatIntent(ChatIntent.Route.DETAIL,ChatIntent.Media.ANY,null,content,null)
                : new ChatIntent(ChatIntent.Route.RECOMMEND,ChatIntent.Media.ANY));
        }
        public CatalogSelection recommendWithTools(List<AiMessage> context, CatalogTools tools, TurnBudget budget) {
            check(!TransactionSynchronizationManager.isActualTransactionActive());recommendations++;
            check(tools.candidates().stream().anyMatch(c -> c.id()==content));
            check(tools.execute("get_content","{\"contentId\":"+content+"}").contains("우주 탐험"));
            long chosen=mode.equals("FABRICATE")?Long.MAX_VALUE:content;
            return new CatalogSelection(List.of(chosen),new ChatResponse.Usage(0,0,0),
                Map.of(chosen,new CatalogRationale(List.of(),"근거가 부족해요.")));
        }
    }
    private static void check(boolean value) { if (!value) throw new AssertionError(); }
    private static void rejected(int status, Runnable operation) {
        try { operation.run();throw new AssertionError(); } catch (ChatException error) { check(error.status()==status); }
    }

    private static void exercise(Path output) throws Exception {
        try (var context=new AnnotationConfigApplicationContext(Config.class)) {
            check(context.getBeansOfType(AiClient.class).size()==1);
            try (var connection=context.getBean(DataSource.class).getConnection()) {
                check(connection.getMetaData().getURL().startsWith("jdbc:h2:mem:isolated_chat_"));
            }
            var users=context.getBean(UserRepository.class);var contents=context.getBean(ContentRepository.class);
            var history=context.getBean(ChatHistoryStore.class);var service=context.getBean(ConversationService.class);
            var client=context.getBean(ScriptedAi.class);
            stage="SEED";
            long owner=users.saveAndFlush(User.builder().email("owner@example.invalid").nickname("owner").password("fixture-only").build()).getId();
            long other=users.saveAndFlush(User.builder().email("other@example.invalid").nickname("other").password("fixture-only").build()).getId();
            client.content=contents.saveAndFlush(Content.builder().title("우주 탐험").type("MOVIE").genres("Science Fiction")
                .overview("우주를 탐험하는 공개 합성 이야기").build()).getId();
            long room=history.create(owner).id();
            stage="OWNERSHIP";
            rejected(404,()->history.history(other,room,null));rejected(404,()->service.reply(other,room,"SF 영화 추천해줘"));
            rejected(404,()->history.delete(other,room));check(client.classifications==0);
            stage="RECOMMEND";
            var turn=service.reply(owner,room,"SF 영화 추천해줘");check(turn.catalogGrounded());
            check(turn.messages().size()==2 && turn.messages().get(1).text().contains("우주 탐험"));
            check(turn.messages().get(1).contents().get(0).id()==client.content);
            check(history.history(owner,room,null).messages().equals(turn.messages()));
            stage="FOLLOWUP";
            service.reply(owner,room,"다른 SF 영화 추천해줘");check(client.lastContext==3);
            check(history.history(owner,room,null).messages().size()==4);
            stage="DETAIL";client.mode="DETAIL";int previous=client.recommendations;
            var detail=service.reply(owner,room,"ID "+client.content+" 줄거리");
            check(detail.catalogGrounded() && detail.messages().get(1).text().contains("공개 합성 이야기"));
            check(client.recommendations==previous && history.history(owner,room,null).messages().size()==6);
            stage="INVALID_ID";client.mode="FABRICATE";
            rejected(502,()->service.reply(owner,room,"SF 영화 추천해줘"));check(history.history(owner,room,null).messages().size()==6);
            stage="PROVIDER_ERROR";client.mode="ERROR";
            rejected(503,()->service.reply(owner,room,"SF 영화 추천해줘"));check(history.history(owner,room,null).messages().size()==6);
            stage="DELETE";history.delete(owner,room);rejected(404,()->history.history(owner,room,null));
            check(users.count()==2 && contents.count()==1);
        }
        stage="RESULT";
        Files.writeString(output,"{\"schemaVersion\":1,\"status\":\"ISOLATED_CHAT_H2_FAKE_AI_ONLY\",\"checks\":7,"
            +"\"ownership\":true,\"grounding\":true,\"persistence\":true,\"followup\":true,\"detail\":true,"
            +"\"fabricatedIdRejected\":true,\"providerFailureAtomic\":true,\"delete\":true,"
            +"\"providerOutsideTransaction\":true,\"serverStarted\":false,\"externalCalls\":0}",
            StandardCharsets.UTF_8,StandardOpenOption.CREATE_NEW);
    }
    public static void main(String[] args) throws Exception {
        if (args.length!=1) throw new IllegalArgumentException();
        try { exercise(Path.of(args[0])); }
        catch (Throwable error) {
            // Stage/type only; never serialize exception messages, SQL or conversations.
            var types=new ArrayList<String>();Throwable current=error;
            while(current!=null && types.size()<8) { types.add(current.getClass().getSimpleName());current=current.getCause(); }
            Files.writeString(Path.of("failure.txt"),stage+"\n"+String.join("\n",types),StandardCharsets.UTF_8,StandardOpenOption.CREATE_NEW);
            System.exit(2);
        }
    }
}
