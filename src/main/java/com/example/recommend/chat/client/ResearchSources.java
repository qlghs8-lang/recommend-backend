package com.example.recommend.chat.client;

import java.net.URI;
import java.text.Normalizer;
import java.time.LocalDate;
import java.util.*;

/** Purpose-specific operator intersection. Chart data and community opinions never become catalog metadata. */
public final class ResearchSources {
    private ResearchSources(){}
    public static Set<String> domains(WebSearchRequest.Purpose purpose,List<String> operator){
        if(purpose==WebSearchRequest.Purpose.OTT_KR)return KoreanOttSources.domains(operator);
        var approved=WebSearchEvidence.allowedDomains(operator);var result=new LinkedHashSet<String>();
        var supported=purpose==WebSearchRequest.Purpose.TREND_KR?List.of("kobis.or.kr","kofic.or.kr","netflix.com"):List.of("pedia.watcha.com","namu.wiki");
        for(String host:supported)if(approved.stream().anyMatch(d->host.equals(d)||host.endsWith("."+d)))result.add(host);
        return Set.copyOf(result);
    }
    public static boolean eligible(WebSearchEvidence.Citation cite,WebSearchRequest.Purpose purpose,WebSearchRequest.OttWork work,Set<String> domains){
        try{
            URI uri=URI.create(cite.url());String host=uri.getHost();
            if(!"https".equals(uri.getScheme())||host==null||uri.getRawUserInfo()!=null||uri.getPort()!=-1||uri.getRawFragment()!=null||!uri.normalize().equals(uri))return false;
            host=host.toLowerCase(Locale.ROOT);String actual=host;
            if(domains.stream().noneMatch(d->actual.equals(d)||actual.equals("www."+d)))return false;
            String path=uri.getPath();if(path==null||path.matches("(?s).*[\\p{Cc}\\p{Cf}\\\\].*"))return false;
            if(purpose==WebSearchRequest.Purpose.REVIEW_KEYWORDS_KR){
                if(host.equals("namu.wiki"))return KoreanOttSources.candidate(cite,work,domains).isPresent();
                if(!host.equals("pedia.watcha.com")||uri.getRawQuery()!=null||!path.matches("/(?:ko|ko-KR)/contents/"+(work.media().equals("MOVIE")?"m":"t")+"[A-Za-z0-9]{5,20}/?"))return false;
                String title=Normalizer.normalize(cite.title(),Normalizer.Form.NFKC).replaceFirst("\\s*-\\s*왓챠피디아$","").strip();
                var year=java.util.regex.Pattern.compile("\\s*\\((\\d{4})\\)$").matcher(title);
                if(!year.find()||Integer.parseInt(year.group(1))!=LocalDate.parse(work.releaseDate()).getYear())return false;
                return normalized(title.substring(0,year.start())).equals(normalized(work.title()));
            }
            if(host.equals("www.netflix.com")||host.equals("netflix.com"))return uri.getRawQuery()==null&&path.matches("/tudum/top10/south-korea/"+(work.media().equals("MOVIE")?"films":"tv")+"(?:/\\d{4}-\\d{2}-\\d{2})?/?");
            if(!work.media().equals("MOVIE"))return false;
            if(host.equals("kobis.or.kr")||host.equals("www.kobis.or.kr")){
                if(path.equals("/kobis/business/mast/mvie/searchMovieDtl.do"))return uri.getRawQuery()!=null&&uri.getRawQuery().matches("movieCd=[0-9]{8}");
                return uri.getRawQuery()==null&&path.matches("/kobis/business/stat/boxs/find(?:Daily|Weekly)BoxOfficeList\\.do");
            }
            return (host.equals("kofic.or.kr")||host.equals("www.kofic.or.kr"))&&uri.getRawQuery()==null&&path.equals("/kofic/business/infm/introBoxOffice.do");
        }catch(RuntimeException e){return false;}
    }
    private static String normalized(String text){return Normalizer.normalize(text,Normalizer.Form.NFKC).replaceAll("[\\s\\p{Z}]+","").toLowerCase(Locale.ROOT);}
}
