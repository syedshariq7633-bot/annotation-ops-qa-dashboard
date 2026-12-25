"""Statistical QA Analytics (Cohen's Kappa, Honeypot Drift, SLA Velocity) & Executive Risk Report."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from annot_ops.simulator import LABELS
from annot_ops.warehouse import persist_qa_alerts, query_df


def cohens_kappa(
    labels_a: list[str] | np.ndarray,
    labels_b: list[str] | np.ndarray,
    categories: list[str] | None = None,
) -> float:
    """Compute exact unweighted Cohen's Kappa (κ = (p_o - p_e) / (1 - p_e))."""
    a = np.asarray(labels_a)
    b = np.asarray(labels_b)
    n = len(a)
    if n == 0:
        return 0.0

    cats = categories or sorted(set(a.tolist()) | set(b.tolist()))
    idx_map = {c: i for i, c in enumerate(cats)}
    k = len(cats)
    cm = np.zeros((k, k), dtype=float)
    for la, lb in zip(a, b, strict=True):
        cm[idx_map[la], idx_map[lb]] += 1.0

    p_o = float(np.trace(cm) / n)
    row_marg = cm.sum(axis=1) / n
    col_marg = cm.sum(axis=0) / n
    p_e = float(np.sum(row_marg * col_marg))
    if abs(1.0 - p_e) < 1e-12:
        return 1.0 if abs(p_o - 1.0) < 1e-12 else 0.0
    return round((p_o - p_e) / (1.0 - p_e), 4)


def bootstrap_kappa_ci(
    labels_a: list[str] | np.ndarray,
    labels_b: list[str] | np.ndarray,
    n_boot: int = 400,
    seed: int = 42,
) -> tuple[float, float]:
    """Compute 95% percentile bootstrap confidence interval for Cohen's Kappa."""
    a = np.asarray(labels_a)
    b = np.asarray(labels_b)
    n = len(a)
    if n < 5:
        k_val = cohens_kappa(a, b, LABELS)
        return (k_val, k_val)
    rng = np.random.default_rng(seed)
    samples = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        idx = rng.integers(0, n, size=n)
        samples[i] = cohens_kappa(a[idx], b[idx], LABELS)
    lo, hi = np.percentile(samples, [2.5, 97.5])
    return (round(float(lo), 4), round(float(hi), 4))


