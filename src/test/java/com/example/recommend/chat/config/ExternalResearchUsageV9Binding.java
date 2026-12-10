package com.example.recommend.chat.config;

import java.util.List;
import java.util.Map;
import java.util.Set;

/** Pure projected V9 binding contract. No file, process, network, claim or runner dependency. */
public final class ExternalResearchUsageV9Binding {
    static final String SCOPE="EXTERNAL_RESEARCH_USAGE_V9";
    static final String REGISTRY="target/external-integration-paid-registry-v7/successor.lock";
    static final String RUN="target/external-research-usage-v9-approved-v1/run.lock";
    enum Code { PATH, CLAIM_SHAPE, RUN_SHAPE, HELLO_SHAPE, CLAIM_STATE, RUN_STATE,
        MODE, SYNTHETIC, ACCOUNTS, FORMAT, SCOPE, LAUNCH, APPROVAL, OWNER }
    static final class Rejected extends IllegalArgumentException {
        final Code code;
        Rejected(Code code){super("REGISTRY_BINDING_"+code.name());this.code=code;}
    }
    record Verified(String launchId,String approvalSha256,String owner) {}
    private ExternalResearchUsageV9Binding() {}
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

    static Verified wire(String line) {
        need(line!=null && line.length()<=2048,Code.FORMAT);
        String[] f=line.split("\\|",-1);
        need(f.length==20 && "V9_BINDING".equals(f[0]),Code.FORMAT);
        need("false".equals(f[16]) && "false".equals(f[17]) && "false".equals(f[18]),Code.SYNTHETIC);
        need("16,17".equals(f[19]),Code.ACCOUNTS);
        String[] accounts=f[19].split(",");
        return verify(f[1],f[2],Map.of("scope",f[3],"state",f[4],"canonicalRunPath",f[5],"launchId",f[6],"approvalSha256",f[7],"syntheticOnly",Boolean.valueOf(f[16])),
            Map.of("scope",f[8],"state",f[9],"owner",f[10],"syntheticOnly",Boolean.valueOf(f[17])),
            Map.of("scope",f[11],"mode",f[12],"launchId",f[13],"approvalSha256",f[14],"owner",f[15],"accountIds",List.of(Long.valueOf(accounts[0]),Long.valueOf(accounts[1])),"syntheticOnly",Boolean.valueOf(f[18])));
    }
    public static void main(String[] args) {
        // Closed inspection only: no Grant, class loading, service or start callback.
        if (!"PUBLIC_FIXTURE_V1".equals(System.getProperty("external.usage.v9.binding"))) {
            System.out.println("{\"status\":\"V9_BINDING_DISABLED\",\"actualCalls\":0}");return;
        }
        try {
            var in=new java.io.InputStreamReader(System.in,java.nio.charset.StandardCharsets.US_ASCII);
            var line=new StringBuilder();int c;
            while ((c=in.read())!=-1 && c!='\n') {need(line.length()<2048,Code.FORMAT);line.append((char)c);}
            if(line.length()>0 && line.charAt(line.length()-1)=='\r')line.setLength(line.length()-1);
            wire(line.toString());
            System.out.println("{\"status\":\"V9_BINDING_MATCH_REVIEW_ONLY\",\"operationallyApproved\":false,\"actualCalls\":0}");
        } catch (Throwable error) {
            System.out.println("{\"status\":\"V9_BINDING_REJECTED\",\"operationallyApproved\":false,\"actualCalls\":0}");
        }
    }
}
