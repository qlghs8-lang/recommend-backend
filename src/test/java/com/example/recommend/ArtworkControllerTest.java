package com.example.recommend;

import com.example.recommend.controller.ArtworkController;
import com.example.recommend.domain.Content;
import com.example.recommend.service.ContentService;
import java.util.List;
import org.junit.jupiter.api.Test;
import static org.mockito.Mockito.*;
import static org.junit.jupiter.api.Assertions.assertEquals;

class ArtworkControllerTest {
    @Test void onlyPublicCatalogImagesFromTopTwenty() {
        var service = mock(ContentService.class);
        String poster = "https://image.tmdb.org/t/p/w500/abc.jpg";
        when(service.getTrending(20)).thenReturn(List.of(
                Content.builder().posterUrl(poster).backdropUrl("/uploads/private").build(),
                Content.builder().posterUrl(poster + "?query=1").build()));
        assertEquals(List.of(new ArtworkController.Artwork(null, poster)),
                new ArtworkController(service).artwork());
    }
}
