package com.example.recommend.chat.config;

import java.io.*;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import tools.jackson.databind.JsonNode;

/** Test-only product entry. No operational mode, private loader or real database. */
public final class ExternalResearchUsageV9Product {
    static String phase="INPUT";
    static final Set<String> CASES=Set.of("NORMAL","INCOMPLETE","TAMPER_RECEIPT");
    static final String DISABLED="{\"status\":\"V9_PRODUCT_DISABLED\",\"actualCalls\":0}";
    static void need(boolean ok){if(!ok)throw new IllegalArgumentException("V9_PRODUCT_REJECTED");}
    static void permit(String value){
        need(value!=null && value.length()<=3072);
        String[] f=value.split("\\|",-1);
        need(f.length==25 && "PERMIT".equals(f[0]) && "RUN".equals(f[1]));
        ExternalResearchUsageV9Binding.wire(String.join("|",Arrays.copyOfRange(f,2,22)));
        need(f[22].matches("[a-f0-9]{32}") && f[23].matches("[a-f0-9]{64}") && f[24].matches("[a-f0-9]{64}"));
    }
    static void bootstrap(JsonNode value)throws Exception{
        var fields=new HashSet<String>();value.properties().forEach(e->fields.add(e.getKey()));
        need(value.isObject() && fields.equals(Set.of("uri","credential","outputDirectory","permit","case")));
        for(String key:fields)need(value.path(key).isString());
        need(CASES.contains(value.path("case").asString()));permit(value.path("permit").asString());
        need(value.path("credential").asString().matches("[a-f0-9]{64}"));
        URI uri=URI.create(value.path("uri").asString());
        need("http".equals(uri.getScheme()) && "127.0.0.1".equals(uri.getHost()) && uri.getPort()>0 && uri.getPort()<=65535
            && uri.getRawPath().isEmpty() && uri.getRawUserInfo()==null && uri.getRawQuery()==null && uri.getRawFragment()==null);
        Path folder=Path.of(value.path("outputDirectory").asString());
        Path base=Path.of("").toAbsolutePath().resolve("target/external-usage-session-offline-v1");
        need(folder.isAbsolute() && folder.equals(folder.normalize()) && base.equals(folder.getParent())
            && folder.getFileName().toString().matches("[a-f0-9]{32}"));
        need(folder.toRealPath().equals(folder));
        for(Path p=folder;p!=null;p=p.getParent())need(!Files.isSymbolicLink(p) && p.toRealPath().equals(p));
    }
    static String line(Reader input)throws IOException{
        var text=new StringBuilder();
        for(int i=0;i<8192;i++){
            int c=input.read();if(c=='\n')return text.toString();
            if(c=='\r'){
                if(input.read()=='\n')return text.toString();
                throw new IOException("V9_PRODUCT_REJECTED");
            }
            if(c<32 || c>126)throw new IOException("V9_PRODUCT_REJECTED");text.append((char)c);
        }
        throw new IOException("V9_PRODUCT_REJECTED");
    }
    static Map<String,Object> run(JsonNode value)throws Exception{
        phase="BOOTSTRAP";
        bootstrap(value);
        String mode=value.path("case").asString();Path out=Path.of(value.path("outputDirectory").asString());
        // Exact frozen harness, always offline=true. Its only provider is this loopback broker.
        phase="LEGACY_HELLO";
        var bridge=new ExternalResearchUsageV8ConnectedCheck.Bridge(value.path("uri").asString(),value.path("credential").asString(),"OFFLINE");
        phase="V9_BINDING";
        var binding=bridge.post("/v9-binding",Map.of());
        need(binding.path("syntheticOnly").isBoolean() && binding.path("syntheticOnly").asBoolean()
            && binding.path("liveReady").isBoolean() && !binding.path("liveReady").asBoolean()
            && "EXTERNAL_RESEARCH_USAGE_V9".equals(binding.path("scope").asString())
            && value.path("permit").equals(binding.path("permit")));
        boolean failed=false;
        phase="PRODUCT";
        try{ExternalResearchUsageV8ConnectedCheck.run(bridge,out);}catch(Throwable ignored){failed=true;}
        need(failed!=mode.equals("NORMAL"));
        phase="STORAGE";
        var json=ExternalResearchUsageV8ConnectedCheck.JSON;
        var storage=json.readTree(Files.readString(out.resolve("java-observed-storage.json")));
        need(storage.path("syntheticOnly").asBoolean() && storage.path("roomsCreated").asInt()==4
            && storage.path("messageCount").asInt()==(mode.equals("NORMAL")?22:0));
        if(!mode.equals("NORMAL")){
            byte[] before=Files.readAllBytes(out.resolve("journal.jsonl"));
            boolean blocked=false;try{bridge.post("/counts",Map.of());}catch(Exception ignored){blocked=true;}
            need(blocked && Arrays.equals(before,Files.readAllBytes(out.resolve("journal.jsonl"))));
            need(!Files.exists(out.resolve("A1-saved.json")));
        }
        return Map.of("status","PASS_V9_PRODUCT_SYNTHETIC","case",mode,"rooms",4,
            "messages",mode.equals("NORMAL")?22:0,"ownershipChecked",mode.equals("NORMAL"),"actualCalls",0);
    }
    public static void main(String[] args){
        if(!"SYNTHETIC_V1".equals(System.getProperty("external.usage.v9.product"))){System.out.println(DISABLED);return;}
        try{
            need(args.length==0);
            var value=ExternalResearchUsageV8ConnectedCheck.JSON.readTree(line(new InputStreamReader(System.in,StandardCharsets.US_ASCII)));
            System.out.println(ExternalResearchUsageV8ConnectedCheck.JSON.writeValueAsString(run(value)));
        }catch(Throwable ignored){
            System.out.println("{\"status\":\"V9_PRODUCT_REJECTED\",\"phase\":\""+phase+"\",\"actualCalls\":0}");System.exit(2);
        }
    }
}
