# Google Sheets & Looker Studio Integration Guide

This repository ships ready-to-import BI artifacts so Operations Managers can connect the 500-task Annotation Ops warehouse to **Google Sheets** or **Looker Studio** in under 2 minutes without writing boilerplate ETL.

---

## 1. One-Click Google Sheets Setup

1. Run the simulation pipeline to refresh all exports:
   ```bash
   python -m annot_ops.cli --tasks 500 --seed 42
   ```
2. Open [Google Drive](https://drive.google.com) → **New → File upload** → select `exports/sheets/annotation_ops_qa_workbook.xlsx`.
3. Open the uploaded workbook with **Google Sheets** (`File → Save as Google Sheets`). It includes 6 pre-formatted, frozen-header tabs:
   - `Executive_KPIs`
   - `Risk_Register`
   - `Domain_SLA_Matrix`
   - `Annotator_Scorecards`
   - `Daily_Velocity`
   - `Tasks_Fact`

---

## 2. Looker Studio Executive Control Tower Setup

1. Open [Looker Studio](https://lookerstudio.google.com) → **Create → Report**.
2. Choose **Google Sheets** (selecting the uploaded workbook above) OR connect directly to a PostgreSQL/BigQuery instance loaded with `sql/001_schema.sql` and `sql/002_qa_analytics_views.sql`.
3. Add the calculated fields defined in `exports/looker/looker_studio_schema.json`:

| Calculated Field | Formula | Format |
| :--- | :--- | :--- |
| **SLA Compliance %** | `1 - (SUM(sla_breached) / COUNT_DISTINCT(task_id))` | Percent |
| **Adjudication Escalation Rate** | `SUM(CASE WHEN adjudication_count > 0 THEN 1 ELSE 0 END) / COUNT_DISTINCT(task_id)` | Percent |
| **Speed-Gaming Risk Flag** | `CASE WHEN avg_minutes_per_task < 4.0 AND gold_pass_rate < 0.75 THEN 'QUARANTINE' ELSE 'OK' END` | Text |
| **WoW Gold Quality Drift** | `week2_gold_pass_rate - week1_gold_pass_rate` | Percent |

4. Recommended 4-Section Executive Page Layout:
   - **Row 1 (KPI Scorecards):** Total Tasks (`500`), Overall vs. Post-Quarantine Cohen's κ, Gold Honeypot Pass Rate %, Overall SLA Compliance %, Active Quarantines, Avg Cost / Clean Task.
   - **Row 2 (Time-Series Dual Axis):** 14-Day Cumulative Burn-Up + Daily SLA Compliance % (`Daily_Velocity`).
   - **Row 3 (Workforce Diagnostics):** Scatter Plot of `avg_minutes_per_task` (X) vs. `gold_pass_rate` (Y) colored by `qa_tier`, paired with the filterable `Annotator_Scorecards` table.
   - **Row 4 (Risk & Mitigation):** `Domain_SLA_Matrix` + `Risk_Register` sorted by `severity`.

> Prefer an instant local preview without configuring Looker Studio? Open [`dashboard/index.html`](../dashboard/index.html) directly in any browser!