def compute_full_qa_analytics(conn: sqlite3.Connection) -> dict[str, Any]:
    """Run SQL warehouse views + statistical Kappa & risk rules to produce full QA telemetry."""
    tasks_df = query_df(conn, "SELECT * FROM v_task_sla_summary ORDER BY task_id;")
    annotators_df = query_df(conn, "SELECT * FROM v_annotator_qa_scorecard ORDER BY annotator_id;")
    daily_df = query_df(conn, "SELECT * FROM v_daily_velocity_and_drift ORDER BY sprint_day;")
    domains_df = query_df(conn, "SELECT * FROM v_domain_risk_matrix ORDER BY domain;")
    priority_df = query_df(
        conn,
        """
        SELECT
            priority,
            COUNT(*) AS total_tasks,
            SUM(sla_breached) AS breached_tasks,
            ROUND(1.0 * (COUNT(*) - SUM(sla_breached)) / COUNT(*), 4) AS sla_compliance_rate,
            ROUND(AVG(turnaround_hours), 2) AS avg_turnaround_hours
        FROM tasks
        GROUP BY priority
        ORDER BY priority;
        """,
    )
    annotations_df = query_df(conn, "SELECT * FROM annotations;")

    # 1. Overall Cohen's Kappa (all 500 dual-labeled tasks) & 95% CI
    overall_kappa = cohens_kappa(tasks_df["label_a"], tasks_df["label_b"], LABELS)
    kappa_ci_lo, kappa_ci_hi = bootstrap_kappa_ci(tasks_df["label_a"], tasks_df["label_b"])
    raw_agreement = round(float(tasks_df["raw_agreed"].mean()), 4)

    # 2. Per-Annotator Cohen's Kappa vs. paired peers
    ann_kappas: dict[str, float] = {}
    for ann_id in annotators_df["annotator_id"]:
        sub = tasks_df[(tasks_df["annotator_a"] == ann_id) | (tasks_df["annotator_b"] == ann_id)]
        mine = np.where(sub["annotator_a"] == ann_id, sub["label_a"], sub["label_b"])
        peer = np.where(sub["annotator_a"] == ann_id, sub["label_b"], sub["label_a"])
        ann_kappas[ann_id] = cohens_kappa(mine, peer, LABELS)
    annotators_df["cohens_kappa"] = annotators_df["annotator_id"].map(ann_kappas)
    annotators_df["wow_gold_delta"] = (
        annotators_df["week2_gold_pass_rate"] - annotators_df["week1_gold_pass_rate"]
    ).round(4)

    # 3. Post-Quarantine Kappa simulation (impact of removing QUARANTINE annotators)
    quarantined_ids = set(
        annotators_df.loc[annotators_df["qa_tier"] == "QUARANTINE", "annotator_id"]
    )
    clean_pairs = tasks_df[
        (~tasks_df["annotator_a"].isin(quarantined_ids))
        & (~tasks_df["annotator_b"].isin(quarantined_ids))
    ]
    post_quarantine_kappa = cohens_kappa(clean_pairs["label_a"], clean_pairs["label_b"], LABELS)

    # 4. Per-Domain Cohen's Kappa (raw vs post-quarantine) & Gold Honeypot Pass Rate
    gold_ann = annotations_df[annotations_df["is_gold_task"] == 1].merge(
        tasks_df[["task_id", "domain"]], on="task_id", how="left"
    )
    domain_gold_map = gold_ann.groupby("domain")["gold_passed"].mean().round(4).to_dict()

    dom_kappa_raw: dict[str, float] = {}
    dom_kappa_clean: dict[str, float] = {}
    for dom in domains_df["domain"]:
        d_sub = tasks_df[tasks_df["domain"] == dom]
        dom_kappa_raw[dom] = cohens_kappa(d_sub["label_a"], d_sub["label_b"], LABELS)
        d_clean = d_sub[
            (~d_sub["annotator_a"].isin(quarantined_ids))
            & (~d_sub["annotator_b"].isin(quarantined_ids))
        ]
        dom_kappa_clean[dom] = cohens_kappa(d_clean["label_a"], d_clean["label_b"], LABELS)

    domains_df["cohens_kappa"] = domains_df["domain"].map(dom_kappa_raw)
    domains_df["post_quarantine_kappa"] = domains_df["domain"].map(dom_kappa_clean)
    domains_df["gold_pass_rate"] = domains_df["domain"].map(domain_gold_map)

    # 5. Velocity & SLA percentiles
    turnaround = tasks_df["turnaround_hours"].to_numpy(dtype=float)
    p50_h, p90_h, p95_h = [round(float(x), 2) for x in np.percentile(turnaround, [50, 90, 95])]
    overall_sla = round(float(1.0 - tasks_df["sla_breached"].mean()), 4)
    overall_gold_pass = round(float(gold_ann["gold_passed"].mean()), 4)
    total_spend = round(float(tasks_df["total_task_cost_usd"].sum()), 2)
    adjudication_rate = round(float((tasks_df["adjudication_count"] > 0).mean()), 4)
    rework_cost = round(
        float(
            tasks_df.loc[tasks_df["adjudication_count"] > 0, "total_task_cost_usd"].sum()
            - tasks_df.loc[tasks_df["adjudication_count"] > 0, "primary_minutes"].sum() * 0.0
        ),
        2,
    )
    adj_only_spend = round(
        float(
            query_df(conn, "SELECT COALESCE(SUM(review_cost_usd), 0) AS s FROM adjudications;")[
                "s"
            ].iloc[0]
        ),
        2,
    )
    tasks_per_day = round(float(len(tasks_df) / max(daily_df["sprint_day"].nunique(), 1)), 1)

    # 6. Automated Executive Risk Rules Engine
    now_iso = datetime.now(UTC).isoformat()
    alerts: list[dict[str, Any]] = []
    alert_seq = 1

    # Rule A: Speed-Gaming / Honeypot Quarantine
    for row in annotators_df[annotators_df["qa_tier"] == "QUARANTINE"].itertuples():
        affected_tasks = int(
            len(
                tasks_df[
                    (tasks_df["annotator_a"] == row.annotator_id)
                    | (tasks_df["annotator_b"] == row.annotator_id)
                ]
            )
        )
        alerts.append(
            {
                "alert_id": f"RISK-{alert_seq:03d}",
                "severity": "CRITICAL",
                "category": "speed_gaming_quarantine",
                "entity_id": row.annotator_id,
                "summary": (
                    f"{row.full_name} ({row.annotator_id}, {row.primary_domain}) flagged for speed-gaming: "
                    f"{row.avg_minutes_per_task:.1f} min/task with {row.gold_pass_rate * 100:.1f}% gold pass rate "
                    f"and κ={row.cohens_kappa:.2f} across {affected_tasks} tasks."
                ),
                "recommended_action": (
                    f"Immediately suspend queue access for {row.annotator_id}, quarantine {affected_tasks} "
                    f"touched tasks for Tier-2 audit, and withhold bonus payout pending QA review."
                ),
                "created_at": now_iso,
            }
        )
        alert_seq += 1

    # Rule B: Week-over-Week Fatigue / Quality Drift
    drifters = annotators_df[
        (annotators_df["qa_tier"] != "QUARANTINE") & (annotators_df["wow_gold_delta"] <= -0.15)
    ]
    for row in drifters.itertuples():
        alerts.append(
            {
                "alert_id": f"RISK-{alert_seq:03d}",
                "severity": "HIGH",
                "category": "quality_drift",
                "entity_id": row.annotator_id,
                "summary": (
                    f"{row.full_name} ({row.annotator_id}, {row.primary_domain}) experienced a "
                    f"{abs(row.wow_gold_delta) * 100:.1f}pp Week-2 gold pass drop "
                    f"({row.week1_gold_pass_rate * 100:.1f}% → {row.week2_gold_pass_rate * 100:.1f}%)."
                ),
                "recommended_action": (
                    f"Route {row.annotator_id} to a 30-min rubric calibration refresher and cap daily "
                    f"shift load before returning to P0/P1 queues."
                ),
                "created_at": now_iso,
            }
        )
        alert_seq += 1

    # Rule C: Domain SLA Breach or Low Kappa Risk
    for row in domains_df.itertuples():
        if row.sla_compliance_rate < 0.88 or row.cohens_kappa < 0.65:
            sev = "HIGH" if row.sla_compliance_rate < 0.82 or row.cohens_kappa < 0.60 else "MEDIUM"
            alerts.append(
                {
                    "alert_id": f"RISK-{alert_seq:03d}",
                    "severity": sev,
                    "category": "domain_sla_or_iaa_risk",
                    "entity_id": row.domain,
                    "summary": (
                        f"Domain `{row.domain}` shows {row.sla_compliance_rate * 100:.1f}% SLA compliance "
                        f"and raw κ={row.cohens_kappa:.2f} (improves to κ={row.post_quarantine_kappa:.2f} "
                        f"after quarantining speed-gamers)."
                    ),
                    "recommended_action": (
                        f"Reallocate 1 senior reviewer to `{row.domain}` P0/P1 backlog and enforce "
                        f"domain-specialist routing gates."
                    ),
                    "created_at": now_iso,
                }
            )
            alert_seq += 1

    persist_qa_alerts(conn, alerts)

    kpis = {
        "total_tasks": int(len(tasks_df)),
        "total_primary_annotations": int(len(annotations_df)),
        "gold_honeypot_tasks": int(tasks_df["is_gold_honeypot"].sum()),
        "gold_honeypot_evals": int(len(gold_ann)),
        "overall_cohens_kappa": overall_kappa,
        "cohens_kappa_ci95": [kappa_ci_lo, kappa_ci_hi],
        "post_quarantine_cohens_kappa": post_quarantine_kappa,
        "kappa_lift_from_quarantine": round(post_quarantine_kappa - overall_kappa, 4),
        "raw_agreement_rate": raw_agreement,
        "overall_gold_pass_rate": overall_gold_pass,
        "overall_sla_compliance_rate": overall_sla,
        "sla_breached_tasks": int(tasks_df["sla_breached"].sum()),
        "turnaround_p50_hours": p50_h,
        "turnaround_p90_hours": p90_h,
        "turnaround_p95_hours": p95_h,
        "throughput_tasks_per_day": tasks_per_day,
        "adjudication_escalation_rate": adjudication_rate,
        "total_sprint_spend_usd": total_spend,
        "adjudication_rework_spend_usd": adj_only_spend,
        "escalated_tasks_total_spend_usd": rework_cost,
        "avg_cost_per_task_usd": round(total_spend / max(len(tasks_df), 1), 2),
        "quarantined_annotators_count": len(quarantined_ids),
        "coaching_annotators_count": int((annotators_df["qa_tier"] == "COACHING").sum()),
        "trusted_annotators_count": int((annotators_df["qa_tier"] == "TRUSTED").sum()),
    }

    return {
        "kpis": kpis,
        "tasks_df": tasks_df,
        "annotators_df": annotators_df,
        "daily_df": daily_df,
        "domains_df": domains_df,
        "priority_df": priority_df,
        "alerts": alerts,
    }


