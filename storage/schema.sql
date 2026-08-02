-- ============================================================
-- Blinkit Discovery Engine — SQLite Schema
-- ============================================================

PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

-- ── Raw Reviews ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS raw_reviews (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    source          TEXT NOT NULL,          -- 'play_store' | 'reddit' | 'product' | 'social'
    external_id     TEXT UNIQUE,            -- original review/post ID
    text            TEXT NOT NULL,
    rating          REAL,                   -- 1-5 for store reviews, NULL for social
    author          TEXT,
    date            TEXT,                   -- ISO 8601
    url             TEXT,
    raw_json        TEXT,                   -- full original payload
    ingested_at     TEXT DEFAULT (datetime('now')),
    language        TEXT DEFAULT 'en'
);

-- ── Processed Reviews ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS processed_reviews (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    raw_id          INTEGER NOT NULL REFERENCES raw_reviews(id),
    clean_text      TEXT NOT NULL,
    tokens          TEXT,                   -- JSON array of tokens
    keywords        TEXT,                   -- JSON array of (keyword, score) pairs
    bigrams         TEXT,                   -- JSON array
    sentiment_label TEXT,                   -- 'POSITIVE' | 'NEGATIVE' | 'NEUTRAL'
    sentiment_score REAL,                   -- -1.0 to 1.0
    entities        TEXT,                   -- JSON array of {text, label}
    categories_mentioned TEXT,              -- JSON array of Blinkit categories mentioned
    word_count      INTEGER,
    processed_at    TEXT DEFAULT (datetime('now'))
);

-- ── Aspect Sentiments ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS aspect_sentiments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    processed_id    INTEGER NOT NULL REFERENCES processed_reviews(id),
    aspect          TEXT NOT NULL,          -- e.g. 'delivery', 'price', 'discovery'
    sentiment_label TEXT,
    sentiment_score REAL,
    evidence_snippet TEXT                   -- the sentence that triggered this
);

-- ── Embeddings ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS embeddings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    processed_id    INTEGER NOT NULL REFERENCES processed_reviews(id) UNIQUE,
    vector          BLOB NOT NULL,          -- numpy array serialized as bytes
    model_name      TEXT DEFAULT 'all-MiniLM-L6-v2',
    created_at      TEXT DEFAULT (datetime('now'))
);

-- ── Topics / Themes ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS topics (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id        INTEGER NOT NULL,       -- BERTopic topic number (-1 = outlier)
    label           TEXT,                   -- auto-generated label
    top_words       TEXT,                   -- JSON array of top words
    doc_count       INTEGER,
    avg_sentiment   REAL,
    research_question TEXT,                 -- Q1-Q8 mapping
    coherence_score REAL,
    run_id          TEXT,                   -- pipeline run identifier
    created_at      TEXT DEFAULT (datetime('now'))
);

-- ── Review → Topic Assignments ───────────────────────────────
CREATE TABLE IF NOT EXISTS review_topics (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    processed_id    INTEGER NOT NULL REFERENCES processed_reviews(id),
    topic_id        INTEGER NOT NULL,
    probability     REAL,
    UNIQUE(processed_id, topic_id)
);

-- ── Generated Insights ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS insights (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    research_question TEXT NOT NULL,        -- Q1-Q8
    topic_id        INTEGER,
    title           TEXT NOT NULL,
    narrative       TEXT NOT NULL,          -- LLM-generated paragraph
    evidence_quotes TEXT,                   -- JSON array of supporting quotes
    recommendation  TEXT,                   -- actionable suggestion
    confidence_score REAL,
    affected_segment TEXT,
    source_count    INTEGER,
    run_id          TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

-- ── User Segments ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_segments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    segment_name    TEXT NOT NULL,          -- e.g. 'Category Loyalists', 'Explorers'
    description     TEXT,
    defining_keywords TEXT,                 -- JSON array
    review_count    INTEGER,
    avg_sentiment   REAL,
    dominant_topic  INTEGER,
    example_quotes  TEXT,                   -- JSON array
    run_id          TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

-- ── Validation Results ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS validation_results (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          TEXT NOT NULL,
    metric_name     TEXT NOT NULL,
    metric_value    REAL,
    threshold       REAL,
    passed          INTEGER,                -- 1 = pass, 0 = fail
    notes           TEXT,
    checked_at      TEXT DEFAULT (datetime('now'))
);

-- ── Pipeline Runs ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS pipeline_runs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          TEXT UNIQUE NOT NULL,
    status          TEXT DEFAULT 'running', -- 'running' | 'complete' | 'failed'
    started_at      TEXT DEFAULT (datetime('now')),
    completed_at    TEXT,
    total_reviews   INTEGER DEFAULT 0,
    topics_found    INTEGER DEFAULT 0,
    insights_generated INTEGER DEFAULT 0,
    notes           TEXT
);

-- ── Indexes ──────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_raw_source ON raw_reviews(source);
CREATE INDEX IF NOT EXISTS idx_raw_date ON raw_reviews(date);
CREATE INDEX IF NOT EXISTS idx_proc_sentiment ON processed_reviews(sentiment_label);
CREATE INDEX IF NOT EXISTS idx_topic_rq ON topics(research_question);
CREATE INDEX IF NOT EXISTS idx_insights_rq ON insights(research_question);
CREATE INDEX IF NOT EXISTS idx_run_id ON pipeline_runs(run_id);
