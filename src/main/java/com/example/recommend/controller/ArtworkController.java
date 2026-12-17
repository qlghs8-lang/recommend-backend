package com.example.recommend.controller;

import com.example.recommend.service.ContentService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.regex.Pattern;

@RestController
@RequiredArgsConstructor
public class ArtworkController {
    private final ContentService contentService;
    private static final Pattern PUBLIC_IMAGE = Pattern.compile(
            "https://image[.]tmdb[.]org/t/p/(original|w[0-9]+)/[a-zA-Z0-9_-]+[.](jpg|png|webp)");

    public record Artwork(String backdropUrl, String posterUrl) {}

    private static String image(String url) {
        return url != null && PUBLIC_IMAGE.matcher(url).matches() ? url : null;
    }

    @GetMapping("/public/artwork")
    public List<Artwork> artwork() {
        return contentService.getTrending(20).stream()
                .map(c -> new Artwork(image(c.getBackdropUrl()), image(c.getPosterUrl())))
                .filter(a -> a.backdropUrl() != null || a.posterUrl() != null)
                .toList();
    }
}
