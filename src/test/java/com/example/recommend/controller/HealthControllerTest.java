package com.example.recommend.controller;

import com.example.recommend.config.*;
import com.example.recommend.repository.UserRepository;
import java.sql.*;
import javax.sql.DataSource;
import org.junit.jupiter.api.*;
import org.springframework.boot.availability.*;
import org.springframework.context.annotation.*;
import org.springframework.mock.web.MockServletContext;
import org.springframework.security.web.FilterChainProxy;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.support.AnnotationConfigWebApplicationContext;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

class HealthControllerTest {
    @Configuration @EnableWebMvc
    @Import({SecurityConfig.class, JwtFilter.class, HealthController.class})
    static class Config {
        @Bean JwtUtil jwt() { return new JwtUtil("health-test-only-secret-at-least-32-bytes"); }
        @Bean UserRepository users() { return mock(UserRepository.class); }
        @Bean DataSource database() { return mock(DataSource.class); }
        @Bean ApplicationAvailability availability() { return mock(ApplicationAvailability.class); }
    }
    AnnotationConfigWebApplicationContext context;
    DataSource database;
    Connection connection;
    MockMvc mvc;
    @BeforeEach void setup() throws Exception {
        context=new AnnotationConfigWebApplicationContext();context.setServletContext(new MockServletContext());
        context.register(Config.class);context.refresh();
        mvc=MockMvcBuilders.webAppContextSetup(context).addFilters(context.getBean(FilterChainProxy.class)).build();
        database=context.getBean(DataSource.class);connection=mock(Connection.class);
        when(database.getConnection()).thenReturn(connection);when(connection.isValid(2)).thenReturn(true);
        when(context.getBean(ApplicationAvailability.class).getReadinessState()).thenReturn(ReadinessState.ACCEPTING_TRAFFIC);
    }
    @AfterEach void close() { context.close(); }
    @Test void anonymousReadyOnlyReturnsStatusAndClosesConnection() throws Exception {
        mvc.perform(get("/api/health/ready")).andExpect(status().isOk()).andExpect(content().json("{\"status\":\"UP\"}"));
        verify(connection).isValid(2);verify(connection).close();
    }
    @Test void invalidDatabaseIsUnavailable() throws Exception {
        when(connection.isValid(2)).thenReturn(false);
        mvc.perform(get("/api/health/ready")).andExpect(status().isServiceUnavailable()).andExpect(content().json("{\"status\":\"DOWN\"}"));
        verify(connection).close();
    }
    @Test void databaseErrorsNeverExposeConnectionDetails() throws Exception {
        when(database.getConnection()).thenThrow(new SQLException("PRIVATE CONNECTION DETAIL"));
        mvc.perform(get("/api/health/ready")).andExpect(status().isServiceUnavailable()).andExpect(content().string("{\"status\":\"DOWN\"}"));
    }
    @Test void startupAndShutdownRefuseTrafficBeforeProbingDatabase() throws Exception {
        when(context.getBean(ApplicationAvailability.class).getReadinessState()).thenReturn(ReadinessState.REFUSING_TRAFFIC);
        mvc.perform(get("/api/health/ready")).andExpect(status().isServiceUnavailable());
        verifyNoInteractions(database);
    }
    @Test void healthPermissionDoesNotOpenOtherMethodsOrAuthenticatedResources() throws Exception {
        mvc.perform(post("/api/health/ready")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/health/other")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/chat/rooms")).andExpect(status().isUnauthorized());
        verifyNoInteractions(database);
    }
}