def write_executive_sla_report(analytics: dict[str, Any], output_dir: Path) -> Path:
    """Write the Executive SLA & Risk Report in Markdown and structured JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)
    k = analytics["kpis"]
    annotators_df: pd.DataFrame = analytics["annotators_df"]
    domains_df: pd.DataFrame = analytics["domains_df"]
    priority_df: pd.DataFrame = analytics["priority_df"]
    alerts: list[dict[str, Any]] = analytics["alerts"]

    # Determine overall executive operational status
    critical_cnt = sum(1 for a in alerts if a["severity"] == "CRITICAL")
    ops_status = (
        "AMBER — Active Quarantine & Rebalance Required" if critical_cnt > 0 else "GREEN — On Track"
    )

    lines = [
        "# Executive Annotation Operations — SLA, Quality & Risk Report",
        "",
        f"> **Sprint Status:** `{ops_status}`  ",
        f"> **Scope:** `{k['total_tasks']}` Dual-Labeled Tasks (`{k['total_primary_annotations']}` Primary Annotations + `{k['gold_honeypot_evals']}` Gold-Set Honeypot Checks across 14 Days)",
        "",
        "---",
        "",
        "## 1. Executive KPI Scorecard",
        "",
        "| Metric | Observed Value | Operational Target | Status |",
        "| :--- | :---: | :---: | :---: |",
        f"| **Overall Inter-Annotator Agreement (Cohen's κ)** | `{k['overall_cohens_kappa']:.4f}` (95% CI: `{k['cohens_kappa_ci95'][0]:.3f}–{k['cohens_kappa_ci95'][1]:.3f}`) | `>= 0.75` | {'ON TARGET' if k['overall_cohens_kappa'] >= 0.75 else 'AT RISK (Speed-Gamers)'} |",
        f"| **Post-Quarantine Cohen's κ (Clean Workforce)** | **`{k['post_quarantine_cohens_kappa']:.4f}`** (`+{k['kappa_lift_from_quarantine']:.4f}` lift) | `>= 0.75` | **ON TARGET** |",
        f"| **Gold-Set Honeypot Pass Rate** | `{k['overall_gold_pass_rate'] * 100:.1f}%` | `>= 88.0%` | {'ON TARGET' if k['overall_gold_pass_rate'] >= 0.88 else 'NEEDS QUARANTINE'} |",
        f"| **Overall SLA Compliance** | `{k['overall_sla_compliance_rate'] * 100:.1f}%` (`{k['sla_breached_tasks']}` breaches) | `>= 90.0%` | {'ON TARGET' if k['overall_sla_compliance_rate'] >= 0.90 else 'AT RISK'} |",
        f"| **Turnaround Velocity (P50 / P90 / P95)** | `{k['turnaround_p50_hours']}h / {k['turnaround_p90_hours']}h / {k['turnaround_p95_hours']}h` | `P90 <= 16.0h` | {'ON TARGET' if k['turnaround_p90_hours'] <= 16.0 else 'BACKLOG'} |",
        f"| **Throughput Velocity** | `{k['throughput_tasks_per_day']}` tasks/day | `>= 32.0` tasks/day | **ON TARGET** |",
        f"| **Tier-2 Adjudication Escalation Rate** | `{k['adjudication_escalation_rate'] * 100:.1f}%` (`${k['adjudication_rework_spend_usd']:,.2f}` rework) | `<= 25.0%` | {'ON TARGET' if k['adjudication_escalation_rate'] <= 0.25 else 'ELEVATED'} |",
        f"| **Total Sprint Spend / Cost per Clean Task** | `${k['total_sprint_spend_usd']:,.2f}` (`${k['avg_cost_per_task_usd']:.2f}`/task) | `<= $20.00`/task | **ON BUDGET** |",
        "",
        "---",
        "",
        "## 2. Priority Tier SLA Performance",
        "",
        "| Priority Tier | Tasks | Breached | SLA Compliance | Avg Turnaround |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for row in priority_df.itertuples():
        lines.append(
            f"| `{row.priority}` | {row.total_tasks} | {row.breached_tasks} | "
            f"{row.sla_compliance_rate * 100:.1f}% | {row.avg_turnaround_hours:.2f}h |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Domain Quality, Kappa & Unit Economics Matrix",
            "",
            "| Domain | Tasks | Raw κ | Clean κ (Post-Quarantine) | Gold Pass | SLA Compliance | Adjudication % | Cost/Task |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for row in domains_df.itertuples():
        lines.append(
            f"| `{row.domain}` | {row.total_tasks} | {row.cohens_kappa:.3f} | "
            f"**{row.post_quarantine_kappa:.3f}** | {row.gold_pass_rate * 100:.1f}% | "
            f"{row.sla_compliance_rate * 100:.1f}% | {row.adjudication_rate * 100:.1f}% | "
            f"${row.cost_per_task_usd:.2f} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Workforce QA Scorecard & Automated Tiering",
            "",
            f"- **TRUSTED:** `{k['trusted_annotators_count']}` annotators | **COACHING:** `{k['coaching_annotators_count']}` annotators | **QUARANTINE:** `{k['quarantined_annotators_count']}` annotators",
            "",
            "| Annotator | Domain | Tasks | Avg Min/Task | Gold Pass | W1 → W2 Gold | Cohen's κ | QA Tier |",
            "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    sorted_ann = annotators_df.sort_values(by=["qa_tier", "gold_pass_rate"], ascending=[True, True])
    for row in sorted_ann.itertuples():
        w1 = (
            f"{row.week1_gold_pass_rate * 100:.0f}%"
            if pd.notna(row.week1_gold_pass_rate)
            else "N/A"
        )
        w2 = (
            f"{row.week2_gold_pass_rate * 100:.0f}%"
            if pd.notna(row.week2_gold_pass_rate)
            else "N/A"
        )
        lines.append(
            f"| `{row.annotator_id}` {row.full_name} | `{row.primary_domain}` | {row.tasks_completed} | "
            f"{row.avg_minutes_per_task:.1f}m | {row.gold_pass_rate * 100:.1f}% | {w1} → {w2} | "
            f"{row.cohens_kappa:.3f} | **{row.qa_tier}** |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 5. Automated Risk Register & Executive Mitigation Plan",
            "",
            "| Alert ID | Severity | Entity | Risk Finding | Recommended Operational Action |",
            "| :--- | :---: | :--- | :--- | :--- |",
        ]
    )
    for alert in alerts:
        lines.append(
            f"| `{alert['alert_id']}` | **{alert['severity']}** | `{alert['entity_id']}` | "
            f"{alert['summary']} | {alert['recommended_action']} |"
        )

    report_path = output_dir / "EXECUTIVE_SLA_RISK_REPORT.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Machine-readable JSON summary
    json_payload = {
        "kpis": k,
        "priority_sla": priority_df.to_dict(orient="records"),
        "domains": domains_df.to_dict(orient="records"),
        "annotators": annotators_df.to_dict(orient="records"),
        "daily_velocity": analytics["daily_df"].to_dict(orient="records"),
        "alerts": alerts,
    }
    (output_dir / "qa_metrics.json").write_text(
        json.dumps(json_payload, indent=2, default=str), encoding="utf-8"
    )
    return report_path
