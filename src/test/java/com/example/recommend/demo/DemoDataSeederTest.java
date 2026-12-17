package com.example.recommend.demo;

import com.example.recommend.domain.User;
import com.example.recommend.repository.*;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.context.annotation.AnnotationConfigApplicationContext;
import org.springframework.security.crypto.password.PasswordEncoder;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class DemoDataSeederTest {
    @Test void emptyDatabaseReceivesOnlySyntheticNonAdminAccountsAndCatalogOnce() {
        var users=mock(UserRepository.class);var contents=mock(ContentRepository.class);var passwords=mock(PasswordEncoder.class);
        when(users.count()).thenReturn(0L,2L);when(contents.count()).thenReturn(0L);
        when(passwords.encode(anyString())).thenReturn("hashed-fixture");
        var seed=new DemoDataSeeder(users,contents,passwords,"SyntheticDemoPassword123");seed.run();seed.run();
        var accounts=ArgumentCaptor.forClass(User.class);verify(users,times(2)).save(accounts.capture());
        assertEquals(java.util.List.of("demo@example.invalid","other@example.invalid"),accounts.getAllValues().stream().map(User::getEmail).toList());
        assertTrue(accounts.getAllValues().stream().allMatch(u->u.getPassword().equals("hashed-fixture")&&u.getRole().equals("USER")));
        verify(contents,times(1)).saveAll(argThat(values -> {
            var list=new java.util.ArrayList<com.example.recommend.domain.Content>();values.forEach(list::add);
            return list.size()==3&&list.stream().allMatch(c->c.getTitle().startsWith("데모:")&&c.getOverview().startsWith("합성 데모"));
        }));
    }
    @Test void existingAccountsOrCatalogAreNeverOverwritten() {
        for(boolean existingAccount: new boolean[]{true,false}) {
            var users=mock(UserRepository.class);var contents=mock(ContentRepository.class);var passwords=mock(PasswordEncoder.class);
            when(users.count()).thenReturn(existingAccount?1L:0L);when(contents.count()).thenReturn(1L);
            new DemoDataSeeder(users,contents,passwords,"SyntheticDemoPassword123").run();
            verify(users,never()).save(any());verify(contents,never()).saveAll(any());verifyNoInteractions(passwords);
        }
    }
    @Test void ordinaryApplicationDoesNotLoadDemoSeederOrRequireDemoCredentials() {
        try(var context=new AnnotationConfigApplicationContext()) {
            context.register(DemoDataSeeder.class);context.refresh();
            assertTrue(context.getBeansOfType(DemoDataSeeder.class).isEmpty());
        }
    }
    @Test void demoProfileRequiresItsOwnNonemptyPassword() {
        assertThrows(IllegalArgumentException.class,()->new DemoDataSeeder(null,null,null,""));
    }
}
