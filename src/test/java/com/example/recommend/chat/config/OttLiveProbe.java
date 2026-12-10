package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.repository.CatalogSnapshotRepository;
import com.example.recommend.chat.service.OttDetailEnrichment;
import com.example.recommend.domain.Content;
import com.openai.client.OpenAIClient;
import com.openai.models.responses.Response;
import com.openai.models.responses.ResponseCreateParams;
import tools.jackson.databind.json.JsonMapper;
import java.lang.reflect.*;
import java.math.BigDecimal;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.time.*;
import java.util.*;

/** Test-source-only bounded diagnostic. A separate journal never writes an evaluation ledger. */
final class OttLiveProbe {
    static final JsonMapper JSON=JsonMapper.builder().build();
    static final String MODEL="gpt-6-luna";
    static final BigDecimal PER_ATTEMPT=new BigDecimal("0.10"),CAP=new BigDecimal("0.25");
    record Work(long content_id,String media,long tmdb_id,String title,String overview,String genres,String release_date,
                Integer runtime_minutes,Integer episode_runtime_minutes) {
        Content content(){return Content.builder().id(content_id).type(media).title(title).overview(overview).genres(genres)
                .releaseDate(LocalDate.parse(release_date)).runtimeMinutes(runtime_minutes).episodeRuntimeMinutes(episode_runtime_minutes).build();}
    }
    static final class Journal {
        final Path folder;final List<Map<String,Object>> attempts=new ArrayList<>();
        final Map<Map<String,Object>,WebSearchRequest.OttWork> targets=new IdentityHashMap<>();
        Journal(Path folder){this.folder=folder;}
        synchronized Map<String,Object> reserve(ResponseCreateParams params){
            try {
                String wire=com.openai.core.ObjectMappers.jsonMapper().writeValueAsString(params._body());
                var root=JSON.readTree(wire);
                if(wire.getBytes(StandardCharsets.UTF_8).length>12000 || !MODEL.equals(root.path("model").asString())
                        || root.path("max_tool_calls").asInt()!=1 || root.path("max_output_tokens").asInt()>800
                        || root.path("max_output_tokens").asInt()<16 || !root.has("store") || root.path("store").asBoolean()
                        || !root.has("parallel_tool_calls") || root.path("parallel_tool_calls").asBoolean()
                        || root.path("tools").size()!=1 || !"web_search".equals(root.path("tools").get(0).path("type").asString()))
                    throw new IllegalArgumentException("Pilot request is outside reviewed limits");
                var input=JSON.readTree(root.path("input").asString());
                if(!"OTT_KR".equals(input.path("purpose").asString()) || !"KR".equals(input.path("region").asString())
                        || !input.has("work") || input.size()!=4)throw new IllegalArgumentException("Invalid public input");
                var approved=root.path("tools").get(0).path("filters").path("allowed_domains");var domains=new HashSet<String>();
                for(var d:approved)domains.add(d.asString());
                if(approved.size()!=3 || !domains.equals(Set.of("netflix.com","tv.apple.com","namu.wiki")))throw new IllegalArgumentException("Unexpected domains");
                var work=input.path("work");
                var target=new WebSearchRequest.OttWork(work.path("title").asString(),work.path("media").asString(),work.path("releaseDate").asString());
                if(attempts.size()>=2 || PER_ATTEMPT.multiply(BigDecimal.valueOf(attempts.size()+1)).compareTo(CAP)>0)
                    throw new IllegalStateException("Pilot reservation limit reached");
                var row=new LinkedHashMap<String,Object>();row.put("attempt",attempts.size()+1);row.put("status","RESERVED_BEFORE_SDK");
                row.put("reservedUsd",PER_ATTEMPT.toPlainString());row.put("actualBilling","UNKNOWN");row.put("requestSha256",sha(wire.getBytes(StandardCharsets.UTF_8)));
                row.put("startedAt",Instant.now().toString());attempts.add(row);save();
                targets.put(row,target);
                return row;
            }catch(RuntimeException e){throw e;}catch(Exception e){throw new IllegalStateException("Pilot guard stopped; details withheld");}
        }
        synchronized void observed(Map<String,Object> row,Response response){
            row.put("status","RESPONSE_RECEIVED");
            try {
                String id=response.id();if(id.matches("resp_[A-Za-z0-9_-]{1,180}"))row.put("responseId",id);
                String model=com.openai.core.ObjectMappers.jsonMapper().convertValue(response.model(),String.class);
                if(model.matches("[A-Za-z0-9._:-]{1,100}"))row.put("responseModel",model);
                row.put("responseStatus",response.status().map(Object::toString).orElse("MISSING"));
                response.incompleteDetails().ifPresent(d->d.reason().ifPresent(r->row.put("incompleteReason",r.toString())));
                var usage=response.usage();
                if(usage.isPresent()){
                    var u=usage.get();row.put("inputTokens",u.inputTokens());row.put("outputTokens",u.outputTokens());row.put("totalTokens",u.totalTokens());
                }
                var shapes=new ArrayList<String>();int sources=0,citations=0,searchActions=0;
                var citationDecisions=new EnumMap<KoreanOttSources.Reason,Integer>(KoreanOttSources.Reason.class);
                var queryIssues=new EnumMap<KoreanOttSources.QueryIssue,Integer>(KoreanOttSources.QueryIssue.class);
                for(var item:response.output()){
                    if(item.webSearchCall().isPresent()){
                        var call=item.webSearchCall().get();shapes.add("web_search:"+call.status());
                        if(call.action().search().isPresent()){searchActions++;sources+=call.action().search().get().sources().orElse(List.of()).size();}
                        else shapes.add(call.action().openPage().isPresent()?"open_page":call.action().findInPage().isPresent()?"find_in_page":"unknown_action");
                    }else if(item.message().isPresent()){
                        shapes.add("message:"+item.message().get().status());
                        for(var part:item.message().get().content())if(part.outputText().isPresent())for(var annotation:part.outputText().get().annotations()){
                            if(annotation.urlCitation().isPresent()){
                                citations++;var cite=annotation.urlCitation().get();
                                // The same deterministic policy as the renderer, including rejected citations.
                                // Persist no retrieved URL/title/query value; old paid reports remain immutable.
                                var citation=new WebSearchEvidence.Citation(cite.startIndex(),cite.endIndex(),cite.url(),cite.title());
                                var result=KoreanOttSources.assess(citation,
                                        targets.get(row),Set.of("netflix.com","tv.apple.com","namu.wiki"));
                                citationDecisions.merge(result.reason(),1,Integer::sum);
                                if(result.reason()==KoreanOttSources.Reason.QUERY_NOT_ALLOWED)queryIssues.merge(KoreanOttSources.queryIssue(citation),1,Integer::sum);
                            }
                        }
                    }else if(item.reasoning().isPresent())shapes.add("reasoning");else shapes.add("other");
                }
                row.put("outputShapes",shapes);row.put("sourceCount",sources);row.put("citationCount",citations);row.put("citationDecisions",citationDecisions);
                row.put("citationQueryIssues",queryIssues);
                var u=usage.map(v->new ChatResponse.Usage(v.inputTokens(),v.outputTokens(),v.totalTokens())).orElse(new ChatResponse.Usage(0,0,0));
                var assessment=WebSearchEvidence.inspect(response,Set.of("netflix.com","tv.apple.com","namu.wiki"),u,WebSearchRequest.Purpose.OTT_KR);
                row.put("evidenceDecision",assessment.reason().name());row.put("pendingActionsIgnored",assessment.ignoredPendingActions());
                row.put("rejectedSources",assessment.rejectedSources());
                Long billed=assessment.reportedBillableSearches();
                row.put("reportedBillableSearches",billed==null?"UNKNOWN":billed);
                row.put("billingBasis",billed==null?"OBSERVED_SEARCH_ACTION_PROXY":"PROVIDER_TOOL_USAGE");
                if(usage.isPresent()){
                    long chargeUnits=billed!=null && billed>=0 && billed<=1000?billed:Math.max(1,searchActions);
                    row.put("conservativeUsageProxyUsd",BigDecimal.valueOf(u.inputTokens()).multiply(new BigDecimal("0.55"))
                            .add(BigDecimal.valueOf(u.outputTokens()).multiply(new BigDecimal("0.825"))).divide(new BigDecimal("1000000"))
                            .add(new BigDecimal("0.011").multiply(BigDecimal.valueOf(chargeUnits))).toPlainString());
                }
            }catch(RuntimeException error){row.put("metadataProblem","INVALID_OR_MISSING_FIELDS");}
            save();
        }
        synchronized void failed(Map<String,Object> row,Throwable error){
            row.put("status","SDK_EXCEPTION_BILLING_UNKNOWN");
            if(error instanceof com.openai.errors.OpenAIServiceException service)row.put("httpStatus",service.statusCode());
            save();
        }
        void save(){write(folder.resolve("attempts.json"),Map.of("attempts",attempts,"reservedUsd",PER_ATTEMPT.multiply(BigDecimal.valueOf(attempts.size())).toPlainString(),"actualBilling","UNKNOWN"));}
    }
    static OpenAIClient observe(OpenAIClient sdk,Journal journal){
        return (OpenAIClient)Proxy.newProxyInstance(OpenAIClient.class.getClassLoader(),new Class<?>[]{OpenAIClient.class},(proxy,method,args)->{
            Object target=invoke(sdk,method,args);
            if(!method.getName().equals("responses") || args!=null && args.length!=0)return target;
            return Proxy.newProxyInstance(method.getReturnType().getClassLoader(),new Class<?>[]{method.getReturnType()},(p,m,a)->{
                Map<String,Object> row=null;
                if(m.getName().equals("create") && a!=null && a.length>0 && a[0] instanceof ResponseCreateParams params)row=journal.reserve(params);
                try{
                    Object result=invoke(target,m,a);if(row!=null && result instanceof Response response)journal.observed(row,response);return result;
                }catch(Throwable error){if(row!=null)journal.failed(row,error);throw error;}
            });
        });
    }
    private static Object invoke(Object target,Method method,Object[] args)throws Throwable{
        try{return method.invoke(target,args);}catch(InvocationTargetException e){throw e.getCause();}
    }
    static Map<String,Object> check(List<Work> works,AiProperties properties,AiClient client,Journal journal){
        return check(works,properties,client,journal,null);
    }
    static Map<String,Object> check(List<Work> works,AiProperties properties,AiClient client,Journal journal,OfficialTitlePageVerifier verifier){
        if(works.size()!=2 || !Set.of("MOVIE","TV").equals(new HashSet<>(works.stream().map(Work::media).toList())))throw new IllegalArgumentException("Two public works required");
        var publicWorks=new HashMap<Long,Content>();for(var work:works){if(work.content_id()<1 || publicWorks.put(work.content_id(),work.content())!=null)throw new IllegalArgumentException("Invalid public identity");}
        CatalogSnapshotRepository snapshots=ids->ids.stream().map(publicWorks::get).filter(Objects::nonNull).toList();
        var service=new OttDetailEnrichment(client,properties,snapshots,verifier);var cases=new ArrayList<Map<String,Object>>();
        var report=new LinkedHashMap<String,Object>();report.put("status","NOT_COMPLETED");report.put("cases",cases);report.put("attempts",journal.attempts);
        report.put("actualBilling","UNKNOWN");report.put("scope","public snapshot + live web SDK + product renderer; no live chat/classifier/history or service DB writes");
        for(var work:works){
            var base=new ChatResponse("공개 카탈로그 진단: "+work.title(),new ChatResponse.Usage(0,0,0),true,List.of(work.content_id()));
            var budget=new TurnBudget(properties);var answer=service.supplement(base,base,"어디서 볼 수 있어?",budget,service.session());
            var row=new LinkedHashMap<String,Object>();row.put("contentId",work.content_id());row.put("title",work.title());row.put("media",work.media());
            row.put("hasVerifiedSourceCandidates",answer.hasSources());row.put("detailPreview",answer.answer().message());row.put("usage",budget.usage());
            row.put("status",answer.hasSources()?"SOURCE_CANDIDATES_CHECKED":"NO_USABLE_SOURCE_REVIEW_REQUIRED");cases.add(row);
            write(journal.folder.resolve("report.json"),report);
            if(!answer.hasSources())break;
        }
        if(cases.size()==2 && cases.stream().allMatch(row->Boolean.TRUE.equals(row.get("hasVerifiedSourceCandidates")) ))report.put("status","PASS");
        else report.put("status","STOPPED_REVIEW_REQUIRED");
        write(journal.folder.resolve("report.json"),report);return report;
    }
    static void write(Path path,Object value){
        try{Files.createDirectories(path.getParent());Files.writeString(path,JSON.writerWithDefaultPrettyPrinter().writeValueAsString(value),StandardCharsets.UTF_8);
            try(var channel=FileChannel.open(path,StandardOpenOption.WRITE)){channel.force(true);}
        }catch(Exception e){throw new IllegalStateException("Pilot journal write failed; details withheld");}
    }
    static String sha(byte[] value){try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(value));}catch(Exception e){throw new IllegalStateException("Digest unavailable");}}
}
