package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.chat.config.AiProperties;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.domain.ExternalWorkReference;
import com.example.recommend.chat.repository.CatalogSnapshotRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.*;

/** Render validated reference links only. Search prose and page instructions never become availability facts. */
@Service
@Slf4j
public class OttDetailEnrichment {
    private static final Duration RESERVE=Duration.ofSeconds(5);
    private static final DateTimeFormatter TIME=DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm:ss 'KST'").withZone(ZoneId.of("Asia/Seoul"));
    private final AiClient client;
    private final AiProperties properties;
    private final CatalogSnapshotRepository contents;
    private final OfficialTitlePageVerifier pageVerifier;
    @org.springframework.beans.factory.annotation.Autowired
    public OttDetailEnrichment(AiClient client,AiProperties properties,CatalogSnapshotRepository contents,OfficialTitlePageVerifier verifier){
        this.client=client;this.properties=properties;this.contents=contents;this.pageVerifier=verifier;
    }
    public OttDetailEnrichment(AiClient client,AiProperties properties,CatalogSnapshotRepository contents){this(client,properties,contents,null);}
    public record Supplement(ChatResponse answer, boolean requiresRecheck, boolean hasSources) { }
    public static final class Session { private boolean used; }
    public Session session() { return new Session(); }
    public boolean enabled() {
        return properties.isEnabled() && properties.isWebSearchEnabled() && !KoreanOttSources.domains(properties.getWebSearchAllowedDomains()).isEmpty();
    }
    public static boolean isAvailabilityQuestion(String question) {
        if(question==null)return false;
        String q=question.toLowerCase(Locale.ROOT);
        if(isExplicitAvailabilityQuestion(q))return true;
        // Provider names in metadata questions do not by themselves request availability.
        if(q.matches("(?s).*(감독|연출|배우|출연|줄거리|시놉시스|장르|공개일|개봉|러닝타임|상영시간|director|cast|plot|overview|genre|runtime).*"))return false;
        return q.matches("(?s).*((?<![a-z])ott(?![a-z])|넷플릭스|애플\\s*(tv|티비)|스트리밍|streaming).*");
    }
    /** Distinguish a provider's chart/reviews from an explicit request to watch its work. */
    public static boolean isExplicitAvailabilityQuestion(String question){
        return question!=null&&question.toLowerCase(Locale.ROOT).matches("(?s).*(어디서.{0,12}(봐|볼|보|시청)|시청.{0,8}(가능|서비스)|볼\\s*수|where.{0,12}watch|watch.{0,12}(where|on)|(?:넷플릭스|ott|스트리밍|애플\\s*(?:tv|티비)).{0,12}(있어|있나|볼|가능|제공)).*");
    }

    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public Supplement supplement(ChatResponse original, ChatResponse current, String question, TurnBudget budget, Session session) {
        if(!enabled() || !original.catalogGrounded() || original.contentIds().size()!=1)return new Supplement(current,false,false);
        long id=original.contentIds().get(0);
        var rows=contents.findByIdIn(List.of(id));budget.remainingTime();
        if(rows.size()!=1 || rows.get(0).getId()!=id)throw ChatException.invalidResponse();
        var work=rows.get(0);String intent=question==null?"":question.toLowerCase(Locale.ROOT);
        if(work.getTitle()!=null)intent=intent.replace(work.getTitle().toLowerCase(Locale.ROOT)," ");
        if(!isAvailabilityQuestion(intent))return new Supplement(current,false,false);
        if(session.used)return notice(current,"한 번에 한 작품의 OTT 자료만 검색해요. 다른 작품은 별도 질문으로 확인해 주세요.");
        if(work.getReleaseDate()==null || work.getType()==null || !Set.of("MOVIE","TV").contains(work.getType()))
            return notice(current,"작품 식별에 필요한 매체·공개일이 부족해 OTT 자료는 검색하지 않았어요.");
        var target=new WebSearchRequest.OttWork(work.getTitle(),work.getType(),work.getReleaseDate().toString());
        return search(current,target,budget,session,"카탈로그");
    }

    /** Caller freshly verified this server reference against TMDB. Never reads an internal Content mapping. */
    @Transactional(propagation=Propagation.NOT_SUPPORTED)
    public Supplement supplementExternal(ChatResponse current,ExternalWorkReference reference,String question,TurnBudget budget){
        if(reference==null||current.catalogGrounded()||!current.contentIds().isEmpty()
                ||!current.externalReferences().equals(List.of(reference)))return new Supplement(current,false,false);
        String intent=question==null?"":question.toLowerCase(Locale.ROOT).replace(reference.title().toLowerCase(Locale.ROOT)," ");
        if(!isAvailabilityQuestion(intent))return new Supplement(current,false,false);
        if(!enabled())return new Supplement(notice(current,"OTT 웹 검색이 비활성화되어 현재 시청 가능 여부는 확인하지 않았어요.").answer(),false,false);
        return search(current,new WebSearchRequest.OttWork(reference.title(),reference.media().name(),reference.releaseDate().toString()),budget,session(),"TMDB");
    }

