package com.example.recommend.chat.config;

import java.util.List;
import java.util.Map;
import java.util.Set;

/** Pure projected V8 binding contract. No file, process, network, claim or runner dependency. */
final class ExternalRegistryBindingOffline {
    static final String SCOPE="EXTERNAL_RESEARCH_USAGE_V8";
    static final String REGISTRY="target/external-integration-paid-registry-v6/successor.lock";
    static final String RUN="target/external-research-usage-v8-approved-v1/run.lock";
    enum Code { PATH, CLAIM_SHAPE, RUN_SHAPE, HELLO_SHAPE, CLAIM_STATE, RUN_STATE,
        MODE, SYNTHETIC, ACCOUNTS, FORMAT, SCOPE, LAUNCH, APPROVAL, OWNER }
    static final class Rejected extends IllegalArgumentException {
        final Code code;
        Rejected(Code code){super("REGISTRY_BINDING_"+code.name());this.code=code;}
    }
    record Verified(String launchId,String approvalSha256,String owner) {}
    private ExternalRegistryBindingOffline() {}
    private static void need(boolean ok,Code code){if(!ok)throw new Rejected(code);}
    private static void shape(Map<String,?> value,Set<String> keys,Code code){
        need(value!=null && value.keySet().equals(keys),code);
    }
    private static String hex(Object value,int length){
        need(value instanceof String && ((String)value).matches("[a-f0-9]{"+length+"}"),Code.FORMAT);
        return (String)value;
    }
    static Verified verify(String selectedRegistry,String selectedRun,Map<String,?> claim,
            Map<String,?> run,Map<String,?> hello){
        // Order is explicit: fail before inspecting attacker-controlled field values on a path mismatch.
        need(REGISTRY.equals(selectedRegistry) && RUN.equals(selectedRun),Code.PATH);
        shape(claim,Set.of("scope","state","canonicalRunPath","launchId","approvalSha256","syntheticOnly"),Code.CLAIM_SHAPE);
        shape(run,Set.of("scope","state","owner","syntheticOnly"),Code.RUN_SHAPE);
        shape(hello,Set.of("scope","mode","accountIds","syntheticOnly","launchId","approvalSha256","owner"),Code.HELLO_SHAPE);
        need("CONSUMED_NO_RESUME".equals(claim.get("state")) && RUN.substring(0,RUN.lastIndexOf('/')).equals(claim.get("canonicalRunPath")),Code.CLAIM_STATE);
        need("CLAIMED_NO_REQUESTS".equals(run.get("state")),Code.RUN_STATE);
        need("APPROVED".equals(hello.get("mode")),Code.MODE);
        need(Boolean.FALSE.equals(claim.get("syntheticOnly")) && Boolean.FALSE.equals(run.get("syntheticOnly")) && Boolean.FALSE.equals(hello.get("syntheticOnly")),Code.SYNTHETIC);
        need(List.of(16L,17L).equals(hello.get("accountIds")),Code.ACCOUNTS);
        String launch=hex(claim.get("launchId"),32), approval=hex(claim.get("approvalSha256"),64), owner=hex(run.get("owner"),32);
        hex(hello.get("launchId"),32);hex(hello.get("approvalSha256"),64);hex(hello.get("owner"),32);
        need(SCOPE.equals(claim.get("scope")) && SCOPE.equals(run.get("scope")) && SCOPE.equals(hello.get("scope")),Code.SCOPE);
        need(launch.equals(hello.get("launchId")),Code.LAUNCH);
        need(approval.equals(hello.get("approvalSha256")),Code.APPROVAL);
        need(owner.equals(hello.get("owner")),Code.OWNER);
        return new Verified(launch,approval,owner);
    }
}
