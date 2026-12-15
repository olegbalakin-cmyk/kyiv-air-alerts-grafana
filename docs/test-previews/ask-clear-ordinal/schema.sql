-- Private D1 journal; never publish or commit real records to Git.
CREATE TABLE IF NOT EXISTS ask_journal (
  receipt_hash TEXT PRIMARY KEY NOT NULL CHECK(length(receipt_hash)=64),
  created_at INTEGER NOT NULL,
  question TEXT NOT NULL CHECK(length(question)<=500),
  redacted INTEGER NOT NULL CHECK(redacted IN (0,1)),
  model TEXT NOT NULL,
  app_version TEXT NOT NULL,
  operation TEXT,
  interpretation_status TEXT NOT NULL CHECK(interpretation_status IN ('planned','unsupported','model_error','invalid_plan')),
  report_status TEXT CHECK(report_status IN ('answered','unsupported','coverage_gap','data_error','render_error','service_error')),
  answer TEXT CHECK(length(answer)<=12000),
  data_release TEXT,
  data_generated_at TEXT,
  language TEXT CHECK(language IN ('uk','en')),
  reported_at INTEGER,
  feedback INTEGER CHECK(feedback IN (-1,1)),
  feedback_at INTEGER
);
CREATE INDEX IF NOT EXISTS ask_journal_created ON ask_journal(created_at);

CREATE TABLE IF NOT EXISTS ask_journal_maintenance (
  singleton INTEGER PRIMARY KEY CHECK(singleton=1),
  last_purge_at INTEGER NOT NULL,
  deleted_rows INTEGER NOT NULL,
  expired_remaining INTEGER NOT NULL
);
