-- UNAPPLIED. Native metadata duration provenance; owned-schema dry-run only.
CREATE TABLE `catalog_metadata_runtime_enrichments` (
 content_id BIGINT NOT NULL PRIMARY KEY,
 target_field VARCHAR(32) NOT NULL,
 minutes INT NOT NULL,
 source_sha CHAR(64) NOT NULL,
 release_sha CHAR(64) NOT NULL,
 evidence JSON NOT NULL,
 applied_at DATETIME(6) NOT NULL,
 KEY ix_mdr_source(source_sha), KEY ix_mdr_release(release_sha),
 FOREIGN KEY(content_id) REFERENCES contents(id) ON DELETE CASCADE,
 FOREIGN KEY(source_sha) REFERENCES catalog_metadata_sources(row_sha) ON DELETE CASCADE,
 FOREIGN KEY(release_sha) REFERENCES catalog_metadata_release_candidates(release_sha),
 CHECK(minutes BETWEEN 1 AND 1440),
 CHECK(target_field IN ('runtime_minutes','episode_runtime_minutes'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
