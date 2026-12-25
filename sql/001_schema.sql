-- =============================================================================
-- Annotation Ops & QA Warehouse Schema (SQLite / PostgreSQL ANSI-compatible)
-- Supports 500-task multi-annotator pipelines with dual labeling, gold-set
-- honeypots, Tier-2 adjudication, SLA tracking, and automated risk alerts.
-- =============================================================================

DROP TABLE IF EXISTS qa_alerts;
DROP TABLE IF EXISTS adjudications;
DROP TABLE IF EXISTS annotations;
DROP TABLE IF EXISTS tasks;
DROP TABLE IF EXISTS annotators;

CREATE TABLE annotators (
    annotator_id     TEXT PRIMARY KEY,
    full_name        TEXT NOT NULL,
    cohort           TEXT NOT NULL,  -- senior_specialist | mid_tier | speed_gamer | late_drift
    primary_domain   TEXT NOT NULL,
    region           TEXT NOT NULL,
    hourly_rate_usd  REAL NOT NULL CHECK (hourly_rate_usd > 0),
    active_since     TEXT NOT NULL
);

CREATE TABLE tasks (
    task_id            TEXT PRIMARY KEY,
    sprint_day         INTEGER NOT NULL CHECK (sprint_day BETWEEN 1 AND 14),
    sprint_week        INTEGER NOT NULL CHECK (sprint_week IN (1, 2)),
    domain             TEXT NOT NULL,
    priority           TEXT NOT NULL CHECK (priority IN ('P0_critical', 'P1_high', 'P2_standard')),
    sla_target_hours   REAL NOT NULL,
    is_gold_honeypot   INTEGER NOT NULL CHECK (is_gold_honeypot IN (0, 1)),
    gold_label         TEXT,          -- NULL for regular tasks; canonical label for honeypots
    true_latent_label  TEXT NOT NULL, -- Simulation ground truth (audit reference only)
    created_at         TEXT NOT NULL,
    completed_at       TEXT NOT NULL,
    sla_deadline_at    TEXT NOT NULL,
    turnaround_hours   REAL NOT NULL,
    sla_breached       INTEGER NOT NULL CHECK (sla_breached IN (0, 1)),
    final_status       TEXT NOT NULL CHECK (final_status IN ('agreed', 'adjudicated_resolved', 'quarantined_rework')),
    final_label        TEXT NOT NULL
);

CREATE TABLE annotations (
    annotation_id     TEXT PRIMARY KEY,
    task_id           TEXT NOT NULL REFERENCES tasks(task_id),
    annotator_id      TEXT NOT NULL REFERENCES annotators(annotator_id),
    pass_number       INTEGER NOT NULL CHECK (pass_number IN (1, 2)),
    submitted_label   TEXT NOT NULL,
    confidence_score  REAL NOT NULL CHECK (confidence_score BETWEEN 0.0 AND 1.0),
    active_minutes    REAL NOT NULL CHECK (active_minutes > 0),
    submitted_at      TEXT NOT NULL,
    is_gold_task      INTEGER NOT NULL CHECK (is_gold_task IN (0, 1)),
    gold_passed       INTEGER,        -- 1=passed honeypot, 0=failed honeypot, NULL=non-gold
    annotation_cost   REAL NOT NULL
);

CREATE TABLE adjudications (
    adjudication_id   TEXT PRIMARY KEY,
    task_id           TEXT NOT NULL REFERENCES tasks(task_id),
    reviewer_id       TEXT NOT NULL REFERENCES annotators(annotator_id),
    trigger_reason    TEXT NOT NULL,  -- dual_disagreement | gold_honeypot_fail | speed_anomaly
    resolved_label    TEXT NOT NULL,
    review_minutes    REAL NOT NULL,
    review_cost_usd   REAL NOT NULL,
    resolved_at       TEXT NOT NULL
);

CREATE TABLE qa_alerts (
    alert_id          TEXT PRIMARY KEY,
    severity          TEXT NOT NULL CHECK (severity IN ('CRITICAL', 'HIGH', 'MEDIUM')),
    category          TEXT NOT NULL,
    entity_id         TEXT NOT NULL,
    summary           TEXT NOT NULL,
    recommended_action TEXT NOT NULL,
    created_at        TEXT NOT NULL
);

CREATE INDEX idx_tasks_domain_day ON tasks (domain, sprint_day);
CREATE INDEX idx_tasks_sla ON tasks (priority, sla_breached);
CREATE INDEX idx_annotations_task ON annotations (task_id, pass_number);
CREATE INDEX idx_annotations_annotator ON annotations (annotator_id, is_gold_task);
CREATE INDEX idx_adjudications_task ON adjudications (task_id);
