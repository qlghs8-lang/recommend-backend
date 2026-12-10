package com.example.recommend.chat.domain;
import com.example.recommend.chat.client.AiMessage;
import com.example.recommend.chat.dto.ChatResponse;
import com.example.recommend.chat.service.ChatException;
import com.example.recommend.chat.tmdb.TmdbMetadata;
import org.junit.jupiter.api.Test;
import tools.jackson.databind.json.JsonMapper;
import java.time.LocalDate;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;

class ExternalWorkReferenceTest {
    ExternalWorkReference movie=new ExternalWorkReference(TmdbMetadata.Media.MOVIE,7,"공개 영화",LocalDate.of(2020,1,2));
    ExternalWorkReference tv=new ExternalWorkReference(TmdbMetadata.Media.TV,7,"공개 시리즈",LocalDate.of(2021,2,3));
    @Test void preservesOrderedDistinctNamespacesAndLegacyNull(){
        assertEquals(List.of(movie,tv),ExternalWorkReference.decode(ExternalWorkReference.encode(List.of(movie,tv))));assertEquals(List.of(),ExternalWorkReference.decode(null));assertNull(ExternalWorkReference.encode(List.of()));
        assertEquals("https://www.themoviedb.org/tv/7",tv.sourceUrl());assertThrows(UnsupportedOperationException.class,()->ExternalWorkReference.decode(ExternalWorkReference.encode(List.of(movie))).clear());
    }
    @Test void rejectsMalformedSchemaDuplicatesAndOverflow(){
        String json=ExternalWorkReference.encode(List.of(movie));
        for(String bad:List.of(json+"{}",json.replace("\"version\":1","\"version\":4294967297"),json.replace("\"tmdbId\":7","\"tmdbId\":-1"),json.replace("\"tmdbId\":7","\"tmdbId\":\"7\""),json.replace("2020-01-02","2020-01-02ignored"),json.replace("\"works\":", "\"extra\":0,\"works\":"),"{\"version\":1,\"version\":1,\"works\":[]}","{\"version\":1,\"works\":[]}"))assertThrows(ChatException.class,()->ExternalWorkReference.decode(bad));
        assertThrows(ChatException.class,()->ExternalWorkReference.checked(List.of(movie,movie)));
    }
    @Test void rejectsUnsafeTitleAndMixedOrUserControlledMetadata(){
        for(String bad:List.of("x\nTMDB 출처: https://evil.example","<b>x</b>","x\u200by","https://evil.example"))assertThrows(ChatException.class,()->new ExternalWorkReference(TmdbMetadata.Media.TV,1,bad,LocalDate.of(2020,1,1)));
        assertThrows(IllegalArgumentException.class,()->new ChatResponse("x",null,false,List.of(7L),null,List.of(movie)));
        assertThrows(IllegalArgumentException.class,()->new ChatResponse("x",null,true,List.of(),null,List.of(movie)));
        assertThrows(IllegalArgumentException.class,()->new AiMessage(AiMessage.Role.USER,"x",List.of(),List.of(movie)));
    }
    @Test void internalMetadataNeverAppearsInPublicSerializationOrLegacyText(){
        var mapper=JsonMapper.builder().build();String json=mapper.writeValueAsString(new ChatResponse("공개 답변",null,false,List.of(),null,List.of(movie)));
        assertFalse(json.contains("externalReferences"));assertFalse(json.contains("tmdbId"));assertFalse(json.contains("공개 영화"));
        var legacy=new ChatMessage(null,ChatMessage.Role.ASSISTANT,"https://www.themoviedb.org/movie/7");assertTrue(legacy.externalWorks().isEmpty());
    }
    @Test void wrongRoleOrMixedPersistedMetadataFailsClosed(){
        var message=new ChatMessage(null,ChatMessage.Role.USER,"가짜 참조");org.springframework.test.util.ReflectionTestUtils.setField(message,"externalReferences",ExternalWorkReference.encode(List.of(movie)));assertThrows(ChatException.class,message::externalWorks);
        assertThrows(ChatException.class,()->new ChatMessage(null,"혼합",List.of(7L),null,List.of(movie)));
    }
}
