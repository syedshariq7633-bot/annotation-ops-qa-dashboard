# Changelog

## [0.1.0] - 2026-12-25

### Added
- Deterministic 500-task multi-annotator RLHF/QA pipeline simulator modeling 16 annotators across 4 workforce cohorts (`senior_specialist`, `mid_tier`, `speed_gamer`, `late_drift`), 4 domains, 3 SLA tiers, 100% dual labeling, 15% hidden gold-set honeypots, and Tier-2 senior adjudication.
- Relational SQL warehouse (`sql/001_schema.sql`, `sql/002_qa_analytics_views.sql`, `sql/003_executive_sla_queries.sql`) with window-function views for SLA burn-up, annotator QA scorecards, week-over-week quality drift, and domain risk economics.
- Statistical QA engine computing exact Cohen's Kappa ($\kappa$) with 95% bootstrap CIs, post-quarantine Kappa lift, gold honeypot pass rates, turnaround velocity percentiles (P50/P90/P95), and an automated severity-ranked Executive SLA & Risk Report.
- Google Sheets / Excel styled multi-tab workbook, Looker Studio schema & calculated fields spec, 3 publication-grade PNG charts, and a standalone interactive HTML Executive Control Tower dashboard (`dashboard/index.html`).
