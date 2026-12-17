package com.example.recommend.demo;

import com.example.recommend.domain.Content;
import com.example.recommend.domain.User;
import com.example.recommend.repository.ContentRepository;
import com.example.recommend.repository.UserRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import java.time.LocalDate;
import java.util.List;

/** Explicit demo profile and empty database only. Never imports real accounts or catalog data. */
@Component
@Profile("demo")
public class DemoDataSeeder implements CommandLineRunner {
    private final UserRepository users;
    private final ContentRepository contents;
    private final PasswordEncoder passwords;
    private final String password;
    public DemoDataSeeder(UserRepository users, ContentRepository contents, PasswordEncoder passwords,
            @Value("${app.demo.password}") String password) {
        if (password == null || !password.matches("[a-zA-Z0-9]{16,72}"))
            throw new IllegalArgumentException("Demo profile requires a separate demo password");
        this.users=users;this.contents=contents;this.passwords=passwords;this.password=password;
    }
    @Override @Transactional
    public void run(String... args) {
        if (users.count() != 0 || contents.count() != 0) return;
        for (String name : List.of("demo", "other")) users.save(User.builder()
                .email(name + "@example.invalid").nickname("Demo " + name).password(passwords.encode(password))
                .onboardingDone(true).preferredGenres("Science Fiction,Drama").build());
        contents.saveAll(List.of(
                movie("데모: 우주 우편선", "Science Fiction", "합성 데모 작품입니다. 우주 우편선의 승무원이 먼 행성에 편지를 배달합니다.", 95),
                movie("데모: 작은 영화관", "Drama", "합성 데모 작품입니다. 마을 주민들이 오래된 영화관을 다시 엽니다.", 110),
                Content.builder().type("TV").title("데모: 정원 일기").genres("Drama")
                        .overview("합성 데모 시리즈입니다. 이웃들이 작은 정원을 함께 가꿉니다.")
                        .episodeRuntimeMinutes(25).releaseDate(LocalDate.of(2026,1,1))
                        .rating(0.0).ratingCount(0L).viewCount(0L).build()));
    }
    private Content movie(String title, String genre, String overview, int minutes) {
        return Content.builder().type("MOVIE").title(title).genres(genre).overview(overview).runtimeMinutes(minutes)
                .releaseDate(LocalDate.of(2026,1,1)).rating(0.0).ratingCount(0L).viewCount(0L).build();
    }
}
