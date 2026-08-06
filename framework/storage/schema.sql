PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

-- One row per terminal outcome, success or final failure. Raw request and response are stored
-- verbatim and parsed later: nothing is ever parsed destructively at write time.
CREATE TABLE IF NOT EXISTS calls (
    call_id           TEXT PRIMARY KEY,
    experiment_id     TEXT NOT NULL,
    arm               TEXT NOT NULL,
    tier              INTEGER NOT NULL,
    subject_id        TEXT NOT NULL,
    prompt_id         TEXT NOT NULL,
    dimensions        TEXT NOT NULL,   -- json, queried with json_extract
    run               INTEGER NOT NULL,
    params            TEXT NOT NULL,   -- json
    prompt_hash       TEXT NOT NULL,
    request           TEXT,            -- json
    response          TEXT,            -- json
    text              TEXT,
    prompt_tokens     INTEGER DEFAULT 0,
    completion_tokens INTEGER DEFAULT 0,
    total_tokens      INTEGER DEFAULT 0,
    reasoning_tokens  INTEGER DEFAULT 0,
    cost              REAL    DEFAULT 0,
    provider          TEXT,
    model_version     TEXT,
    generation_id     TEXT,
    latency_ms        INTEGER DEFAULT 0,
    status            INTEGER DEFAULT 0,
    attempts          INTEGER DEFAULT 1,
    -- 'length' means the model ran out of budget mid-answer. Never treat those rows as valid data:
    -- a truncated list looks exactly like a short one, and would be analysed as low salience.
    finish_reason     TEXT,
    error             TEXT,
    created_at        TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_calls_exp      ON calls (experiment_id);
CREATE INDEX IF NOT EXISTS idx_calls_exp_arm  ON calls (experiment_id, arm);
CREATE INDEX IF NOT EXISTS idx_calls_exp_subj ON calls (experiment_id, subject_id);
CREATE INDEX IF NOT EXISTS idx_calls_err      ON calls (experiment_id, error);

-- Same rows, filtered. A view rather than a second table: duplicating the data would just be
-- another thing to keep in sync.
CREATE VIEW IF NOT EXISTS dead_letters AS
SELECT call_id, experiment_id, arm, tier, subject_id, prompt_id, dimensions,
       run, attempts, status, error, created_at
FROM calls
WHERE error IS NOT NULL;

CREATE TABLE IF NOT EXISTS runs (
    run_uid       TEXT PRIMARY KEY,
    experiment_id TEXT NOT NULL,
    tiers         TEXT,
    started_at    TEXT NOT NULL,
    finished_at   TEXT,
    note          TEXT
);
