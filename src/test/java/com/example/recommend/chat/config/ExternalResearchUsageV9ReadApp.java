package com.example.recommend.chat.config;

import com.example.recommend.RecommendApplication;
import com.example.recommend.repository.UserRepository;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.beans.factory.config.BeanPostProcessor;
import org.springframework.core.env.*;
import org.springframework.jdbc.datasource.AbstractDataSource;
import org.springframework.web.context.support.StandardServletEnvironment;
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import javax.sql.DataSource;
import java.io.*;
import java.lang.reflect.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.sql.*;
import java.time.*;
import java.util.*;

/** Inert CLI unless selected explicitly. Configuration arrives on stdin only. */
public final class ExternalResearchUsageV9ReadApp {
    static final String PROPERTY="external.research.usage.v9.read.app";
    static final String SCOPE="EXTERNAL_RESEARCH_USAGE_V9_READONLY_V1";
    static final String SLOT="target/external-research-usage-v9-read-bootstrap-v1";
    static final Set<String> SETTINGS=Set.of("SPRING_DATASOURCE_URL","SPRING_DATASOURCE_USERNAME","SPRING_DATASOURCE_PASSWORD",
        "APP_TMDB_READACCESSTOKEN","JWT_SECRET","INTEGRATION_V2_OWNER_EMAIL","INTEGRATION_V2_OWNER_PASSWORD","INTEGRATION_V2_OTHER_EMAIL","INTEGRATION_V2_OTHER_PASSWORD");
    static final tools.jackson.databind.json.JsonMapper JSON=tools.jackson.databind.json.JsonMapper.builder().enable(tools.jackson.core.StreamReadFeature.STRICT_DUPLICATE_DETECTION).build();
    static void need(boolean ok){if(!ok)throw new IllegalArgumentException("V9_READ_APP_REJECTED");}
    static void keys(tools.jackson.databind.JsonNode n,Set<String> expected){
        need(n!=null&&n.isObject());var keys=new HashSet<String>();n.properties().forEach(e->keys.add(e.getKey()));need(keys.equals(expected));
    }
    static String line(Reader in)throws Exception{
        var b=new StringBuilder();for(int n=0;n<65536;n++){
            int c=in.read();need(c>=0);if(c=='\n')return b.toString();need(c>=32&&c<=126);b.append((char)c);
        }throw new IllegalArgumentException("V9_READ_APP_REJECTED");
    }
    static String sha(String value)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8)));}
    static final class Access {
        final tools.jackson.databind.JsonNode input;final boolean synthetic;final Instant start,end;final Map<String,String> settings=new HashMap<>();final Path root;
        Access(tools.jackson.databind.JsonNode n,boolean fixture)throws Exception{
            keys(n,Set.of("scope","owner","claimSha256","nonce","syntheticOnly","approvedAt","expiresAt","root","settings"));
            need(SCOPE.equals(n.path("scope").asString())&&n.path("syntheticOnly").isBoolean()&&n.path("syntheticOnly").asBoolean()==fixture);
            for(String field:List.of("owner","claimSha256","nonce","approvedAt","expiresAt","root"))need(n.path(field).isString());
            need(n.path("owner").asString().matches("[a-f0-9]{32}"));
            for(String f:List.of("claimSha256","nonce"))need(n.path(f).asString().matches("[a-f0-9]{64}"));
            synthetic=fixture;input=n;start=Instant.parse(n.path("approvedAt").asString());end=Instant.parse(n.path("expiresAt").asString());
            need(start.isBefore(end)&&Duration.between(start,end).getSeconds()<=1800);
            root=Path.of(n.path("root").asString());Path cwd=Path.of("").toAbsolutePath().normalize();
            need(root.isAbsolute()&&root.equals(root.normalize())&&root.equals(root.toRealPath()));
            if(fixture){
                need(root.getParent().equals(cwd.resolve("target/external-research-usage-v9-contract-offline"))&&root.getFileName().toString().matches("[a-f0-9]{32}"));
                keys(JSON.readTree(Files.readString(root.resolve("semantic-fixture.json"))),Set.of("syntheticOnly","purpose"));
                var marker=JSON.readTree(Files.readString(root.resolve("semantic-fixture.json")));
                need(marker.path("syntheticOnly").isBoolean()&&marker.path("syntheticOnly").asBoolean()&&"V9_SEMANTIC_CONSUMPTION_ONLY".equals(marker.path("purpose").asString()));
            }else need(cwd.equals(Path.of("C:/Users/jaehyeon/recommend-backend"))&&root.equals(cwd));
            for(Path p=root;p!=null;p=p.getParent())need(!Files.isSymbolicLink(p)&&p.equals(p.toRealPath()));
            keys(n.path("settings"),SETTINGS);
            for(String key:SETTINGS){var v=n.path("settings").path(key);need(v.isString());String s=v.asString();need(!s.isBlank()&&s.length()<=8192&&!s.contains("\n")&&!s.contains("\r")&&!s.contains("\0"));settings.put(key,s);}
            need(settings.get("SPRING_DATASOURCE_URL").split("\\?",2)[0].equals("jdbc:mysql://localhost:3306/myproject"));
            need(settings.get("JWT_SECRET").getBytes(StandardCharsets.UTF_8).length>=32);
            need(!settings.get("INTEGRATION_V2_OWNER_EMAIL").equals(settings.get("INTEGRATION_V2_OTHER_EMAIL")));check();
        }
        void check(){Instant current=synthetic?start:Instant.now();need(!current.isBefore(start)&&current.isBefore(end));}
        Map<String,Object> ready(int port)throws Exception{
            check();return Map.of("scope",SCOPE,"status","V9_READ_APP_READY","owner",input.path("owner").asString(),
                "claimSha256",input.path("claimSha256").asString(),"nonceSha256",sha(input.path("nonce").asString()),
                "syntheticOnly",synthetic,"readOnly",true,"accountIds",List.of(16,17),"port",port);
        }
    }
    static void sql(String value)throws SQLException{
        if(value==null||value.length()>32768||!value.stripLeading().toLowerCase(Locale.ROOT).startsWith("select ")
            ||value.contains(";")||value.contains("/*")||value.contains("--")||value.contains("#")
            ||value.toLowerCase(Locale.ROOT).matches("(?s).*\\b(for\\s+update|into|outfile|dumpfile|sleep|benchmark|load_file|get_lock|release_lock)\\b.*"))throw new SQLException("V9_READ_SQL_REJECTED");
    }
    static Object guard(Object target,Class<?> api,Access access){
        return Proxy.newProxyInstance(ExternalResearchUsageV9ReadApp.class.getClassLoader(),new Class<?>[]{api},(proxy,m,args)->{
            String name=m.getName();if(!Set.of("close","abort","cancel","isClosed").contains(name))access.check();
            if(name.equals("unwrap"))throw new SQLException("V9_READ_SQL_REJECTED");
            if(name.equals("isWrapperFor"))return false;
            if(name.equals("prepareCall")||name.equals("addBatch")||name.contains("Batch")||name.startsWith("executeUpdate")||name.startsWith("executeLargeUpdate")
                ||target instanceof ResultSet&&(name.startsWith("update")||Set.of("insertRow","deleteRow","moveToInsertRow").contains(name))
                ||name.equals("setReadOnly")&&Boolean.FALSE.equals(args[0])||Set.of("setCatalog","setSchema").contains(name))throw new SQLException("V9_READ_SQL_REJECTED");
            if(args!=null&&args.length>0&&args[0] instanceof String value&&(name.startsWith("prepare")||name.startsWith("execute")))sql(value);
            Object value;try{value=m.invoke(target,args);}catch(InvocationTargetException e){throw e.getCause();}
            if(value instanceof Connection c)return guard(c,Connection.class,access);
            if(value instanceof PreparedStatement s)return guard(s,PreparedStatement.class,access);
            if(value instanceof Statement s)return guard(s,Statement.class,access);
            if(value instanceof ResultSet s)return guard(s,ResultSet.class,access);
            if(value instanceof DatabaseMetaData d)return guard(d,DatabaseMetaData.class,access);
            return value;
        });
    }
    static final class ReadDataSource extends AbstractDataSource implements AutoCloseable {
        final DataSource source;final Access access;ReadDataSource(DataSource source,Access access){this.source=source;this.access=access;}
        public Connection getConnection()throws SQLException{access.check();var c=source.getConnection();c.setReadOnly(true);return (Connection)guard(c,Connection.class,access);}
        public Connection getConnection(String u,String p)throws SQLException{throw new SQLException("V9_READ_SQL_REJECTED");}
        public <T>T unwrap(Class<T> type)throws SQLException{throw new SQLException("V9_READ_SQL_REJECTED");}
        public boolean isWrapperFor(Class<?> type){return false;}
        public void close()throws Exception{if(source instanceof AutoCloseable c)c.close();}
    }
    @TestConfiguration(proxyBeanMethods=false) static class Guards {
        @Bean static BeanPostProcessor readOnlyDataSource(Access access){return new BeanPostProcessor(){public Object postProcessAfterInitialization(Object bean,String name){return bean instanceof DataSource d&&!(bean instanceof ReadDataSource)?new ReadDataSource(d,access):bean;}};}
        @Bean FilterRegistrationBean<Filter> fixedReadRoutes(Access access){
            Filter filter=(request,response,chain)->{var req=(HttpServletRequest)request;var res=(HttpServletResponse)response;
                access.check();boolean allowed=req.getQueryString()==null&&(req.getMethod().equals("POST")&&req.getRequestURI().equals("/login")||req.getMethod().equals("GET")&&req.getRequestURI().equals("/api/chat/rooms/0/messages"));
                if(!allowed){res.setStatus(403);return;}chain.doFilter(request,response);};
            var registration=new FilterRegistrationBean<>(filter);registration.setOrder(Integer.MIN_VALUE);registration.setDispatcherTypes(DispatcherType.REQUEST);return registration;
        }
    }
    static String seed(Access a)throws Exception{
        need(a.synthetic);String url="jdbc:h2:mem:v9read_"+a.input.path("nonce").asString()+";DB_CLOSE_DELAY=-1";
        try(var c=DriverManager.getConnection(url,"sa","");var s=c.createStatement()){
            s.execute("create table users(id bigint primary key,email varchar(255),password varchar(255),nickname varchar(255),token_version bigint not null,real_name varchar(255),birth_date date,gender varchar(1),phone varchar(255),phone_verified boolean,verified_phone varchar(255),created_at timestamp,profile_image_url varchar(255),phone_verify_code varchar(6),phone_verify_expire_at timestamp,preferred_genres varchar(500),onboarding_done boolean,role varchar(20))");
            s.execute("create table chat_rooms(id bigint primary key,user_id bigint,title varchar(80),created_at timestamp,updated_at timestamp,message_count int)");
            var encoder=new org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder();
            for(String prefix:List.of("OWNER","OTHER"))try(var p=c.prepareStatement("insert into users(id,email,password,nickname,token_version,phone_verified,onboarding_done,role) values(?,?,?,?,0,false,true,'USER')")){
                p.setLong(1,prefix.equals("OWNER")?16:17);p.setString(2,a.settings.get("INTEGRATION_V2_"+prefix+"_EMAIL"));p.setString(3,encoder.encode(a.settings.get("INTEGRATION_V2_"+prefix+"_PASSWORD")));p.setString(4,"synthetic-"+prefix);p.executeUpdate();
            }
        }return url;
    }
    static org.springframework.context.ConfigurableApplicationContext start(Access a)throws Exception{
        a.check();String url=a.synthetic?seed(a):a.settings.get("SPRING_DATASOURCE_URL");
        var v=new LinkedHashMap<String,Object>();v.put("spring.config.location","optional:classpath:/v9-read-no-config/");
        v.put("spring.datasource.url",url);v.put("spring.datasource.username",a.synthetic?"sa":a.settings.get("SPRING_DATASOURCE_USERNAME"));v.put("spring.datasource.password",a.synthetic?"":a.settings.get("SPRING_DATASOURCE_PASSWORD"));
        v.put("spring.datasource.driver-class-name",a.synthetic?"org.h2.Driver":"com.mysql.cj.jdbc.Driver");v.put("spring.datasource.hikari.read-only","true");
        v.put("spring.jpa.database-platform",a.synthetic?"org.hibernate.dialect.H2Dialect":"org.hibernate.dialect.MySQLDialect");v.put("spring.jpa.properties.hibernate.boot.allow_jdbc_metadata_access","false");
        v.put("spring.jpa.hibernate.ddl-auto","none");v.put("spring.sql.init.mode","never");v.put("spring.jpa.show-sql","false");v.put("spring.jpa.open-in-view","true");
        v.put("server.address","127.0.0.1");v.put("server.port","0");v.put("spring.main.banner-mode","off");v.put("logging.level.root","OFF");
        v.put("app.ai.enabled","false");v.put("app.ai.web-search-enabled","false");v.put("app.tmdb.enabled","false");v.put("app.phone.store","memory");
        v.put("app.upload-dir",a.root.resolve(SLOT+"/uploads").toString());v.put("spring.security.user.password","synthetic-unused-security-password");v.put("JWT_SECRET",a.settings.get("JWT_SECRET"));
        var env=new StandardServletEnvironment();env.getPropertySources().remove("systemEnvironment");env.getPropertySources().remove("systemProperties");env.getPropertySources().addFirst(new MapPropertySource("v9ReadMemory",v));
        var app=new SpringApplicationBuilder(RecommendApplication.class,Guards.class).environment(env).initializers(c->c.getBeanFactory().registerSingleton("v9ReadAccess",a)).run();
        try{var users=app.getBean(UserRepository.class);for(String prefix:List.of("OWNER","OTHER"))need(users.findByEmail(a.settings.get("INTEGRATION_V2_"+prefix+"_EMAIL")).orElseThrow().getId()==(prefix.equals("OWNER")?16L:17L));return app;}
        catch(Exception e){app.close();throw e;}
    }
    public static void main(String[] args)throws Exception{
        String mode=System.getProperty(PROPERTY,"");if(!Set.of("APPROVED_V1","SYNTHETIC_V1").contains(mode)){System.out.println("{\"status\":\"V9_READ_APP_DISABLED\"}");return;}
        PrintStream protocol=System.out;System.setOut(new PrintStream(OutputStream.nullOutputStream()));System.setErr(new PrintStream(OutputStream.nullOutputStream()));
        try{var input=new InputStreamReader(System.in,StandardCharsets.US_ASCII);var access=new Access(JSON.readTree(line(input)),mode.equals("SYNTHETIC_V1"));
            try(var app=start(access)){protocol.println(JSON.writeValueAsString(access.ready(app.getEnvironment().getRequiredProperty("local.server.port",Integer.class))));protocol.flush();need(line(input).equals("STOP"));}
        }catch(Throwable e){protocol.println("{\"status\":\"V9_READ_APP_STOPPED\"}");protocol.flush();System.exit(2);}
    }
}
