-- =============================================================================
-- Executive SLA & Data-Ops Diagnostic Queries
-- Ready for PostgreSQL / BigQuery / SQLite BI connectors & Looker Studio Custom SQL.
-- =============================================================================

-- Q1: Identify Speed-Gaming Annotators (Fastest Quartile + Sub-75% Gold Pass Rate)
SELECT
    annotator_id,
    full_name,
    primary_domain,
    tasks_completed,
    avg_minutes_per_task,
    gold_pass_rate,
    peer_agreement_rate,
    qa_tier
FROM v_annotator_qa_scorecard
WHERE qa_tier = 'QUARANTINE'
ORDER BY gold_pass_rate ASC, avg_minutes_per_task ASC;

-- Q2: Detect Week-over-Week Annotator Fatigue / Quality Drift (>= 15pp Drop)
SELECT
    annotator_id,
    full_name,
    primary_domain,
    week1_gold_pass_rate,
    week2_gold_pass_rate,
    ROUND(week2_gold_pass_rate - week1_gold_pass_rate, 4) AS wow_gold_delta,
    qa_tier
FROM v_annotator_qa_scorecard
WHERE week1_gold_pass_rate IS NOT NULL
  AND week2_gold_pass_rate IS NOT NULL
  AND (week2_gold_pass_rate - week1_gold_pass_rate) <= -0.12
ORDER BY wow_gold_delta ASC;

-- Q3: SLA Breach Breakdown by Priority Tier
SELECT
    priority,
    COUNT(*) AS total_tasks,
    SUM(sla_breached) AS breached_tasks,
    ROUND(1.0 * (COUNT(*) - SUM(sla_breached)) / COUNT(*), 4) AS sla_compliance_rate,
    ROUND(AVG(turnaround_hours), 2) AS avg_turnaround_hours,
    MAX(turnaround_hours) AS max_turnaround_hours
FROM tasks
GROUP BY priority
ORDER BY priority;

-- Q4: Rework & Adjudication Cost Overhead vs. Clean First-Pass Spend
SELECT
    COUNT(*) AS total_tasks,
    ROUND(SUM(total_task_cost_usd), 2) AS total_spend_usd,
    ROUND(SUM(CASE WHEN adjudication_count > 0 THEN total_task_cost_usd ELSE 0 END), 2) AS escalated_tasks_spend_usd,
    ROUND(100.0 * SUM(CASE WHEN adjudication_count > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS escalation_pct
FROM v_task_sla_summary;
