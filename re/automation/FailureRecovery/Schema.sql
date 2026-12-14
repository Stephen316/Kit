CREATE TABLE IF NOT EXISTS failure_cache (cache_key TEXT PRIMARY KEY, stage TEXT NOT NULL, revision TEXT NOT NULL, input_sha256 TEXT NOT NULL, artifact TEXT NOT NULL, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS failure_occurrences (occurrence TEXT PRIMARY KEY, cluster TEXT NOT NULL, artifact TEXT NOT NULL, input_sha256 TEXT NOT NULL, input_bytes INTEGER NOT NULL, seconds REAL NOT NULL, saved_seconds REAL NOT NULL, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS failure_clusters (cluster TEXT PRIMARY KEY, signature TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('open','handled')), representative TEXT NOT NULL, representative_bytes INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS native_capture_seals (seal TEXT PRIMARY KEY, capture_job TEXT NOT NULL, bundle_role TEXT NOT NULL, validator TEXT NOT NULL, artifact TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS failure_replays (request TEXT PRIMARY KEY, cluster TEXT NOT NULL, revision TEXT NOT NULL, jobs TEXT NOT NULL, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS failure_replay_jobs (job TEXT PRIMARY KEY, seal TEXT NOT NULL);
