package com.example.recommend.chat.config;

import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import static com.example.recommend.chat.config.ExternalRegistryBindingOffline.*;

/** Candidate orchestration with explicit ports; CLI supplies memory ports only. */
final class ExternalRegistryBoundDriver {
    interface Ports {
        void gate();
        Map<String,?> claim(String path);
        Map<String,?> run(String path);
        Map<String,?> hello();
        void start(Verified binding);
    }
    enum Stage { CONSUMED, PATH, PORTS, GATE, CLAIM, RUN, HELLO, RECHECK, START }
    static final class Stopped extends IllegalStateException {
        final Stage stage;
        Stopped(Stage stage){super("BOUND_DRIVER_"+stage.name());this.stage=stage;}
    }
    private final AtomicBoolean entered=new AtomicBoolean();
    private static Map<String,?> snapshot(Map<String,?> source){
        if(source==null)return null;
        var copy=new HashMap<String,Object>(source);
        if(copy.get("accountIds") instanceof List<?> ids)copy.put("accountIds",Collections.unmodifiableList(new ArrayList<>(ids)));
        return Collections.unmodifiableMap(copy);
    }
    Verified execute(Ports ports){return execute(REGISTRY,RUN,ports);}
    Verified execute(String registry,String runPath,Ports ports){
        if(!entered.compareAndSet(false,true))throw new Stopped(Stage.CONSUMED);
        if(!REGISTRY.equals(registry)||!RUN.equals(runPath))throw new Stopped(Stage.PATH);
        if(ports==null)throw new Stopped(Stage.PORTS);
        Stage stage=Stage.GATE;
        try {
            ports.gate();
            stage=Stage.CLAIM;var claim=snapshot(ports.claim(registry));
            if(claim==null)throw new Stopped(stage);
            stage=Stage.RUN;var run=snapshot(ports.run(runPath));
            if(run==null)throw new Stopped(stage);
            stage=Stage.GATE;ports.gate();
            stage=Stage.HELLO;var hello=snapshot(ports.hello());
            var verified=verify(registry,runPath,claim,run,hello);
            stage=Stage.GATE;ports.gate();
            stage=Stage.RECHECK;
            var currentClaim=snapshot(ports.claim(registry));var currentRun=snapshot(ports.run(runPath));
            verify(registry,runPath,currentClaim,currentRun,hello);
            if(!Objects.equals(claim,currentClaim)||!Objects.equals(run,currentRun))throw new Stopped(Stage.RECHECK);
            stage=Stage.GATE;ports.gate();
            stage=Stage.START;ports.start(verified);
            return verified;
        } catch(Rejected error){throw error;}
          catch(Stopped error){throw error;}
          catch(Throwable ignored){throw new Stopped(stage);}
    }

    enum Fault { NONE, OLD_REGISTRY, BAD_RUN, GATE_FAILURE, MISSING_CLAIM, MISSING_RUN,
        MISSING_HELLO, WRONG_SCOPE, APPROVAL_MISMATCH, OWNER_MISMATCH, LAUNCH_MISMATCH,
        CLAIM_DRIFT, RUN_DRIFT, CONTINUE_FAILURE, HELLO_FAILURE, MALFORMED_BOOL }
    static class MemoryPorts implements Ports {
        final Fault fault;final List<String> trace=new ArrayList<>();int gates,claims,runs,hellos,starts;
        MemoryPorts(Fault fault){this.fault=fault;}
        public void gate(){trace.add("GATE");gates++;if(fault==Fault.GATE_FAILURE)throw new IllegalStateException("CANARY_DO_NOT_EMIT");}
        public Map<String,?> claim(String path){
            trace.add("CLAIM");claims++;if(!REGISTRY.equals(path))throw new AssertionError();
            if(fault==Fault.MISSING_CLAIM)return null;
            var c=new HashMap<String,Object>(Map.of("scope",SCOPE,"state","CONSUMED_NO_RESUME","canonicalRunPath",RUN.substring(0,RUN.lastIndexOf('/')),"launchId","a".repeat(32),"approvalSha256","b".repeat(64),"syntheticOnly",false));
            if(fault==Fault.CLAIM_DRIFT&&claims>1)c.put("approvalSha256","d".repeat(64));return c;
        }
        public Map<String,?> run(String path){
            trace.add("RUN");runs++;if(!RUN.equals(path))throw new AssertionError();
            if(fault==Fault.MISSING_RUN)return null;
            var r=new HashMap<String,Object>(Map.of("scope",SCOPE,"state","CLAIMED_NO_REQUESTS","owner","c".repeat(32),"syntheticOnly",false));
            if(fault==Fault.RUN_DRIFT&&runs>1)r.put("owner","d".repeat(32));return r;
        }
        public Map<String,?> hello(){
            trace.add("HELLO");hellos++;
            if(fault==Fault.HELLO_FAILURE)throw new IllegalStateException("CANARY_DO_NOT_EMIT");
            if(fault==Fault.MISSING_HELLO)return null;
            var h=new HashMap<String,Object>(Map.of("scope",SCOPE,"mode","APPROVED","accountIds",List.of(16L,17L),"syntheticOnly",false,"launchId","a".repeat(32),"approvalSha256","b".repeat(64),"owner","c".repeat(32)));
            switch(fault){
                case WRONG_SCOPE -> h.put("scope","EXTERNAL_RESEARCH_USAGE_V7");
                case APPROVAL_MISMATCH -> h.put("approvalSha256","d".repeat(64));
                case OWNER_MISMATCH -> h.put("owner","d".repeat(32));
                case LAUNCH_MISMATCH -> h.put("launchId","d".repeat(32));
                case MALFORMED_BOOL -> h.put("syntheticOnly",0);
                default -> {}
            }
            return h;
        }
        public void start(Verified binding){trace.add("START");starts++;if(fault==Fault.CONTINUE_FAILURE)throw new IllegalStateException("CANARY_DO_NOT_EMIT");}
    }
    static String report(String status,MemoryPorts p){
        return "{\"status\":\""+status+"\",\"syntheticOnly\":true,\"operationallyApproved\":false,\"actualCalls\":0,\"gateChecks\":"+p.gates+",\"claimReads\":"+p.claims+",\"runReads\":"+p.runs+",\"helloCalls\":"+p.hellos+",\"continuations\":"+p.starts+"}";
    }
    public static void main(String[] args){
        if(!"BINDING_SYNTHETIC_V1".equals(System.getProperty("external.registry.bound.run",""))){
            System.out.println("{\"status\":\"BOUND_DRIVER_DISABLED\",\"actualCalls\":0}");return;
        }
        Fault fault;
        try{if(args.length!=1)throw new IllegalArgumentException();fault=Fault.valueOf(args[0]);}
        catch(Exception ignored){System.out.println("{\"status\":\"BOUND_DRIVER_FAULT\",\"actualCalls\":0}");System.exit(2);return;}
        var ports=new MemoryPorts(fault);
        try{
            new ExternalRegistryBoundDriver().execute(fault==Fault.OLD_REGISTRY?REGISTRY.replace("v6/","v5/"):REGISTRY,
                fault==Fault.BAD_RUN?RUN.replace("v8-","v7-"):RUN,ports);
            System.out.println(report("SYNTHETIC_BINDING_CONTINUATION_REACHED",ports));
        }catch(Rejected error){System.out.println(report(error.getMessage(),ports));System.exit(2);}
         catch(Stopped error){System.out.println(report(error.getMessage(),ports));System.exit(2);}
    }
}
