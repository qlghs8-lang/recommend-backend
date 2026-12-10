package com.example.recommend.chat.client;

import org.springframework.stereotype.Component;
import java.net.URI;
import java.net.http.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.regex.Pattern;
import java.io.ByteArrayOutputStream;

/** Independently check a query-free official title page. Never fetch a model query, follow redirects or execute HTML. */
@Component
public class OfficialTitlePageVerifier {
    private static final int MAX_BYTES=128*1024;
    private static final Duration MAX_TIME=Duration.ofSeconds(2);
    private static final Pattern TITLE=Pattern.compile("(?is)<title(?:\\s[^>]*)?>(.{1,600}?)</title\\s*>");
    private final HttpClient client=HttpClient.newBuilder().connectTimeout(MAX_TIME).followRedirects(HttpClient.Redirect.NEVER).build();
    private final String testBase;
    private final Semaphore concurrent=new Semaphore(2);
    private final Map<String,Entry> cache=new LinkedHashMap<>();
    private final ArrayDeque<Long> calls=new ArrayDeque<>();
    private record Entry(Instant expires,String title) { }
    public OfficialTitlePageVerifier(){testBase=null;}
    OfficialTitlePageVerifier(String testBase){this.testBase=testBase;}

    public Optional<KoreanOttSources.Candidate> verify(WebSearchEvidence.Citation citation,WebSearchRequest.OttWork work,
            Set<String> domains,TurnBudget budget,Duration reserve){
        if(KoreanOttSources.queryIssue(citation)!=KoreanOttSources.QueryIssue.UNKNOWN_KEY)return Optional.empty();
        if(KoreanOttSources.assess(citation,work,domains).reason()!=KoreanOttSources.Reason.QUERY_NOT_ALLOWED)return Optional.empty();
        try{
            var original=URI.create(citation.url());
            if(!Set.of("tv.apple.com","netflix.com","www.netflix.com").contains(original.getHost()))return Optional.empty();
            String canonical="https://"+original.getHost()+original.getRawPath();
            var candidate=KoreanOttSources.candidate(new WebSearchEvidence.Citation(0,1,canonical,citation.title()),work,domains);
            if(candidate.isEmpty())return Optional.empty();
            Duration allowance=budget.remainingTime().minus(reserve);if(allowance.isZero()||allowance.isNegative())return Optional.empty();
            String title=title(candidate.get().url(),allowance.compareTo(MAX_TIME)<0?allowance:MAX_TIME);
            if(title==null)return Optional.empty();
            // Both the model's cited title AND the independently received public page title must match the same work.
            return KoreanOttSources.candidate(new WebSearchEvidence.Citation(0,1,candidate.get().url(),title),work,domains);
        }catch(RuntimeException e){return Optional.empty();}
    }
    private String title(String canonical,Duration timeout){
        synchronized(cache){var e=cache.get(canonical);if(e!=null && e.expires().isAfter(Instant.now()))return e.title();}
        if(!concurrent.tryAcquire())return null;
        CompletableFuture<HttpResponse<byte[]>> future=null;
        try{
            synchronized(calls){long now=System.nanoTime();while(!calls.isEmpty()&&now-calls.peekFirst()>Duration.ofMinutes(1).toNanos())calls.removeFirst();
                if(calls.size()>=30)return null;calls.addLast(now);}
            URI uri=URI.create(canonical);if(testBase!=null)uri=URI.create(testBase+uri.getRawPath());
            var request=HttpRequest.newBuilder(uri).timeout(timeout).header("Accept","text/html").header("User-Agent","RecommendTitleCheck/1.0").GET().build();
            future=client.sendAsync(request,info->new TitleBody());
            var response=future.get(Math.max(1,timeout.toNanos()),TimeUnit.NANOSECONDS);
            if(response.statusCode()!=200 || !response.headers().firstValue("Content-Type").orElse("").toLowerCase(Locale.ROOT).startsWith("text/html"))return null;
            String html=StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(response.body())).toString();
            var matcher=TITLE.matcher(html);if(!matcher.find())return null;
            String title=entities(matcher.group(1));if(title.length()>300)return null;
            synchronized(cache){if(cache.size()>=128)cache.remove(cache.keySet().iterator().next());cache.put(canonical,new Entry(Instant.now().plusSeconds(600),title));}
            return title;
        }catch(InterruptedException e){Thread.currentThread().interrupt();return null;}
        catch(Exception e){return null;}
        finally{if(future!=null && !future.isDone())future.cancel(true);concurrent.release();}
    }
    private static String entities(String text){
        var pattern=Pattern.compile("&#(x[0-9a-fA-F]{1,6}|[0-9]{1,7});").matcher(text);var result=new StringBuffer();
        while(pattern.find()){
            String raw=pattern.group(1);int n=Integer.parseInt(raw.startsWith("x")?raw.substring(1):raw,raw.startsWith("x")?16:10);
            if(!Character.isValidCodePoint(n)||n>=0xD800&&n<=0xDFFF)throw new IllegalArgumentException();
            pattern.appendReplacement(result,java.util.regex.Matcher.quoteReplacement(new String(Character.toChars(n))));
        }
        pattern.appendTail(result);
        return result.toString().replace("&nbsp;","\u00a0").replace("&quot;","\"").replace("&#39;","'").replace("&lt;","<").replace("&gt;",">").replace("&amp;","&");
    }
    /** Stop receiving once the bounded head contains </title>; neither scripts nor the rest of a large page are needed. */
    private static final class TitleBody implements HttpResponse.BodySubscriber<byte[]> {
        final CompletableFuture<byte[]> body=new CompletableFuture<>();final ByteArrayOutputStream bytes=new ByteArrayOutputStream();Flow.Subscription subscription;
        public CompletionStage<byte[]> getBody(){return body;}
        public void onSubscribe(Flow.Subscription value){subscription=value;value.request(1);}
        public void onNext(List<ByteBuffer> buffers){
            for(var buffer:buffers){
                int length=Math.min(buffer.remaining(),MAX_BYTES-bytes.size());byte[] part=new byte[length];buffer.get(part);bytes.writeBytes(part);
                byte[] prefix=bytes.toByteArray();byte[] closing="</title>".getBytes(StandardCharsets.US_ASCII);
                for(int i=0;i<=prefix.length-closing.length;i++){
                    boolean match=true;for(int j=0;j<closing.length;j++)if(Character.toLowerCase((char)(prefix[i+j]&255))!=closing[j]){match=false;break;}
                    if(match){subscription.cancel();body.complete(Arrays.copyOf(prefix,i+closing.length));return;}
                }
                if(bytes.size()>=MAX_BYTES){subscription.cancel();body.completeExceptionally(new IllegalStateException("Title head limit"));return;}
            }
            subscription.request(1);
        }
        public void onError(Throwable error){body.completeExceptionally(error);}
        public void onComplete(){body.complete(bytes.toByteArray());}
    }
}
