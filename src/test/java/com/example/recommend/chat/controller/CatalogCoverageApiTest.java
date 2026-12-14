package com.example.recommend.chat.controller;

import com.example.recommend.admin.controller.AdminCatalogCoverageController;
import com.example.recommend.chat.service.CatalogCoverageService;
import com.example.recommend.config.*;
import com.example.recommend.domain.User;
import com.example.recommend.repository.UserRepository;
import org.junit.jupiter.api.*;
import org.springframework.context.annotation.*;
import org.springframework.web.context.support.AnnotationConfigWebApplicationContext;
import org.springframework.mock.web.MockServletContext;
import org.springframework.security.web.FilterChainProxy;
import org.springframework.test.web.servlet.*;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;
import java.time.Instant;
import java.util.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

class CatalogCoverageApiTest {
    @Configuration @EnableWebMvc @Import({SecurityConfig.class,JwtFilter.class,AdminCatalogCoverageController.class,com.example.recommend.exception.GlobalExceptionHandler.class})
    static class Config{
        @Bean JwtUtil jwt(){return new JwtUtil("coverage-test-only-secret-with-at-least-32-bytes");}
        @Bean UserRepository users(){return mock(UserRepository.class);}
        @Bean CatalogCoverageService coverage(){return mock(CatalogCoverageService.class);}
    }
    AnnotationConfigWebApplicationContext context;MockMvc mvc;JwtUtil jwt;CatalogCoverageService service;UserRepository users;
    @BeforeEach void start(){
        context=new AnnotationConfigWebApplicationContext();context.setServletContext(new MockServletContext());
        context.getEnvironment().getPropertySources().remove("systemEnvironment");context.getEnvironment().getPropertySources().remove("systemProperties");
        context.register(Config.class);context.refresh();mvc=MockMvcBuilders.webAppContextSetup(context).addFilters(context.getBean(FilterChainProxy.class)).build();
        jwt=context.getBean(JwtUtil.class);service=context.getBean(CatalogCoverageService.class);users=context.getBean(UserRepository.class);
        when(users.findByEmail("admin@example.invalid")).thenReturn(Optional.of(User.builder().id(7L).role("ADMIN").tokenVersion(2).build()));
        when(users.findByEmail("user@example.invalid")).thenReturn(Optional.of(User.builder().id(8L).role("USER").tokenVersion(2).build()));
    }
    @AfterEach void stop(){context.close();}
    String token(String email,long id){return "Bearer "+jwt.generateToken(email,id,2);}
    @Test void unauthenticatedOrdinaryUserAndRevokedAdminCannotInspect(){
        assertStatus(401,null);assertStatus(403,token("user@example.invalid",8));
        when(users.findByEmail("admin@example.invalid")).thenReturn(Optional.of(User.builder().id(7L).role("ADMIN").tokenVersion(3).build()));
        assertStatus(401,token("admin@example.invalid",7));verifyNoInteractions(service);
    }
    void assertStatus(int expected,String authorization){
        try{var request=get("/api/admin/contents/coverage");if(authorization!=null)request.header("Authorization",authorization);mvc.perform(request).andExpect(status().is(expected));}
        catch(Exception e){throw new AssertionError(e);}
    }
    @Test void authorizedAdminGetsBoundedAggregateThroughExistingSecurity()throws Exception{
        var report=new CatalogCoverageService.Report(1,"BOUNDED_CATALOG_PAGE",Instant.EPOCH,0,0,2,false,null,"UNKNOWN_NO_SOURCE_TIMESTAMP",
                Map.of(),Map.of(),Map.of(),Map.of(),Map.of(),new CatalogCoverageService.CacheWindow(null,null),new CatalogCoverageService.ImportWindow(0,0,null,null),List.of());
        when(service.inspect(0,2)).thenReturn(report);
        mvc.perform(get("/api/admin/contents/coverage").param("limit","2").header("Authorization",token("admin@example.invalid",7)))
                .andExpect(status().isOk()).andExpect(jsonPath("$.scope").value("BOUNDED_CATALOG_PAGE")).andExpect(jsonPath("$.inspected").value(0)).andExpect(jsonPath("$.rows").doesNotExist());
        verify(service).inspect(0,2);verifyNoMoreInteractions(service);
    }
    @Test void invalidScopeAndWriteMethodsNeverReachInspection()throws Exception{
        for(String query:List.of("?limit=0","?limit=101","?afterId=-1","?limit=not-a-number"))
            mvc.perform(get("/api/admin/contents/coverage"+query).header("Authorization",token("admin@example.invalid",7))).andExpect(status().isBadRequest());
        mvc.perform(post("/api/admin/contents/coverage").header("Authorization",token("admin@example.invalid",7))).andExpect(status().isMethodNotAllowed());verifyNoInteractions(service);
    }
}
