package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.repository.CatalogSnapshotRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.*;
import tools.jackson.core.StreamReadFeature;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;
import java.time.*;
import java.util.*;

/** Explicit work-bound research, structured/cited and labeled as AI research rather than verified catalog facts. */
@Service @RequiredArgsConstructor
public class WebResearchDetailEnrichment {
    private static final JsonMapper JSON=JsonMapper.builder().enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).build();
    private static final Duration RESERVE=Duration.ofSeconds(5);
    private final AiClient client;private final AiProperties properties;private final CatalogSnapshotRepository contents;
    public record Supplement(ChatResponse answer,boolean requiresRecheck,boolean hasSources){}
    public static final class Session{boolean used;}
    public Session session(){return new Session();}
    public static WebSearchRequest.Purpose purpose(String question){
        String q=question==null?"":question.toLowerCase(Locale.ROOT);
        if(q.matches("(?s).*(관람평|감상평|리뷰|평가\\s*키워드|후기|review|audience reaction).*"))return WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR;
        if(q.matches("(?s).*(흥행|관객수|박스오피스|화제성|인기\\s*순위|트렌드|box.?office|trend).*"))return WebSearchRequest.Purpose.TREND_KR;
        return null;
    }
    public boolean enabled(){return properties.isEnabled()&&properties.isWebSearchEnabled();}
    public static boolean multipleResearchPurposes(String question){
        return purpose(question)==WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR
                &&purpose(question.replaceAll("(?i)관람평|감상평|리뷰|평가\\s*키워드|후기|review|audience reaction"," "))==WebSearchRequest.Purpose.TREND_KR;
    }
    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public Supplement supplement(ChatResponse original,ChatResponse current,String question,TurnBudget budget,Session session){
        if(!enabled()||!original.catalogGrounded()||original.contentIds().size()!=1)return new Supplement(current,false,false);
        var rows=contents.findByIdIn(original.contentIds());budget.remainingTime();
        if(rows.size()!=1||!original.contentIds().get(0).equals(rows.get(0).getId()))throw ChatException.invalidResponse();
        var work=rows.get(0);String intent=question==null?"":question;
        if(work.getTitle()!=null)intent=intent.replace(work.getTitle()," ");var purpose=purpose(intent);
        if(purpose==null)return new Supplement(current,false,false);
        if(multipleResearchPurposes(intent))
            return notice(current,"관람평과 흥행·화제성은 서로 다른 자료를 확인해요. 한 번에 한 목적만 지정해 주세요.");
        if(session.used)return notice(current,"한 번에 한 작품의 웹 보조자료만 확인해요. 다른 자료는 별도 질문으로 요청해 주세요.");
        var domains=ResearchSources.domains(purpose,properties.getWebSearchAllowedDomains());
        if(domains.isEmpty())return notice(current,"이 목적에 승인된 검색 출처가 없어 웹 보조자료를 조회하지 않았어요.");
        if(work.getReleaseDate()==null||work.getType()==null||!Set.of("MOVIE","TV").contains(work.getType()))return notice(current,"작품의 매체·공개일이 부족해 웹 보조자료는 조회하지 않았어요.");
        var target=new WebSearchRequest.OttWork(work.getTitle(),work.getType(),work.getReleaseDate().toString());
        return search(current,target,purpose,domains,budget,session);
    }
    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public Supplement supplementExternal(ChatResponse current,ExternalWorkReference reference,String question,TurnBudget budget){
        if(reference==null||current.catalogGrounded()||!current.contentIds().isEmpty()||!current.externalReferences().equals(List.of(reference)))return new Supplement(current,false,false);
        String intent=question==null?"":question.toLowerCase(Locale.ROOT).replace(reference.title().toLowerCase(Locale.ROOT)," ");var purpose=purpose(intent);
        if(purpose==null)return new Supplement(current,false,false);
        if(multipleResearchPurposes(intent))return new Supplement(notice(current,"관람평과 흥행·화제성은 서로 다른 자료를 확인해요. 한 번에 한 목적만 지정해 주세요.").answer(),false,false);
        if(!enabled())return new Supplement(notice(current,"웹 보조자료 검색이 비활성화되어 흥행·관람평은 확인하지 않았어요.").answer(),false,false);
        var domains=ResearchSources.domains(purpose,properties.getWebSearchAllowedDomains());
        if(domains.isEmpty())return new Supplement(notice(current,"이 목적에 승인된 검색 출처가 없어 웹 보조자료를 조회하지 않았어요.").answer(),false,false);
        return search(current,new WebSearchRequest.OttWork(reference.title(),reference.media().name(),reference.releaseDate().toString()),purpose,domains,budget,session());
    }
    private Supplement search(ChatResponse current,WebSearchRequest.OttWork target,WebSearchRequest.Purpose purpose,Set<String> domains,TurnBudget budget,Session session){
        if(budget.remainingTime().compareTo(RESERVE)<=0)return notice(current,"남은 응답 시간이 부족해 웹 보조자료를 조회하지 않았어요.");
        session.used=true;
        try{
            var evidence=client.searchWebEvidence(new WebSearchRequest(purpose,"확정된 작품의 한국 보조자료 확인",target),budget,RESERVE);
            String rendered=render(evidence,target,domains,purpose);
            if(rendered==null)return notice(current,"작품·기간·출처를 함께 확인할 수 있는 보조자료가 부족해 요약을 표시하지 않았어요.");
            return new Supplement(new ChatResponse(current.message()+"\n\n"+rendered,current.usage(),false,current.contentIds(),current.provenance(),current.externalReferences()),true,true);
        }catch(ChatException|IllegalArgumentException e){return notice(current,"웹 보조자료를 지금 확인하지 못했어요. 확인되지 않은 순위·관람평은 추측하지 않아요.");}
    }
    private static String render(WebSearchEvidence e,WebSearchRequest.OttWork target,Set<String> domains,WebSearchRequest.Purpose purpose){
        try{
            if(e==null||e.purpose()!=purpose||e.searchCalls()!=1||e.retrievedAt()==null||e.retrievedAt().isAfter(Instant.now().plusSeconds(5))||e.retrievedAt().isBefore(Instant.now().minusSeconds(120)))return null;
            if(e.passages().size()!=1)return null;var passage=e.passages().get(0);
            var allowed=new LinkedHashSet<String>();for(var cite:passage.citations())if(ResearchSources.eligible(cite,purpose,target,domains))allowed.add(cite.url());
            if(allowed.isEmpty()||passage.text().length()>5000)return null;var data=JSON.readTree(passage.text());
            if(!keys(data,Set.of("title","year","region","metric","periodStart","periodEnd","points"))||!target.title().equals(data.path("title").asString())
                    ||!data.path("year").isIntegralNumber()||data.path("year").asInt()!=LocalDate.parse(target.releaseDate()).getYear()||!"KR".equals(data.path("region").asString()))return null;
            String metric=data.path("metric").asString();boolean review=purpose==WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR;
            if(review?!metric.equals("REVIEW_KEYWORDS"):!Set.of("AUDIENCE","REVENUE","PLATFORM_RANK","ATTENTION").contains(metric))return null;
            String period="표본 작성 기간 미확인";var start=data.path("periodStart");var end=data.path("periodEnd");
            if(!start.isNull()||!end.isNull()){
                LocalDate a=LocalDate.parse(start.asString()),b=LocalDate.parse(end.asString()),today=e.retrievedAt().atZone(ZoneId.of("Asia/Seoul")).toLocalDate();
                if(a.isAfter(b)||b.isAfter(today)||!review&&a.isBefore(today.minusDays(31)))return null;period=a+" ~ "+b;
            }else if(!review)return null;
            var points=data.path("points");if(!points.isArray()||points.isEmpty()||points.size()>3)return null;
            var output=new StringBuilder(review?"관람평 키워드 · 일부 공개자료의 AI 요약, 전체 관객의 합의는 아니에요.":"한국 흥행·화제성 · 검색자료의 AI 요약, 지표별 범위를 구분해 주세요.");
            output.append("\n기간: ").append(period).append(" · 지표: ").append(switch(metric){case "AUDIENCE"->"관객수";case "REVENUE"->"매출";case "PLATFORM_RANK"->"플랫폼 순위";case "ATTENTION"->"화제성";default->"관람평 키워드";});
            var used=new LinkedHashSet<String>();
            for(var point:points){
                if(!keys(point,Set.of("keyword","text","sourceUrl")))return null;
                String keyword=point.path("keyword").asString(),text=point.path("text").asString(),url=point.path("sourceUrl").asString();
                if(!plain(keyword,24)||!plain(text,180)||!text.contains(keyword)||!allowed.contains(url))return null;
                output.append("\n• ").append(keyword).append(": ").append(text);used.add(url);
            }
            for(String url:used)output.append("\n출처: ").append(url);
            output.append("\n검색 시각: ").append(e.retrievedAt().atZone(ZoneId.of("Asia/Seoul")).format(java.time.format.DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm:ss 'KST'")))
                    .append("\n요약의 해석·표본·최신성은 출처에서 확인해 주세요. 카탈로그 사실이나 작품의 우열로 확정하지 않아요.");
            return output.toString();
        }catch(RuntimeException error){return null;}
    }
    private static boolean keys(JsonNode node,Set<String> keys){return node.isObject()&&node.properties().stream().map(Map.Entry::getKey).collect(java.util.stream.Collectors.toSet()).equals(keys);}
    private static boolean plain(String s,int limit){return s!=null&&!s.isBlank()&&s.length()<=limit&&!s.matches("(?s).*[\\p{Cc}\\p{Cf}<>\\[\\]{}].*")&&!s.toLowerCase(Locale.ROOT).contains("http");}
    private static Supplement notice(ChatResponse current,String text){return new Supplement(new ChatResponse(current.message()+"\n\n"+text,current.usage(),current.catalogGrounded(),current.contentIds(),current.provenance(),current.externalReferences()),true,false);}
}
