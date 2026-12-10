package com.example.recommend.chat.config;

import java.io.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Closed synthetic lifecycle. No operational reader, property, account or key loader. */
public final class ExternalResearchUsageV9Lifecycle {
    interface Product { void run(String fault) throws Exception; }
    static final class Rejected extends IllegalStateException {
        Rejected(){super("V9_LIFECYCLE_REJECTED");}
    }
    final AtomicBoolean entered=new AtomicBoolean();
    int gates,starts;String stable;
    private static void need(boolean ok){if(!ok)throw new Rejected();}
    private static String line(Reader input)throws IOException {
        var result=new StringBuilder();
        for(int i=0;i<=3072;i++){
            int c=input.read();if(c<0)throw new IOException();
            if(c=='\n'){if(!result.isEmpty()&&result.charAt(result.length()-1)=='\r')result.setLength(result.length()-1);return result.toString();}
            if(c<32&&c!='\r'||c>126)throw new IOException();result.append((char)c);
        }
        throw new IOException();
    }
    private void gate(String phase,Reader input,PrintWriter output)throws IOException {
        gates++;output.println("GATE|"+phase);output.flush();
        String[] f=line(input).split("\\|",-1);
        need(f.length==25 && "PERMIT".equals(f[0]) && phase.equals(f[1]));
        String wire=String.join("|",Arrays.copyOfRange(f,2,22));
        ExternalResearchUsageV9Binding.wire(wire);
        need(f[22].matches("[a-f0-9]{32}") && f[23].matches("[a-f0-9]{64}") && f[24].matches("[a-f0-9]{64}"));
        String current=String.join("|",Arrays.copyOfRange(f,2,25));
        need(stable==null || stable.equals(current));stable=current;
    }
    String execute(String mode,Reader input,PrintWriter output,Product product) {
        need(entered.compareAndSet(false,true));
        try {
            need(Set.of("NORMAL","INCOMPLETE").contains(mode) && input!=null && output!=null && product!=null);
            gate("START",input,output);gate("RUN",input,output);
            starts++;output.println("EVENT|PRODUCT_STARTED");output.flush();
            product.run(mode.equals("NORMAL")?"NONE":"INCOMPLETE");
            gate("FINISH",input,output);
            return mode;
        } catch(Throwable ignored) {
            throw new Rejected();
        }
    }
    static void product(String fault)throws Exception {
        // Reuse the sealed synthetic broker/SDK/loopback/JWT/H2 acceptance helper.
        // This does not invoke the old operational driver main or private loader.
        var type=Class.forName("com.example.recommend.chat.config.ExternalResearchUsageV8ConnectedTest");
        var method=type.getDeclaredMethod("run",String.class,String.class,String.class);method.setAccessible(true);
        method.invoke(type.getDeclaredConstructor().newInstance(),"APPROVED",fault,"A1");
    }
    public static void main(String[] args) {
        if(!"SYNTHETIC_LIFECYCLE_V1".equals(System.getProperty("external.usage.v9.lifecycle"))){
            System.out.println("{\"status\":\"V9_LIFECYCLE_DISABLED\",\"actualCalls\":0}");return;
        }
        if(args.length!=1 || !Set.of("NORMAL","INCOMPLETE").contains(args[0])){
            System.out.println("{\"status\":\"V9_LIFECYCLE_MODE_REJECTED\",\"actualCalls\":0}");System.exit(2);return;
        }
        var driver=new ExternalResearchUsageV9Lifecycle();
        try {
            String result=driver.execute(args[0],new InputStreamReader(System.in,java.nio.charset.StandardCharsets.US_ASCII),
                new PrintWriter(System.out,true),ExternalResearchUsageV9Lifecycle::product);
            System.out.println(report("V9_LIFECYCLE_SYNTHETIC_ACCEPTANCE",result,driver));
        } catch(Throwable ignored) {
            System.out.println(report("V9_LIFECYCLE_REJECTED","STOPPED",driver));System.exit(2);
        }
    }
    static String report(String status,String outcome,ExternalResearchUsageV9Lifecycle driver){
        return "{\"status\":\""+status+"\",\"outcome\":\""+outcome+"\",\"gates\":"+driver.gates+",\"starts\":"+driver.starts+
            ",\"syntheticOnly\":true,\"operationallyApproved\":false,\"actualCalls\":0}";
    }
}
