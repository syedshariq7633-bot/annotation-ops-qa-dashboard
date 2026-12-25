# Executive Annotation Operations — SLA, Quality & Risk Report

> **Sprint Status:** `AMBER — Active Quarantine & Rebalance Required`  
> **Scope:** `500` Dual-Labeled Tasks (`1000` Primary Annotations + `150` Gold-Set Honeypot Checks across 14 Days)

---

## 1. Executive KPI Scorecard

| Metric | Observed Value | Operational Target | Status |
| :--- | :---: | :---: | :---: |
| **Overall Inter-Annotator Agreement (Cohen's κ)** | `0.5637` (95% CI: `0.511–0.613`) | `>= 0.75` | AT RISK (Speed-Gamers) |
| **Post-Quarantine Cohen's κ (Clean Workforce)** | **`0.7537`** (`+0.1900` lift) | `>= 0.75` | **ON TARGET** |
| **Gold-Set Honeypot Pass Rate** | `83.3%` | `>= 88.0%` | NEEDS QUARANTINE |
| **Overall SLA Compliance** | `86.6%` (`67` breaches) | `>= 90.0%` | AT RISK |
| **Turnaround Velocity (P50 / P90 / P95)** | `7.97h / 17.51h / 21.95h` | `P90 <= 16.0h` | BACKLOG |
| **Throughput Velocity** | `35.7` tasks/day | `>= 32.0` tasks/day | **ON TARGET** |
| **Tier-2 Adjudication Escalation Rate** | `31.8%` (`$1,350.26` rework) | `<= 25.0%` | ELEVATED |
| **Total Sprint Spend / Cost per Clean Task** | `$8,333.69` (`$16.67`/task) | `<= $20.00`/task | **ON BUDGET** |

---

## 2. Priority Tier SLA Performance

| Priority Tier | Tasks | Breached | SLA Compliance | Avg Turnaround |
| :--- | :---: | :---: | :---: | :---: |
| `P0_critical` | 100 | 16 | 84.0% | 2.63h |
| `P1_high` | 182 | 29 | 84.1% | 7.97h |
| `P2_standard` | 218 | 22 | 89.9% | 13.45h |

---

## 3. Domain Quality, Kappa & Unit Economics Matrix

| Domain | Tasks | Raw κ | Clean κ (Post-Quarantine) | Gold Pass | SLA Compliance | Adjudication % | Cost/Task |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `applied_ai_rag` | 128 | 0.556 | **0.736** | 86.8% | 89.1% | 32.0% | $16.15 |
| `clinical_safety` | 121 | 0.540 | **0.810** | 80.0% | 86.8% | 33.9% | $16.89 |
| `financial_compliance` | 109 | 0.531 | **0.752** | 78.6% | 78.0% | 33.9% | $16.89 |
| `python_debugging` | 142 | 0.610 | **0.722** | 87.5% | 90.8% | 28.2% | $16.77 |

---

## 4. Workforce QA Scorecard & Automated Tiering

- **TRUSTED:** `9` annotators | **COACHING:** `4` annotators | **QUARANTINE:** `3` annotators

| Annotator | Domain | Tasks | Avg Min/Task | Gold Pass | W1 → W2 Gold | Cohen's κ | QA Tier |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `ANN-11` Daniel Park | `applied_ai_rag` | 62 | 9.5m | 72.7% | 100% → 57% | 0.596 | **COACHING** |
| `ANN-04` Hannah Lindqvist | `financial_compliance` | 56 | 12.1m | 81.8% | 88% → 67% | 0.602 | **COACHING** |
| `ANN-16` Vikram Rao | `financial_compliance` | 47 | 11.0m | 85.7% | 100% → 50% | 0.509 | **COACHING** |
| `ANN-07` Liam O'Connor | `applied_ai_rag` | 51 | 9.9m | 87.5% | 100% → 67% | 0.547 | **COACHING** |
| `ANN-13` Tyler Brooks | `financial_compliance` | 85 | 3.1m | 41.7% | 20% → 57% | 0.327 | **QUARANTINE** |
| `ANN-12` Jordan Blake | `clinical_safety` | 96 | 2.5m | 50.0% | 57% → 40% | 0.275 | **QUARANTINE** |
| `ANN-14` Rico Alvarez | `applied_ai_rag` | 71 | 3.3m | 88.9% | 100% → 80% | 0.279 | **QUARANTINE** |
| `ANN-09` Mateo Silva | `clinical_safety` | 60 | 10.2m | 88.9% | 67% → 100% | 0.615 | **TRUSTED** |
| `ANN-10` Chloe Dubois | `financial_compliance` | 65 | 9.8m | 90.0% | 83% → 100% | 0.723 | **TRUSTED** |
| `ANN-08` Aisha Siddiqui | `python_debugging` | 59 | 9.5m | 90.9% | 80% → 100% | 0.550 | **TRUSTED** |
| `ANN-02` Priya Nair | `python_debugging` | 70 | 10.7m | 92.3% | 100% → 88% | 0.732 | **TRUSTED** |
| `ANN-01` Elena Vance | `applied_ai_rag` | 58 | 11.7m | 100.0% | 100% → 100% | 0.766 | **TRUSTED** |
| `ANN-03` Dr. Omar Farooq | `clinical_safety` | 60 | 12.9m | 100.0% | 100% → 100% | 0.712 | **TRUSTED** |
| `ANN-05` Kenji Takahashi | `applied_ai_rag` | 53 | 11.2m | 100.0% | 100% → 100% | 0.713 | **TRUSTED** |
| `ANN-06` Sofia Morales | `python_debugging` | 56 | 10.1m | 100.0% | 100% → 100% | 0.776 | **TRUSTED** |
| `ANN-15` Nadia Kowalski | `clinical_safety` | 51 | 11.7m | 100.0% | 100% → 100% | 0.556 | **TRUSTED** |

---

## 5. Automated Risk Register & Executive Mitigation Plan

| Alert ID | Severity | Entity | Risk Finding | Recommended Operational Action |
| :--- | :---: | :--- | :--- | :--- |
| `RISK-001` | **CRITICAL** | `ANN-12` | Jordan Blake (ANN-12, clinical_safety) flagged for speed-gaming: 2.5 min/task with 50.0% gold pass rate and κ=0.27 across 96 tasks. | Immediately suspend queue access for ANN-12, quarantine 96 touched tasks for Tier-2 audit, and withhold bonus payout pending QA review. |
| `RISK-002` | **CRITICAL** | `ANN-13` | Tyler Brooks (ANN-13, financial_compliance) flagged for speed-gaming: 3.1 min/task with 41.7% gold pass rate and κ=0.33 across 85 tasks. | Immediately suspend queue access for ANN-13, quarantine 85 touched tasks for Tier-2 audit, and withhold bonus payout pending QA review. |
| `RISK-003` | **CRITICAL** | `ANN-14` | Rico Alvarez (ANN-14, applied_ai_rag) flagged for speed-gaming: 3.3 min/task with 88.9% gold pass rate and κ=0.28 across 71 tasks. | Immediately suspend queue access for ANN-14, quarantine 71 touched tasks for Tier-2 audit, and withhold bonus payout pending QA review. |
| `RISK-004` | **HIGH** | `ANN-04` | Hannah Lindqvist (ANN-04, financial_compliance) experienced a 20.8pp Week-2 gold pass drop (87.5% → 66.7%). | Route ANN-04 to a 30-min rubric calibration refresher and cap daily shift load before returning to P0/P1 queues. |
| `RISK-005` | **HIGH** | `ANN-07` | Liam O'Connor (ANN-07, applied_ai_rag) experienced a 33.3pp Week-2 gold pass drop (100.0% → 66.7%). | Route ANN-07 to a 30-min rubric calibration refresher and cap daily shift load before returning to P0/P1 queues. |
| `RISK-006` | **HIGH** | `ANN-11` | Daniel Park (ANN-11, applied_ai_rag) experienced a 42.9pp Week-2 gold pass drop (100.0% → 57.1%). | Route ANN-11 to a 30-min rubric calibration refresher and cap daily shift load before returning to P0/P1 queues. |
| `RISK-007` | **HIGH** | `ANN-16` | Vikram Rao (ANN-16, financial_compliance) experienced a 50.0pp Week-2 gold pass drop (100.0% → 50.0%). | Route ANN-16 to a 30-min rubric calibration refresher and cap daily shift load before returning to P0/P1 queues. |
| `RISK-008` | **HIGH** | `applied_ai_rag` | Domain `applied_ai_rag` shows 89.1% SLA compliance and raw κ=0.56 (improves to κ=0.74 after quarantining speed-gamers). | Reallocate 1 senior reviewer to `applied_ai_rag` P0/P1 backlog and enforce domain-specialist routing gates. |
| `RISK-009` | **HIGH** | `clinical_safety` | Domain `clinical_safety` shows 86.8% SLA compliance and raw κ=0.54 (improves to κ=0.81 after quarantining speed-gamers). | Reallocate 1 senior reviewer to `clinical_safety` P0/P1 backlog and enforce domain-specialist routing gates. |
| `RISK-010` | **HIGH** | `financial_compliance` | Domain `financial_compliance` shows 78.0% SLA compliance and raw κ=0.53 (improves to κ=0.75 after quarantining speed-gamers). | Reallocate 1 senior reviewer to `financial_compliance` P0/P1 backlog and enforce domain-specialist routing gates. |
| `RISK-011` | **MEDIUM** | `python_debugging` | Domain `python_debugging` shows 90.8% SLA compliance and raw κ=0.61 (improves to κ=0.72 after quarantining speed-gamers). | Reallocate 1 senior reviewer to `python_debugging` P0/P1 backlog and enforce domain-specialist routing gates. |
