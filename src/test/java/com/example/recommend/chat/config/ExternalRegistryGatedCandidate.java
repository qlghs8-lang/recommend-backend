package com.example.recommend.chat.config;

import java.io.*;
import java.util.*;
import static com.example.recommend.chat.config.ExternalRegistryBindingOffline.*;
import static com.example.recommend.chat.config.ExternalRegistryBoundDriver.*;

/** Stdio-only synthetic gate adapter; no operational file/config/transport reader. */
final class ExternalRegistryGatedCandidate {
    record Receipt(String approval,String launch,String owner,String parent,String preparation) {}
    static final class StdioPorts extends MemoryPorts {
        final Reader input;final PrintWriter output;final Runnable continuation;Receipt receipt;
        StdioPorts(Reader input,PrintWriter output,Runnable continuation){super(Fault.NONE);this.input=input;this.output=output;this.continuation=continuation;}
        private String boundedLine()throws IOException{
            var line=new StringBuilder();
            for(int i=0;i<=512;i++){
                int c=input.read();if(c<0)throw new IOException();
                if(c=='\n'){if(!line.isEmpty()&&line.charAt(line.length()-1)=='\r')line.setLength(line.length()-1);return line.toString();}
                if(c<32&&c!='\r'||c>126)throw new IOException();line.append((char)c);
            }
            throw new IOException();
        }
        @Override public void gate(){
            super.gate();output.println("GATE|"+gates);output.flush();
            try{
                String[] parts=boundedLine().split("\\|",-1);
                if(parts.length!=7||!parts[0].equals("ALLOW")||!parts[1].equals(Integer.toString(gates)))throw new IOException();
                for(int i=2;i<7;i++)if(!parts[i].matches("[a-f0-9]{"+(i==3||i==4?32:64)+"}"))throw new IOException();
                var current=new Receipt(parts[2],parts[3],parts[4],parts[5],parts[6]);
                if(receipt!=null&&!receipt.equals(current))throw new IOException();receipt=current;
            }catch(IOException ignored){throw new IllegalStateException("SYNTHETIC_GATE_DENIED");}
        }
        @Override public Map<String,?> claim(String path){var c=new HashMap<String,Object>(super.claim(path));c.put("launchId",receipt.launch());c.put("approvalSha256",receipt.approval());return c;}
        @Override public Map<String,?> run(String path){var r=new HashMap<String,Object>(super.run(path));r.put("owner",receipt.owner());return r;}
        @Override public Map<String,?> hello(){var h=new HashMap<String,Object>(super.hello());h.put("launchId",receipt.launch());h.put("approvalSha256",receipt.approval());h.put("owner",receipt.owner());return h;}
        @Override public void start(Verified binding){super.start(binding);continuation.run();}
    }
    static void product(String fault){
        try{
            var type=Class.forName("com.example.recommend.chat.config.ExternalResearchUsageV8ConnectedTest");
            var method=type.getDeclaredMethod("run",String.class,String.class,String.class);method.setAccessible(true);
            method.invoke(type.getDeclaredConstructor().newInstance(),"APPROVED",fault,"A1");
        }catch(ReflectiveOperationException ignored){throw new IllegalStateException("SYNTHETIC_FULL_GATE_PRODUCT_FAILED");}
    }
    public static void main(String[] args){
        if(!"FULL_GATE_SYNTHETIC_V1".equals(System.getProperty("external.registry.gated.run",""))){System.out.println("{\"status\":\"FULL_GATE_OFFLINE_DISABLED\",\"actualCalls\":0}");return;}
        if(args.length!=1||!Set.of("NONE","PRODUCT_NONE","PRODUCT_INCOMPLETE").contains(args[0])){System.out.println("{\"status\":\"FULL_GATE_MODE_REJECTED\",\"actualCalls\":0}");System.exit(2);return;}
        var ports=new StdioPorts(new InputStreamReader(System.in,java.nio.charset.StandardCharsets.US_ASCII),new PrintWriter(System.out,true),()->{if(!args[0].equals("NONE"))product(args[0].equals("PRODUCT_NONE")?"NONE":"INCOMPLETE");});
        try{new ExternalRegistryBoundDriver().execute(ports);System.out.println(report("FULL_GATE_SYNTHETIC_CONTINUATION_REACHED",ports));}
        catch(Rejected error){System.out.println(report(error.getMessage(),ports));System.exit(2);}
        catch(Stopped error){System.out.println(report(error.getMessage(),ports));System.exit(2);}
    }
}
