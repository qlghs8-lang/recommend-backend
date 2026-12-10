package com.example.recommend.chat.client;

import java.net.URI;
import java.text.Normalizer;
import java.time.LocalDate;
import java.util.*;
import java.util.regex.Pattern;

/** Bounded KR title-page policy; normalization never establishes playback entitlement or edition identity. */
public final class KoreanOttSources {
    private KoreanOttSources() { }
    public record Candidate(String provider, String url, boolean yearPresent, boolean official) { }
    /** Safe first-failure codes only. Never put retrieved titles, URLs, query values or user data in reasons. */
    public enum Reason {
        ACCEPTED, INVALID_CITATION, UNSAFE_TITLE, INVALID_URL, UNSAFE_URL, DOMAIN_NOT_ALLOWED,
        UNSAFE_PATH, REGION_MISMATCH, PAGE_OR_MEDIA_MISMATCH, ARTICLE_TITLE_MISMATCH,
        QUERY_NOT_ALLOWED, YEAR_MISMATCH, TITLE_MISMATCH
    }
    public record Assessment(Optional<Candidate> candidate, Reason reason) { }
    public enum QueryIssue { NONE, UNKNOWN_KEY, DUPLICATE_KEY, UNSAFE_VALUE, UNSUPPORTED_ACTION, REDIRECT_KEY, SECONDARY_QUERY, LIMIT }
    private static final Set<String> TRACKING_KEYS=Set.of("utm_source","utm_medium","utm_campaign","utm_term","utm_content");
    public static Set<String> domains(List<String> operatorDomains) {
        if (operatorDomains == null || operatorDomains.isEmpty()) return Set.of();
        var approved = WebSearchEvidence.allowedDomains(operatorDomains);
        var result = new LinkedHashSet<String>();
        for (String host : List.of("www.netflix.com", "tv.apple.com", "namu.wiki")) {
            for (String allowed : approved) if (host.equals(allowed) || host.endsWith("."+allowed)) {
                result.add(host.equals("www.netflix.com") && allowed.equals("netflix.com") ? "netflix.com" : host); break;
            }
        }
        return Collections.unmodifiableSet(result);
    }
    public static Optional<Candidate> candidate(WebSearchEvidence.Citation cite, WebSearchRequest.OttWork work, Set<String> domains) {
        return assess(cite,work,domains).candidate();
    }
    public static Assessment assess(WebSearchEvidence.Citation cite, WebSearchRequest.OttWork work, Set<String> domains) {
        try {
            if (cite == null || cite.url() == null || cite.url().length()>2048 || cite.title() == null || cite.title().isBlank()
                    || cite.title().length()>300 || work==null || domains==null) return rejected(Reason.INVALID_CITATION);
            // Only standalone boundary LRM/RLM presentation marks are removed. Interior or other controls stay invalid.
            String title=boundaryMarks(Normalizer.normalize(cite.title(),Normalizer.Form.NFKC));
            if(title.matches("(?s).*[\\p{Cc}\\p{Cf}].*"))return rejected(Reason.UNSAFE_TITLE);
            URI uri;
            try { uri=URI.create(cite.url()); } catch(IllegalArgumentException e) { return rejected(Reason.INVALID_URL); }
            String host=uri.getHost();
            if (!"https".equals(uri.getScheme()) || host==null || uri.getRawUserInfo()!=null || uri.getPort()!=-1
                    || uri.getRawFragment()!=null || !uri.normalize().equals(uri)) return rejected(Reason.UNSAFE_URL);
            host=host.toLowerCase(Locale.ROOT);final String checkedHost=host;
            if(domains.stream().noneMatch(d -> checkedHost.equals(d)||checkedHost.endsWith("."+d)))return rejected(Reason.DOMAIN_NOT_ALLOWED);
            String path=uri.getPath(), provider; boolean official=true;
            if(path==null || path.matches("(?s).*[\\p{Cc}\\p{Cf}].*")
                    || uri.getRawPath().matches("(?i).*(?:%2f|%5c|%2e|%25).*"))return rejected(Reason.UNSAFE_PATH);
            if ((host.equals("www.netflix.com") || host.equals("netflix.com"))) {
                if(!path.startsWith("/kr/"))return rejected(Reason.REGION_MISMATCH);
                if(!path.matches("/kr/title/[0-9]{1,12}/?"))return rejected(Reason.PAGE_OR_MEDIA_MISMATCH);
                provider="넷플릭스";
            } else if (host.equals("tv.apple.com")) {
                if(!path.startsWith("/kr/"))return rejected(Reason.REGION_MISMATCH);
                if(!path.matches("/kr/"+(work.media().equals("MOVIE")?"movie":"(?:show|tv-show)")
                    +"/[^/\\\\?#]{1,600}/umc\\.cmc\\.[A-Za-z0-9]{5,80}/?"))
                    return rejected(Reason.PAGE_OR_MEDIA_MISMATCH);
                provider="Apple TV";
            }
            else if (host.equals("namu.wiki") && path.startsWith("/w/") && path.length()<1000) {
                String page=path.substring(3);
                if(page.contains("/") || page.contains(":"))return rejected(Reason.UNSAFE_PATH);
                if(work.media().equals("TV") && page.endsWith("(영화)"))return rejected(Reason.PAGE_OR_MEDIA_MISMATCH);
                page=page.replaceFirst("\\((?:영화|드라마|애니메이션|TV 시리즈)\\)$","");
                if(!normalized(page).equals(normalized(work.title())))return rejected(Reason.ARTICLE_TITLE_MISMATCH);
                provider="나무위키";official=false;
            }
            else return rejected(Reason.PAGE_OR_MEDIA_MISMATCH);
            if(queryIssue(uri.getRawQuery(),host,official)!=QueryIssue.NONE)return rejected(Reason.QUERY_NOT_ALLOWED);
            title=title.replaceFirst("(?i)\\s*(?:\\|\\s*(?:넷플릭스(?: 공식 사이트)?|Netflix(?: Official Site)?)| - Apple TV(?: \\(KR\\))?| - 나무위키)$","");
            if(!official)title=title.replaceFirst("\\((?:영화|드라마|애니메이션|TV 시리즈)\\)$","");
            title=title.replaceFirst("(?i)^Watch\\s+","").replaceFirst("\\s+보기$","");
            var year=Pattern.compile("\\s*\\((\\d{4})\\)$").matcher(title);boolean dated=year.find();
            if(dated) {
                if(Integer.parseInt(year.group(1))!=LocalDate.parse(work.releaseDate()).getYear()) return rejected(Reason.YEAR_MISMATCH);
                title=title.substring(0,year.start());
            }
            if(!normalized(title).equals(normalized(work.title())))return rejected(Reason.TITLE_MISMATCH);
            // Drop only approved presentation/tracking queries. Keep the exact reviewed host, region and work path.
            String rawPath=uri.getRawPath();if(official && rawPath.endsWith("/"))rawPath=rawPath.substring(0,rawPath.length()-1);
            String canonical=URI.create("https://"+host+rawPath).toASCIIString();
            return new Assessment(Optional.of(new Candidate(provider,canonical,dated,official)),Reason.ACCEPTED);
        } catch(RuntimeException e) { return rejected(Reason.INVALID_CITATION); }
    }
    private static Assessment rejected(Reason reason) { return new Assessment(Optional.empty(),reason); }
    private static String boundaryMarks(String value) {
        value=value.strip();
        while(!value.isEmpty() && (value.charAt(0)=='\u200e' || value.charAt(0)=='\u200f'))value=value.substring(1).strip();
        while(!value.isEmpty() && (value.charAt(value.length()-1)=='\u200e' || value.charAt(value.length()-1)=='\u200f'))value=value.substring(0,value.length()-1).strip();
        return value;
    }
    public static QueryIssue queryIssue(WebSearchEvidence.Citation citation){
        try{var uri=URI.create(citation.url());return queryIssue(uri.getRawQuery(),uri.getHost(),!"namu.wiki".equals(uri.getHost()));}
        catch(RuntimeException e){return QueryIssue.UNSAFE_VALUE;}
    }
    private static QueryIssue queryIssue(String query,String host,boolean official) {
        if(query==null)return QueryIssue.NONE;
        if(!official)return QueryIssue.SECONDARY_QUERY;
        if(query.isEmpty() || query.length()>512)return QueryIssue.LIMIT;
        String[] pairs=query.split("&",-1);if(pairs.length>6)return QueryIssue.LIMIT;
        var seen=new HashSet<String>();
        QueryIssue issue=QueryIssue.NONE;
        for(String pair:pairs) {
            int eq=pair.indexOf('=');if(eq<1)return QueryIssue.UNSAFE_VALUE;
            String key=pair.substring(0,eq),value=pair.substring(eq+1);
            if(!seen.add(key))return QueryIssue.DUPLICATE_KEY;
            if(!value.matches("[A-Za-z0-9._~-]{1,128}"))return QueryIssue.UNSAFE_VALUE;
            if(Set.of("next","redirect","returnurl","url","continue").contains(key.toLowerCase(Locale.ROOT)))return QueryIssue.REDIRECT_KEY;
            if(TRACKING_KEYS.contains(key))continue;
            if("tv.apple.com".equals(host) && key.equals("l") && Set.of("ko","ko-KR").contains(value))continue;
            if(Set.of("www.netflix.com","netflix.com").contains(host) && Set.of("trackId","trkid").contains(key) && value.matches("[0-9]{1,20}"))continue;
            if("tv.apple.com".equals(host) && key.equals("action")){
                if(!value.equals("play"))issue=QueryIssue.UNSUPPORTED_ACTION;
                continue;
            }
            if(issue==QueryIssue.NONE)issue=QueryIssue.UNKNOWN_KEY;
        }
        return issue;
    }
    private static String normalized(String value) {
        return Normalizer.normalize(value,Normalizer.Form.NFKC).toLowerCase(Locale.ROOT).replaceAll("[\\s\\p{Z}]+","");
    }
}
