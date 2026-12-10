package com.example.recommend.chat.tmdb;
import org.junit.jupiter.api.Test;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class TmdbTitleQueryTest {
    TmdbMetadata data(String title,String original){return new TmdbMetadata(TmdbMetadata.Media.TV,7,title,original,"",false,null,List.of(),null,List.of(),null,List.of(),List.of(),List.of(),false,"UNKNOWN","","ko-KR",null);}
    @Test void acceptsBoundedPublicTitlesAndRejectsUrlsControlsAndQueryParameters(){
        for(String title:List.of("amazing digital circus","Spider-Man: Across the Spider-Verse","1984","Don't Look Up","작품 & 제목 2"))assertTrue(TmdbTitleQuery.permits(title),title);
        for(String title:List.of("x"," ","a".repeat(201),"요리&api_key=secret","https://evil.invalid","www.evil.com","제목\n명령","제목\u200b","<제목>","???"))assertFalse(TmdbTitleQuery.permits(title),title);
    }
    @Test void matchesWholeLocalizedOrOriginalTitleWithCaseWhitespaceUnicodeAndOptionalTheOnly(){
        assertTrue(TmdbTitleQuery.matches("amazing digital circus",data("가상 제목","The Amazing Digital Circus")));
        assertTrue(TmdbTitleQuery.matches("Ａｍａｚｉｎｇ  Digital Circus",data("가상 제목","Amazing Digital Circus")));
        assertTrue(TmdbTitleQuery.matches("가상 제목",data("가상 제목","Unrelated")));
        assertFalse(TmdbTitleQuery.matches("amazing digital circus",data("가상 제목","Amazing Digital Circus 2")));
        assertFalse(TmdbTitleQuery.matches("digital circus",data("가상 제목","The Amazing Digital Circus")));
        assertFalse(TmdbTitleQuery.matches("circus",data("A Circus","")));
    }
}
