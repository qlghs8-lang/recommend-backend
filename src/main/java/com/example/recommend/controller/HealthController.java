package com.example.recommend.controller;

import java.sql.SQLException;
import javax.sql.DataSource;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.boot.availability.ApplicationAvailability;
import org.springframework.boot.availability.ReadinessState;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

/** Public readiness only: no configuration, catalog, account or provider information. */
@RestController
@RequiredArgsConstructor
public class HealthController {
    private final DataSource database;
    private final ObjectProvider<ApplicationAvailability> availability;
    public record Health(String status) { }

    @GetMapping("/api/health/ready")
    public ResponseEntity<Health> ready() {
        var application = availability.getIfAvailable();
        if (application != null && application.getReadinessState() != ReadinessState.ACCEPTING_TRAFFIC) return down();
        try (var connection = database.getConnection()) {
            return connection.isValid(2) ? ResponseEntity.ok(new Health("UP")) : down();
        } catch (SQLException | RuntimeException error) { return down(); }
    }
    private ResponseEntity<Health> down() {
        return ResponseEntity.status(503).body(new Health("DOWN"));
    }
}
