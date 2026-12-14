package com.example.recommend.chat.client;

import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.service.ChatException;
import com.openai.models.responses.Response;
import com.openai.models.responses.ResponseFunctionWebSearch;
import com.openai.models.responses.ResponseOutputMessage;
import com.openai.models.responses.ResponseStatus;
import java.net.URI;
import java.time.Instant;
import java.util.*;

/** Untrusted research material, not catalog records or validated recommendation facts.
 * Citation offsets are retained per provider text part, never applied to concatenated text.
 * A future renderer must normalize provider offsets before showing clickable inline citations.
 */
public record WebSearchEvidence(WebSearchRequest.Purpose purpose, List<Passage> passages, Instant retrievedAt,
        int searchCalls, ChatResponse.Usage usage) {
    public WebSearchEvidence { passages = List.copyOf(passages); }
    public record Passage(String text, List<Citation> citations) {
        public Passage { citations = List.copyOf(citations); }
    }
    public record Citation(long startIndex, long endIndex, String url, String title) { }
    public enum Reason {
        ACCEPTED, MALFORMED, RESPONSE_NOT_COMPLETE, OUTPUT_LIMIT, SEARCH_LIMIT, INCOMPLETE_SEARCH,
        UNSUPPORTED_ACTION, UNBOUND_PENDING_ACTION, TOOL_USAGE_LIMIT, SEARCH_SOURCES, NO_APPROVED_SOURCES,
        MESSAGE_SHAPE, TEXT_LIMIT, CITATION_LIMIT, CITATION_URL, CITATION_NOT_SEARCHED, CITATION_OFFSETS
    }
    /** Only codes/counters leave validation. No provider body, title, URL or query in diagnostics. */
    public record Assessment(WebSearchEvidence evidence, Reason reason, int completedSearches, int nonSearchActions,
            int ignoredPendingActions, int rejectedSources, Long reportedBillableSearches) { }
    private static final org.slf4j.Logger LOG=org.slf4j.LoggerFactory.getLogger(WebSearchEvidence.class);
    private static final class Counts {
        int searches,actions,ignored,rejected;Long billable;
        Assessment result(WebSearchEvidence evidence,Reason reason){return new Assessment(evidence,reason,searches,actions,ignored,rejected,billable);}
    }
    private static final class Rejected extends RuntimeException {
        final Reason reason;Rejected(Reason reason){super(null,null,false,false);this.reason=reason;}
    }
    private static void require(boolean condition,Reason reason){if(!condition)throw new Rejected(reason);}

    /** The server operator must curate official sources; syntax alone does not establish authority. */
    public static Set<String> allowedDomains(List<String> values) {
        if (values == null || values.isEmpty() || values.size() > 20)
            throw new IllegalArgumentException("Web search requires 1..20 curated domains");
        var domains = new LinkedHashSet<String>();
        for (var value : values) {
            if (value == null || value.length() > 253 || !value.equals(value.toLowerCase(Locale.ROOT))
                    || !value.matches("(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,63}"))
                throw new IllegalArgumentException("Invalid web search domain");
            domains.add(value);
        }
        if (domains.size() != values.size()) throw new IllegalArgumentException("Duplicate web search domain");
        return Collections.unmodifiableSet(domains);
    }

    static WebSearchEvidence from(Response response, Set<String> domains, ChatResponse.Usage usage, WebSearchRequest.Purpose purpose) {
        var result=inspect(response,domains,usage,purpose);
        com.example.recommend.chat.service.ChatDiagnostics.web(result.reason());
        LOG.info("WEB_EVIDENCE_CHECK reason={} completedSearches={} pendingIgnored={} rejectedSources={} billableSearches={}",
                result.reason(),result.completedSearches(),result.ignoredPendingActions(),result.rejectedSources(),
                result.reportedBillableSearches()==null?"UNKNOWN":result.reportedBillableSearches());
        if(result.evidence()==null)throw ChatException.invalidResponse();
        return result.evidence();
    }

    public static Assessment inspect(Response response, Set<String> domains, ChatResponse.Usage usage, WebSearchRequest.Purpose purpose) {
        var counts=new Counts();
        try {
            require(ResponseStatus.COMPLETED.equals(response.status().orElse(null)),Reason.RESPONSE_NOT_COMPLETE);
            require(response.output().size()<=32,Reason.OUTPUT_LIMIT);
            if(response.toolUsage().isPresent()){
                counts.billable=response.toolUsage().get().webSearch().numRequests();
                require(counts.billable>=0 && counts.billable<=1,Reason.TOOL_USAGE_LIMIT);
            }
            var sources = new HashSet<String>();
            int messages = 0, searchItems=0;
            for (var item : response.output()) {
                if (item.webSearchCall().isPresent()) {
                    var call = item.webSearchCall().get();
                    if(call.action().search().isPresent()){
                        require(++searchItems<=1,Reason.SEARCH_LIMIT);
                        require(call.status().equals(ResponseFunctionWebSearch.Status.COMPLETED),Reason.INCOMPLETE_SEARCH);
                        counts.searches++;
                        var found=call.action().search().get().sources().orElseThrow(()->new Rejected(Reason.SEARCH_SOURCES));
                        require(!found.isEmpty() && found.size()<=20,Reason.SEARCH_SOURCES);
                        // Search results are untrusted. Discard unused out-of-policy sources; every displayed citation must still pass.
                        for(var source:found){
                            try{sources.add(sourceUrl(source.url(),domains));}catch(RuntimeException e){counts.rejected++;}
                        }
                        require(!sources.isEmpty(),Reason.NO_APPROVED_SOURCES);
                    } else {
                        counts.actions++;
                        // max_tool_calls can leave an unexecuted attempt in a completed response. Its content is never evidence.
                        require(counts.searches==1 && counts.actions==1 && call.status().equals(ResponseFunctionWebSearch.Status.SEARCHING),Reason.UNSUPPORTED_ACTION);
                        String url;
                        if(call.action().openPage().isPresent())url=call.action().openPage().get().url().orElse(null);
                        else if(call.action().findInPage().isPresent())url=call.action().findInPage().get().url();
                        else throw new Rejected(Reason.UNSUPPORTED_ACTION);
                        if(url!=null){
                            String checked;
                            try{checked=sourceUrl(url,domains);}catch(RuntimeException e){throw new Rejected(Reason.UNBOUND_PENDING_ACTION);}
                            require(sources.stream().anyMatch(s->samePage(s,checked)),Reason.UNBOUND_PENDING_ACTION);
                        }
                        counts.ignored++;
                    }
                } else if (item.message().isPresent()) {
                    var message = item.message().get();
                    require(++messages<=1 && message.status().equals(ResponseOutputMessage.Status.COMPLETED),Reason.MESSAGE_SHAPE);
                } else require(item.reasoning().isPresent(),Reason.UNSUPPORTED_ACTION);
            }
            require(counts.searches==1 && messages==1,Reason.MESSAGE_SHAPE);
            var passages = new ArrayList<Passage>();
            int length = 0, citationCount = 0;
            for (var item : response.output()) {
                if (item.message().isEmpty()) continue;
                for (var part : item.message().get().content()) {
                    var text = part.outputText().orElseThrow(()->new Rejected(Reason.MESSAGE_SHAPE));
                    length += text.text().length();
                    require(!text.text().isBlank() && length<=16000 && passages.size()<3,Reason.TEXT_LIMIT);
                    var citations = new ArrayList<Citation>();
                    // Keep original offsets for downstream normalization; do not slice Java UTF-16 here.
                    long characters = text.text().codePointCount(0, text.text().length());
                    for (var annotation : text.annotations()) {
                        var cite = annotation.urlCitation().orElseThrow(()->new Rejected(Reason.CITATION_URL));
                        String url;
                        try{url=sourceUrl(cite.url(),domains);}catch(RuntimeException e){throw new Rejected(Reason.CITATION_URL);}
                        require(++citationCount<=12 && !cite.title().isBlank() && cite.title().length()<=300,Reason.CITATION_LIMIT);
                        require(sources.contains(url),Reason.CITATION_NOT_SEARCHED);
                        require(cite.startIndex()>=0 && cite.endIndex()>cite.startIndex() && cite.endIndex()<=characters,Reason.CITATION_OFFSETS);
                        citations.add(new Citation(cite.startIndex(), cite.endIndex(), url, cite.title()));
                    }
                    require(!citations.isEmpty(),Reason.CITATION_LIMIT);
                    passages.add(new Passage(text.text(), citations));
                }
            }
            require(!passages.isEmpty(),Reason.TEXT_LIMIT);
            return counts.result(new WebSearchEvidence(purpose,passages,Instant.now(),counts.searches,usage),Reason.ACCEPTED);
        } catch(Rejected e){return counts.result(null,e.reason);}
        catch(RuntimeException e){return counts.result(null,Reason.MALFORMED);}
    }

    private static boolean samePage(String first,String second){
        var a=URI.create(first);var b=URI.create(second);
        return a.getHost().equalsIgnoreCase(b.getHost()) && Objects.equals(a.getRawPath(),b.getRawPath());
    }

    private static String sourceUrl(String value, Set<String> domains) {
        if (value == null || value.length() > 2048) throw ChatException.invalidResponse();
        var uri = URI.create(value);
        String host = uri.getHost();
        if (!"https".equals(uri.getScheme()) || host == null || uri.getRawUserInfo() != null
                || (uri.getPort() != -1 && uri.getPort() != 443)) throw ChatException.invalidResponse();
        host = host.toLowerCase(Locale.ROOT);
        final String checkedHost = host;
        if (domains.stream().noneMatch(domain -> checkedHost.equals(domain) || checkedHost.endsWith("." + domain)))
            throw ChatException.invalidResponse();
        return value;
    }
}