    private Supplement search(ChatResponse current,WebSearchRequest.OttWork target,TurnBudget budget,Session session,String identitySource){
        if(budget.remainingTime().compareTo(RESERVE)<=0)return notice(current,"남은 응답 시간이 부족해 OTT 자료를 검색하지 않았어요.");
        session.used=true;
        WebSearchEvidence evidence;
        try {
            // The raw question/history/private data never reaches the web research request.
            evidence=client.searchWebEvidence(new WebSearchRequest(WebSearchRequest.Purpose.OTT_KR,"한국 OTT 작품 페이지와 승인된 보조자료 확인",target),budget,RESERVE);
        } catch(ChatException e) {
            return notice(current,"OTT 검색 자료를 지금 확인하지 못했어요. 현재 시청 가능 여부는 미확인이에요.");
        }
        if(evidence==null || evidence.purpose()!=WebSearchRequest.Purpose.OTT_KR || evidence.searchCalls()!=1
                || evidence.retrievedAt()==null || evidence.retrievedAt().isAfter(Instant.now().plusSeconds(5))
                || evidence.retrievedAt().isBefore(Instant.now().minusSeconds(120)))
            return notice(current,"검증할 수 있는 OTT 검색 자료가 없어 현재 시청 가능 여부는 미확인이에요.");
        var links=new LinkedHashMap<String,KoreanOttSources.Candidate>();
        var independentlyChecked=new HashSet<String>();int pageChecks=0;
        var domains=KoreanOttSources.domains(properties.getWebSearchAllowedDomains());
        var decisions=new EnumMap<KoreanOttSources.Reason,Integer>(KoreanOttSources.Reason.class);
        for(var passage:evidence.passages()) for(var cite:passage.citations()) {
            var assessment=KoreanOttSources.assess(cite,target,domains);
            decisions.merge(assessment.reason(),1,Integer::sum);
            assessment.candidate().ifPresent(link->{if(links.size()<3)links.putIfAbsent(link.url(),link);});
            if(assessment.reason()==KoreanOttSources.Reason.QUERY_NOT_ALLOWED && pageVerifier!=null && pageChecks<2 && links.size()<3
                    && KoreanOttSources.queryIssue(cite)==KoreanOttSources.QueryIssue.UNKNOWN_KEY){
                pageChecks++;
                pageVerifier.verify(cite,target,domains,budget,RESERVE).ifPresent(link->{links.putIfAbsent(link.url(),link);independentlyChecked.add(link.url());});
            }
        }
        // Fixed codes/counts only: never log a URL, query value, title, user ID or conversation.
        log.info("OTT_SOURCE_CHECK decisions={}",decisions);
        if(links.isEmpty())return notice(current,"제목과 한국 작품 URL·승인 도메인 조건에 맞는 출처를 찾지 못했어요. 검색 실패는 해당 서비스에 작품이 없다는 뜻이 아니에요.");
        var text=new StringBuilder(current.message()).append("\n\n한국 OTT 확인용 출처 · 검색 자료이며 현재 재생 가능 여부는 미확인이에요.");
        int index=0;
        for(var link:links.values()) {
            text.append("\n[").append(++index).append("] ").append(link.provider())
                    .append(link.official()?" · 공식 KR 작품 페이지 후보":" · 편집형 보조자료, 공식 제공 근거 아님")
                    .append(link.yearPresent()?" · 검색 제목의 연도 일치":" · 검색 제목의 공개 연도 미확인")
                    .append(independentlyChecked.contains(link.url())?" · 공식 페이지 제목 추가 대조":"")
                    .append("\n출처: ").append(link.url());
        }
        text.append("\n검색 시각: ").append(TIME.format(evidence.retrievedAt()))
                .append("\n검색 제목과 ").append(identitySource).append(" 제목을 대조했으며 동명·판본과 실제 한국 제공 여부는 링크에서 확인해 주세요.")
                .append("\n구독·대여·구매 형태와 가격은 확인하지 않았어요.");
        if(links.values().stream().anyMatch(link -> !link.official()))text.append(" 나무위키만으로 시청 가능 여부를 확정하지 않아요.");
        return new Supplement(new ChatResponse(text.toString(),current.usage(),false,current.contentIds(),current.provenance(),current.externalReferences()),true,true);
    }
    private static Supplement notice(ChatResponse current,String message) {
        return new Supplement(new ChatResponse(current.message()+"\n\n"+message,current.usage(),current.catalogGrounded(),current.contentIds(),current.provenance(),current.externalReferences()),true,false);
    }
}
