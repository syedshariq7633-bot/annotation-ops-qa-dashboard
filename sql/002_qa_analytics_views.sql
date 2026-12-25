-- =============================================================================
-- Analytical QA Views (SQLite + PostgreSQL / BigQuery Portable SQL)
-- Power Google Sheets / Looker Studio extracts and Executive SLA Reporting.
-- =============================================================================

DROP VIEW IF EXISTS v_task_sla_summary;
DROP VIEW IF EXISTS v_annotator_qa_scorecard;
DROP VIEW IF EXISTS v_daily_velocity_and_drift;
DROP VIEW IF EXISTS v_domain_risk_matrix;

-- 1. Task-Level SLA, Dual Agreement & Cost Rollup
CREATE VIEW v_task_sla_summary AS
WITH dual_pairs AS (
    SELECT
        a1.task_id,
        a1.annotator_id AS annotator_a,
        a2.annotator_id AS annotator_b,
        a1.submitted_label AS label_a,
        a2.submitted_label AS label_b,
        CASE WHEN a1.submitted_label = a2.submitted_label THEN 1 ELSE 0 END AS raw_agreed,
        ROUND(a1.active_minutes + a2.active_minutes, 2) AS primary_minutes,
        ROUND(a1.annotation_cost + a2.annotation_cost, 4) AS primary_cost_usd
    FROM annotations a1
    JOIN annotations a2
      ON a1.task_id = a2.task_id
     AND a1.pass_number = 1
     AND a2.pass_number = 2
),
adj_rollup AS (
    SELECT
        task_id,
        COUNT(*) AS adjudication_count,
        ROUND(SUM(review_minutes), 2) AS adjudication_minutes,
        ROUND(SUM(review_cost_usd), 4) AS adjudication_cost_usd
    FROM adjudications
    GROUP BY task_id
)
SELECT
    t.task_id,
    t.sprint_day,
    t.sprint_week,
    t.domain,
    t.priority,
    t.sla_target_hours,
    t.is_gold_honeypot,
    t.turnaround_hours,
    t.sla_breached,
    t.final_status,
    dp.annotator_a,
    dp.annotator_b,
    dp.label_a,
    dp.label_b,
    dp.raw_agreed,
    dp.primary_minutes,
    COALESCE(ar.adjudication_count, 0) AS adjudication_count,
    COALESCE(ar.adjudication_minutes, 0.0) AS adjudication_minutes,
    ROUND(dp.primary_cost_usd + COALESCE(ar.adjudication_cost_usd, 0.0), 4) AS total_task_cost_usd
FROM tasks t
JOIN dual_pairs dp ON dp.task_id = t.task_id
LEFT JOIN adj_rollup ar ON ar.task_id = t.task_id;

-- 2. Annotator-Level QA Scorecard (Throughput, Gold Pass Rate, Week Drift & Automated QA Tier)
CREATE VIEW v_annotator_qa_scorecard AS
WITH peer_agreement AS (
    SELECT
        a1.annotator_id,
        COUNT(*) AS paired_tasks,
        SUM(CASE WHEN a1.submitted_label = a2.submitted_label THEN 1 ELSE 0 END) AS agreed_tasks
    FROM annotations a1
    JOIN annotations a2
      ON a1.task_id = a2.task_id
     AND a1.annotator_id <> a2.annotator_id
    GROUP BY a1.annotator_id
),
base_metrics AS (
    SELECT
        an.annotator_id,
        an.full_name,
        an.cohort,
        an.primary_domain,
        an.region,
        an.hourly_rate_usd,
        COUNT(a.annotation_id) AS tasks_completed,
        ROUND(AVG(a.active_minutes), 2) AS avg_minutes_per_task,
        ROUND(SUM(a.annotation_cost), 2) AS total_spend_usd,
        SUM(a.is_gold_task) AS gold_tasks_seen,
        SUM(CASE WHEN a.is_gold_task = 1 AND a.gold_passed = 1 THEN 1 ELSE 0 END) AS gold_passed_count,
        SUM(CASE WHEN a.is_gold_task = 1 AND t.sprint_week = 1 THEN 1 ELSE 0 END) AS w1_gold_seen,
        SUM(CASE WHEN a.is_gold_task = 1 AND t.sprint_week = 1 AND a.gold_passed = 1 THEN 1 ELSE 0 END) AS w1_gold_passed,
        SUM(CASE WHEN a.is_gold_task = 1 AND t.sprint_week = 2 THEN 1 ELSE 0 END) AS w2_gold_seen,
        SUM(CASE WHEN a.is_gold_task = 1 AND t.sprint_week = 2 AND a.gold_passed = 1 THEN 1 ELSE 0 END) AS w2_gold_passed
    FROM annotators an
    JOIN annotations a ON a.annotator_id = an.annotator_id
    JOIN tasks t ON t.task_id = a.task_id
    GROUP BY an.annotator_id
)
SELECT
    b.annotator_id,
    b.full_name,
    b.cohort,
    b.primary_domain,
    b.region,
    b.tasks_completed,
    b.avg_minutes_per_task,
    b.total_spend_usd,
    b.gold_tasks_seen,
    ROUND(1.0 * b.gold_passed_count / NULLIF(b.gold_tasks_seen, 0), 4) AS gold_pass_rate,
    ROUND(1.0 * b.w1_gold_passed / NULLIF(b.w1_gold_seen, 0), 4) AS week1_gold_pass_rate,
    ROUND(1.0 * b.w2_gold_passed / NULLIF(b.w2_gold_seen, 0), 4) AS week2_gold_pass_rate,
    ROUND(1.0 * p.agreed_tasks / NULLIF(p.paired_tasks, 0), 4) AS peer_agreement_rate,
    CASE
        WHEN (1.0 * b.gold_passed_count / NULLIF(b.gold_tasks_seen, 0)) < 0.72
             OR (b.avg_minutes_per_task < 4.0 AND (1.0 * b.gold_passed_count / NULLIF(b.gold_tasks_seen, 0)) < 0.80)
             OR (b.avg_minutes_per_task < 4.0 AND (1.0 * p.agreed_tasks / NULLIF(p.paired_tasks, 0)) < 0.72)
            THEN 'QUARANTINE'
        WHEN (1.0 * b.gold_passed_count / NULLIF(b.gold_tasks_seen, 0)) < 0.85
             OR (
                 (1.0 * b.w2_gold_passed / NULLIF(b.w2_gold_seen, 0))
                 - (1.0 * b.w1_gold_passed / NULLIF(b.w1_gold_seen, 0))
             ) <= -0.15
            THEN 'COACHING'
        ELSE 'TRUSTED'
    END AS qa_tier
