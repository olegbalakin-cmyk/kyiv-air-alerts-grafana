CREATE TABLE IF NOT EXISTS ask_attempts (
 request_id TEXT PRIMARY KEY NOT NULL CHECK(length(request_id)=32),
 created_at INTEGER NOT NULL,
 finished_at INTEGER,
 question TEXT NOT NULL CHECK(length(question)<=500),
 redacted INTEGER NOT NULL CHECK(redacted IN (0,1)),
 stage TEXT NOT NULL CHECK(stage IN ('accepted','planned','unsupported','model_error','model_timeout','invalid_plan','server_error')),
 receipt_hash TEXT CHECK(receipt_hash IS NULL OR length(receipt_hash)=64)
);
CREATE INDEX IF NOT EXISTS ask_attempts_created ON ask_attempts(created_at);
