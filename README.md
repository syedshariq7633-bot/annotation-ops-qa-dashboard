# End-to-End Annotation Ops & QA Simulation Dashboard (SQL + Python + Sheets/Looker)

[![CI](https://github.com/syedshariq7633-bot/annotation-ops-qa-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/syedshariq7633-bot/annotation-ops-qa-dashboard/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![SQL Warehouse](https://img.shields.io/badge/warehouse-SQLite_%2F_PostgreSQL-336791.svg?logo=postgresql&logoColor=white)](sql/001_schema.sql)
[![Google Sheets & Looker](https://img.shields.io/badge/BI-Sheets_%2B_Looker_Studio-34A853.svg)](docs/LOOKER_SHEETS_GUIDE.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An end-to-end **Annotation Operations & Quality Assurance (QA) Simulation Platform** demonstrating how to manage high-stakes RLHF and domain-evaluation data operations at scale—combining **relational SQL analytics**, **Python statistical QA**, **Google Sheets / Looker Studio BI exports**, a **self-contained interactive HTML Executive Control Tower**, and an automated **Executive SLA & Risk Report**.

The pipeline simulates a realistic **14-day, 500-task multi-annotator sprint** (`1,000` dual-annotated primary labels, `75` hidden Gold-Set Honeypot tasks / `150` honeypot checks, and Tier-2 Senior Reviewer adjudications) across **4 specialized domains** (`applied_ai_rag`, `python_debugging`, `clinical_safety`, `financial_compliance`) and **16 annotators** spanning 4 real-world workforce behaviors (calibrated senior specialists, mid-tier contributors, speed-gaming click-through abusers, and Week-2 fatigued/drifting annotators).

---

## Executive Snapshot (500-Task Sprint Simulation)

Generated directly from [reports/EXECUTIVE_SLA_RISK_REPORT.md](reports/EXECUTIVE_SLA_RISK_REPORT.md):

| Executive KPI | Observed Value | Target | Operational Signal |
| :--- | :---: | :---: | :--- |
| **Tasks Completed (100% Dual-Labeled)** | **500** (`1,000` primary labels) | `500` | `35.7` tasks/day throughput |
| **Overall Inter-Annotator Agreement (Cohen's κ)** | `0.5637` (95% CI: `0.511–0.613`) | `>= 0.75` | Depressed by 3 speed-gamers |
| **Post-Quarantine Clean Cohen's κ** | **`0.7537`** (**`+0.1900` lift**) | `>= 0.75` | **ON TARGET** after automated quarantine |
| **Gold-Set Honeypot Pass Rate** | `83.3%` (`150` hidden checks) | `>= 88.0%` | Multi-signal QA flags abusers |
| **Overall SLA Compliance** | `86.6%` (`67` breaches) | `>= 90.0%` | `financial_compliance` Week-2 backlog |
| **Turnaround Velocity (P50 / P90 / P95)** | `7.97h / 17.51h / 21.95h` | `P90 <= 16.0h` | P0 `84.0%` · P1 `84.1%` · P2 `89.9%` |
| **Tier-2 Adjudication Escalation & Cost** | `31.8%` (`$1,350.26` rework) | `<= 25.0%` | Total spend `$8,333.69` (`$16.67`/task) |
| **Automated Workforce QA Tiering** | **9 Trusted · 4 Coaching · 3 Quarantine** | — | **100% (3/3)** speed-gamers caught |

---

## Visual Analytics & Executive Dashboard

> **Interactive Control Tower:** Open [`dashboard/index.html`](dashboard/index.html) directly in any browser for live Domain & QA Tier filtering, interactive Speed-vs-Quality scatter plots, burn-up curves, and the Quarantine Action Center (zero backend required).

### 1. 14-Day 500-Task Burn-Up, Turnaround Velocity & Daily SLA Compliance
![Velocity and SLA Burnup](reports/charts/01_velocity_and_sla_burnup.png)

### 2. Workforce Speed-vs-Quality Anomaly Matrix & Week-over-Week Drift
![Speed vs Quality Matrix](reports/charts/02_annotator_speed_vs_quality_matrix.png)

### 3. Domain Cohen's κ Lift (Raw vs. Post-Quarantine) & SLA Risk Matrix
![Domain Kappa and SLA Matrix](reports/charts/03_domain_kappa_and_honeypot_qa.png)

---

## Architecture & Data-Ops Pipeline

```mermaid
flowchart LR
    SIM["1. 500-Task Workforce Simulator<br/>16 Annotators · 4 Cohorts · 4 Domains<br/>100% Dual-Pass · 15% Gold Honeypots"] --> DB[("2. Relational SQL Warehouse<br/>SQLite / PostgreSQL Views<br/>Window Functions & QA Tiering")]
    DB --> QA["3. Statistical QA & Risk Engine<br/>Cohen's κ + 95% Bootstrap CI<br/>Speed-Gaming & WoW Drift Rules"]
    QA --> RPT["4a. Executive SLA & Risk Report<br/>reports/EXECUTIVE_SLA_RISK_REPORT.md"]
    QA --> BI["4b. Google Sheets & Looker Exports<br/>Styled .xlsx Workbook + CSVs + Schema"]
    QA --> VIZ["4c. Interactive HTML Dashboard<br/>& Publication PNG Charts"]
```

### Multi-Signal Automated Quarantine Logic (`sql/002_qa_analytics_views.sql`)
Gold-set honeypots alone suffer from small-sample luck when an annotator only encounters 8–10 honeypots. The SQL QA scorecard combines **three orthogonal signals** to prevent false negatives:
1. **Low Honeypot Pass Rate:** `gold_pass_rate < 72%` → `QUARANTINE`
2. **Speed-Gaming + Weak Gold:** `avg_minutes_per_task < 4.0m` AND `gold_pass_rate < 80%` → `QUARANTINE`
3. **Speed-Gaming + Peer Disagreement:** `avg_minutes_per_task < 4.0m` AND `peer_agreement_rate < 72%` → `QUARANTINE` *(catches `ANN-14`, who had a lucky 88.9% honeypot streak while clicking through in `3.3m` with κ=`0.279`!)*
4. **Week-over-Week Fatigue Drift:** `week2_gold_pass - week1_gold_pass <= -15pp` → `COACHING` recalibration alert.

---

## Quickstart

### 1. Install & Run Full 500-Task Simulation

```bash
git clone https://github.com/syedshariq7633-bot/annotation-ops-qa-dashboard.git
cd annotation-ops-qa-dashboard

python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1

pip install -e ".[dev]"

# Simulate 500 tasks -> populate SQL warehouse -> export Reports, Sheets/Looker & Dashboard
annot-ops --tasks 500 --seed 42
```

### 2. Inspect Outputs
- **Interactive Dashboard:** open `dashboard/index.html` in your browser
- **Executive SLA & Risk Report:** [reports/EXECUTIVE_SLA_RISK_REPORT.md](reports/EXECUTIVE_SLA_RISK_REPORT.md)
- **Google Sheets / Excel Workbook:** `exports/sheets/annotation_ops_qa_workbook.xlsx` (6 styled tabs)
- **Looker Studio Guide & Calculated Fields:** [docs/LOOKER_SHEETS_GUIDE.md](docs/LOOKER_SHEETS_GUIDE.md) & [exports/looker/looker_studio_schema.json](exports/looker/looker_studio_schema.json)
- **SQL Warehouse & Views:** [sql/001_schema.sql](sql/001_schema.sql), [sql/002_qa_analytics_views.sql](sql/002_qa_analytics_views.sql), [sql/003_executive_sla_queries.sql](sql/003_executive_sla_queries.sql)

### 3. Run Verification Tests & Linter

```bash
ruff check src tests
ruff format --check src tests
pytest
```

---

## Project Structure

```text
annotation-ops-qa-dashboard/
├── .github/workflows/ci.yml              # Python 3.11-3.13 lint, pytest & artifact CI
├── dashboard/
│   └── index.html                        # Self-contained Interactive Executive HTML Dashboard
├── data/
│   └── annotation_ops.db                 # Populated SQLite relational warehouse
├── docs/
│   └── LOOKER_SHEETS_GUIDE.md            # Step-by-step Google Sheets & Looker Studio setup
├── exports/
│   ├── looker/looker_studio_schema.json  # Looker Studio connectors & calculated fields
│   └── sheets/                           # 7 clean BI CSVs + styled 6-tab Excel/Sheets .xlsx
├── reports/
│   ├── EXECUTIVE_SLA_RISK_REPORT.md      # Automated Executive SLA, Quality & Risk Report
│   ├── qa_metrics.json                   # Machine-readable KPI & alert JSON
│   └── charts/*.png                      # 3 publication-grade matplotlib executive charts
├── sql/
│   ├── 001_schema.sql                    # Relational warehouse DDL & indexes
│   ├── 002_qa_analytics_views.sql        # Window-function SLA, Velocity & QA Tier views
│   └── 003_executive_sla_queries.sql     # Ready-to-run executive diagnostic SQL queries
├── src/annot_ops/
│   ├── simulator.py                      # 500-task, 16-annotator multi-cohort pipeline simulator
│   ├── warehouse.py                      # SQLite/SQL loader & view materializer
│   ├── analytics.py                      # Cohen's Kappa (+95% CI), drift & Executive SLA engine
│   ├── bi_export.py                      # Styled Google Sheets/Excel & Looker Studio exporter
│   ├── charts.py                         # PNG chart generator
│   ├── dashboard_builder.py              # Interactive HTML Control Tower generator
│   └── cli.py                            # Unified `annot-ops` CLI
├── tests/
│   └── test_annotation_ops.py            # Kappa math, SQL integrity, quarantine & E2E tests
├── Makefile
├── pyproject.toml
├── CHANGELOG.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
└── LICENSE                               # MIT License
```

---

## License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.