FROM base_metrics b
JOIN peer_agreement p ON p.annotator_id = b.annotator_id;

-- 3. Daily Velocity, Cumulative Burn-Up, SLA Compliance & Gold Drift
CREATE VIEW v_daily_velocity_and_drift AS
WITH daily_tasks AS (
    SELECT
        t.sprint_day,
        t.sprint_week,
        COUNT(*) AS tasks_completed,
        SUM(CASE WHEN t.sla_breached = 0 THEN 1 ELSE 0 END) AS sla_met_tasks,
        SUM(t.sla_breached) AS sla_breached_tasks,
        ROUND(AVG(t.turnaround_hours), 2) AS avg_turnaround_hours,
        ROUND(AVG(s.raw_agreed), 4) AS raw_agreement_rate,
        ROUND(SUM(s.total_task_cost_usd), 2) AS daily_cost_usd
    FROM tasks t
    JOIN v_task_sla_summary s ON s.task_id = t.task_id
    GROUP BY t.sprint_day, t.sprint_week
),
daily_gold AS (
    SELECT
        t.sprint_day,
        COUNT(*) AS gold_evals,
        ROUND(AVG(a.gold_passed), 4) AS daily_gold_pass_rate
    FROM annotations a
    JOIN tasks t ON t.task_id = a.task_id
    WHERE a.is_gold_task = 1
    GROUP BY t.sprint_day
)
SELECT
    dt.sprint_day,
    dt.sprint_week,
    dt.tasks_completed,
    SUM(dt.tasks_completed) OVER (ORDER BY dt.sprint_day) AS cumulative_tasks,
    dt.sla_met_tasks,
    dt.sla_breached_tasks,
    ROUND(1.0 * dt.sla_met_tasks / NULLIF(dt.tasks_completed, 0), 4) AS sla_compliance_rate,
    dt.avg_turnaround_hours,
    ROUND(
        AVG(dt.avg_turnaround_hours) OVER (
            ORDER BY dt.sprint_day
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_3d_turnaround_hours,
    dt.raw_agreement_rate,
    COALESCE(dg.gold_evals, 0) AS gold_evals,
    dg.daily_gold_pass_rate,
    dt.daily_cost_usd
FROM daily_tasks dt
LEFT JOIN daily_gold dg ON dg.sprint_day = dt.sprint_day
ORDER BY dt.sprint_day;

-- 4. Domain-Level Risk & Unit Economics Matrix
CREATE VIEW v_domain_risk_matrix AS
SELECT
    s.domain,
    COUNT(*) AS total_tasks,
    SUM(CASE WHEN s.sla_breached = 0 THEN 1 ELSE 0 END) AS sla_met_count,
    ROUND(1.0 * SUM(CASE WHEN s.sla_breached = 0 THEN 1 ELSE 0 END) / COUNT(*), 4) AS sla_compliance_rate,
    ROUND(AVG(s.turnaround_hours), 2) AS avg_turnaround_hours,
    ROUND(AVG(s.raw_agreed), 4) AS raw_agreement_rate,
    ROUND(1.0 * SUM(CASE WHEN s.adjudication_count > 0 THEN 1 ELSE 0 END) / COUNT(*), 4) AS adjudication_rate,
    ROUND(1.0 * SUM(CASE WHEN s.final_status = 'quarantined_rework' THEN 1 ELSE 0 END) / COUNT(*), 4) AS quarantine_rate,
    ROUND(SUM(s.total_task_cost_usd), 2) AS total_domain_cost_usd,
    ROUND(AVG(s.total_task_cost_usd), 2) AS cost_per_task_usd
FROM v_task_sla_summary s
GROUP BY s.domain
ORDER BY sla_compliance_rate ASC;
