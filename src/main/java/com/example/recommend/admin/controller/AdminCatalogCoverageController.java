package com.example.recommend.admin.controller;

import com.example.recommend.chat.service.CatalogCoverageService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

/** Uses the existing administrator policy; never an LLM tool or a public catalog endpoint. */
@RestController
@RequiredArgsConstructor
@RequestMapping("/api/admin/contents/coverage")
public class AdminCatalogCoverageController {
    private final CatalogCoverageService coverage;
    @GetMapping
    public CatalogCoverageService.Report inspect(@RequestParam(defaultValue="0") long afterId,@RequestParam(defaultValue="100") int limit){
        CatalogCoverageService.validate(afterId,limit);
        return coverage.inspect(afterId,limit);
    }
}
