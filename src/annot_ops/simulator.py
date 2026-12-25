"""Deterministic 500-task multi-annotator RLHF/QA pipeline simulator.

Models realistic data-operations dynamics across a 14-day sprint:
- 500 tasks across 4 technical domains and 3 SLA priority tiers (P0=4h, P1=12h, P2=24h).
- 16 annotators spanning 4 realistic behavioral cohorts:
  1. `senior_specialist` (6): high accuracy (95%+), high Cohen's Kappa, sustainable speed.
  2. `mid_tier` (5): solid accuracy (88-91%), reliable throughput.
  3. `speed_gamer` (3): suspiciously fast (<3.5 min/task) with low gold-set pass rate (<68%).
  4. `late_drift` (2): strong in Week 1 (~92% accuracy) followed by fatigue/drift in Week 2 (~68%).
- 100% dual-annotation (1,000 primary labels) for rigorous Cohen's Kappa computation.
- 15% hidden Gold-Set Honeypot injection (75 gold tasks = 150 honeypot checks).
- Tier-2 Senior Adjudication for disagreements and honeypot failures, plus realistic rework costs.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np

LABELS = ["approve_high", "approve_minor_fix", "reject_factual", "reject_safety"]
DOMAINS = [
    "applied_ai_rag",
    "python_debugging",
    "clinical_safety",
    "financial_compliance",
]
PRIORITY_SLA_HOURS = {
    "P0_critical": 4.0,
    "P1_high": 12.0,
    "P2_standard": 24.0,
}


@dataclass(frozen=True)
class AnnotatorProfile:
    annotator_id: str
    full_name: str
    cohort: str
    primary_domain: str
    region: str
    hourly_rate_usd: float
    active_since: str
    w1_accuracy: float
    w2_accuracy: float
    mean_minutes: float
    std_minutes: float
    speed_weight: float


def build_annotator_roster() -> list[AnnotatorProfile]:
    """Return 16 realistic annotators across 4 workforce cohorts and 4 domains."""
    return [
        # 6 Senior Specialists (calibrated bar-raisers)
        AnnotatorProfile(
            "ANN-01",
            "Elena Vance",
            "senior_specialist",
            "applied_ai_rag",
            "US-West",
            58.0,
            "2025-03-10",
            0.96,
            0.96,
            11.5,
            2.0,
            1.05,
        ),
        AnnotatorProfile(
            "ANN-02",
            "Priya Nair",
            "senior_specialist",
            "python_debugging",
            "IN-BLR",
            52.0,
            "2025-04-02",
            0.95,
            0.96,
            10.8,
            1.9,
            1.05,
        ),
        AnnotatorProfile(
            "ANN-03",
            "Dr. Omar Farooq",
            "senior_specialist",
            "clinical_safety",
            "UK-LON",
            64.0,
            "2025-02-18",
            0.97,
            0.96,
            12.6,
            2.1,
            1.00,
        ),
        AnnotatorProfile(
            "ANN-04",
            "Hannah Lindqvist",
            "senior_specialist",
            "financial_compliance",
            "EU-STO",
            60.0,
            "2025-05-12",
            0.95,
            0.95,
            11.8,
            2.0,
            1.00,
        ),
        AnnotatorProfile(
            "ANN-05",
            "Kenji Takahashi",
            "senior_specialist",
            "applied_ai_rag",
            "AP-TYO",
            56.0,
            "2025-06-01",
            0.94,
            0.95,
            11.2,
            2.0,
            1.00,
        ),
        AnnotatorProfile(
            "ANN-06",
            "Sofia Morales",
            "senior_specialist",
            "python_debugging",
            "US-East",
            55.0,
            "2025-06-20",
            0.95,
            0.94,
            10.6,
            1.8,
            1.00,
        ),
        # 5 Mid-Tier Annotators (reliable production contributors)
        AnnotatorProfile(
            "ANN-07",
            "Liam O'Connor",
            "mid_tier",
            "applied_ai_rag",
            "UK-LON",
            38.0,
            "2025-09-14",
            0.89,
            0.90,
            9.8,
            2.2,
            1.00,
        ),
        AnnotatorProfile(
            "ANN-08",
            "Aisha Siddiqui",
            "mid_tier",
            "python_debugging",
            "IN-BLR",
            36.0,
            "2025-10-01",
            0.90,
            0.89,
            9.5,
            2.1,
            1.00,
        ),
        AnnotatorProfile(
            "ANN-09",
            "Mateo Silva",
            "mid_tier",
            "clinical_safety",
            "LATAM",
            40.0,
            "2025-08-22",
            0.88,
            0.89,
            10.4,
            2.3,
            0.95,
        ),
        AnnotatorProfile(
            "ANN-10",
            "Chloe Dubois",
            "mid_tier",
            "financial_compliance",
            "EU-PAR",
            42.0,
            "2025-09-05",
            0.90,
            0.88,
            10.1,
            2.1,
            0.95,
        ),
        AnnotatorProfile(
            "ANN-11",
            "Daniel Park",
            "mid_tier",
            "applied_ai_rag",
            "US-West",
            39.0,
            "2025-10-19",
            0.88,
            0.90,
            9.6,
            2.0,
            0.95,
        ),
        # 3 Speed-Gaming Risk Annotators (click-through high volume, failing honeypots)
        AnnotatorProfile(
            "ANN-12",
            "Jordan Blake",
            "speed_gamer",
            "clinical_safety",
            "US-East",
            34.0,
            "2026-01-11",
            0.56,
            0.54,
            2.6,
            0.6,
            1.45,
        ),
        AnnotatorProfile(
            "ANN-13",
            "Tyler Brooks",
            "speed_gamer",
            "financial_compliance",
            "US-East",
            34.0,
            "2026-01-18",
            0.60,
            0.55,
            2.9,
            0.7,
            1.40,
        ),
        AnnotatorProfile(
            "ANN-14",
            "Rico Alvarez",
            "speed_gamer",
            "applied_ai_rag",
            "LATAM",
            32.0,
            "2026-02-02",
            0.62,
            0.58,
            3.1,
            0.7,
            1.35,
        ),
        # 2 Fatigued / Late-Sprint Drifting Annotators (strong Week 1, sharp drop in Week 2)
        AnnotatorProfile(
            "ANN-15",
            "Nadia Kowalski",
            "late_drift",
            "clinical_safety",
            "EU-WAW",
            44.0,
            "2025-11-04",
            0.93,
            0.64,
            10.5,
            2.4,
            1.00,
        ),
        AnnotatorProfile(
            "ANN-16",
            "Vikram Rao",
            "late_drift",
            "financial_compliance",
            "IN-BLR",
            42.0,
            "2025-11-19",
            0.92,
            0.66,
            10.2,
            2.3,
            1.00,
        ),
    ]


def _pick_wrong_label(true_label: str, rng: np.random.Generator) -> str:
    alternatives = [lbl for lbl in LABELS if lbl != true_label]
    return str(rng.choice(alternatives))


def simulate_pipeline(n_tasks: int = 500, seed: int = 42) -> dict[str, list[dict[str, Any]]]:
    """Simulate a complete 500-task dual-annotation + honeypot + adjudication sprint."""
    rng = np.random.default_rng(seed)
    roster = build_annotator_roster()
    senior_reviewers = [a for a in roster if a.cohort == "senior_specialist"]

    sprint_start = datetime(2026, 12, 1, 8, 0, 0, tzinfo=UTC)

    # Distribute 500 tasks cleanly across 14 sprint days (with mid-sprint surge)
    day_probs = np.array(
        [
            0.055,
            0.065,
            0.070,
            0.075,
            0.080,
            0.065,
            0.055,
            0.075,
            0.085,
            0.090,
            0.085,
            0.075,
            0.065,
            0.060,
        ]
    )
    day_probs = day_probs / day_probs.sum()
    sprint_days = np.sort(rng.choice(np.arange(1, 15), size=n_tasks, p=day_probs))

    # Exactly 15% gold-set honeypots distributed evenly across Week 1 and Week 2
    n_gold = int(round(n_tasks * 0.15))
    w1_indices = np.where(sprint_days <= 7)[0]
    w2_indices = np.where(sprint_days >= 8)[0]
    n_gold_w1 = min(len(w1_indices), n_gold // 2)
    n_gold_w2 = min(len(w2_indices), n_gold - n_gold_w1)
    gold_indices = set(rng.choice(w1_indices, size=n_gold_w1, replace=False).tolist()) | set(
        rng.choice(w2_indices, size=n_gold_w2, replace=False).tolist()
    )

    annotators_rows = [
        {
            "annotator_id": a.annotator_id,
            "full_name": a.full_name,
            "cohort": a.cohort,
            "primary_domain": a.primary_domain,
            "region": a.region,
            "hourly_rate_usd": a.hourly_rate_usd,
            "active_since": a.active_since,
        }
        for a in roster
    ]

    tasks_rows: list[dict[str, Any]] = []
    annotations_rows: list[dict[str, Any]] = []
    adjudications_rows: list[dict[str, Any]] = []

    ann_counter = 1
    adj_counter = 1

    # Ensure every annotator sees sufficient gold tasks in both Week 1 and Week 2
    for idx in range(n_tasks):
        task_id = f"TASK-{idx + 1:04d}"
        day = int(sprint_days[idx])
        week = 1 if day <= 7 else 2
        domain = str(rng.choice(DOMAINS, p=[0.28, 0.24, 0.25, 0.23]))
        priority = str(rng.choice(["P0_critical", "P1_high", "P2_standard"], p=[0.18, 0.37, 0.45]))
        sla_hours = PRIORITY_SLA_HOURS[priority]
        is_gold = 1 if idx in gold_indices else 0
        true_label = str(rng.choice(LABELS, p=[0.38, 0.28, 0.21, 0.13]))
        gold_label = true_label if is_gold else None

        created_at = sprint_start + timedelta(
            days=day - 1,
            hours=float(rng.uniform(0.0, 10.0)),
            minutes=float(rng.uniform(0.0, 59.0)),
        )
        sla_deadline = created_at + timedelta(hours=sla_hours)

        # Pick 2 distinct annotators weighted toward domain specialists + workforce volume
        weights = np.array(
            [(2.4 if a.primary_domain == domain else 0.75) * a.speed_weight for a in roster],
            dtype=float,
        )
        weights /= weights.sum()
        chosen_idx = rng.choice(len(roster), size=2, replace=False, p=weights)
        pair = [roster[int(chosen_idx[0])], roster[int(chosen_idx[1])]]

        submitted_labels: list[str] = []
        pass_finish_times: list[datetime] = []
        any_gold_fail = False
        any_speed_anomaly = False

        for pass_num, annotator in enumerate(pair, start=1):
            acc_prob = annotator.w1_accuracy if week == 1 else annotator.w2_accuracy
            # Slightly harder domains (clinical_safety / financial_compliance) reduce non-specialist accuracy
            if annotator.primary_domain != domain and annotator.cohort != "senior_specialist":
                acc_prob = max(0.45, acc_prob - 0.04)

            is_correct = bool(rng.random() < acc_prob)
            sub_label = true_label if is_correct else _pick_wrong_label(true_label, rng)

            # Drifting annotators slow slightly in Week 2 while losing accuracy
            mean_min = annotator.mean_minutes * (
                1.18 if (annotator.cohort == "late_drift" and week == 2) else 1.0
            )
            active_min = float(np.clip(rng.normal(mean_min, annotator.std_minutes), 1.4, 28.0))
            if active_min < 3.5:
                any_speed_anomaly = True

            # Queue wait depends on priority & Week 2 clinical/financial backlog surge
            base_wait_h = {"P0_critical": 1.1, "P1_high": 4.2, "P2_standard": 8.5}[priority]
            backlog_mult = (
                1.42
                if (week == 2 and domain in {"clinical_safety", "financial_compliance"})
                else 1.0
            )
            wait_h = float(
                np.clip(rng.gamma(shape=2.2, scale=(base_wait_h * backlog_mult) / 2.2), 0.25, 36.0)
            )
            submitted_at = created_at + timedelta(hours=wait_h, minutes=active_min)

            gold_passed: int | None = None
            if is_gold:
                gold_passed = 1 if sub_label == gold_label else 0
                if gold_passed == 0:
                    any_gold_fail = True

            confidence = float(
                np.clip(
                    rng.normal(0.91 if is_correct else 0.78, 0.07),
                    0.40,
                    0.99,
                )
            )
            cost_usd = round((active_min / 60.0) * annotator.hourly_rate_usd, 4)

            annotations_rows.append(
                {
                    "annotation_id": f"ANNLOG-{ann_counter:05d}",
                    "task_id": task_id,
                    "annotator_id": annotator.annotator_id,
                    "pass_number": pass_num,
                    "submitted_label": sub_label,
                    "confidence_score": round(confidence, 3),
                    "active_minutes": round(active_min, 2),
                    "submitted_at": submitted_at.isoformat(),
                    "is_gold_task": is_gold,
                    "gold_passed": gold_passed,
                    "annotation_cost": cost_usd,
                }
            )
            ann_counter += 1
            submitted_labels.append(sub_label)
            pass_finish_times.append(submitted_at)

        primary_done = max(pass_finish_times)
        agreed = submitted_labels[0] == submitted_labels[1]

        if agreed and not any_gold_fail:
            final_status = "agreed"
            final_label = submitted_labels[0]
            completed_at = primary_done
        else:
            # Escalate to Tier-2 Senior Reviewer Adjudication
            trigger = (
                "gold_honeypot_fail"
                if any_gold_fail
                else ("dual_disagreement" if not agreed else "speed_anomaly")
            )
            reviewer = next(
                (
                    r
                    for r in senior_reviewers
                    if r.primary_domain == domain
                    and r.annotator_id not in {pair[0].annotator_id, pair[1].annotator_id}
                ),
                senior_reviewers[int(rng.integers(0, len(senior_reviewers)))],
            )
            adj_wait_h = float(np.clip(rng.gamma(shape=2.0, scale=1.6), 0.35, 11.0))
            review_min = float(np.clip(rng.normal(7.5, 1.8), 3.0, 18.0))
            resolved_at = primary_done + timedelta(hours=adj_wait_h, minutes=review_min)
            review_cost = round((review_min / 60.0) * (reviewer.hourly_rate_usd * 1.15), 4)

            adjudications_rows.append(
                {
                    "adjudication_id": f"ADJ-{adj_counter:04d}",
                    "task_id": task_id,
                    "reviewer_id": reviewer.annotator_id,
                    "trigger_reason": trigger,
                    "resolved_label": true_label,
                    "review_minutes": round(review_min, 2),
                    "review_cost_usd": review_cost,
                    "resolved_at": resolved_at.isoformat(),
                }
            )
            adj_counter += 1
            final_label = true_label
            final_status = (
                "quarantined_rework"
                if (any_gold_fail and any_speed_anomaly)
                else "adjudicated_resolved"
            )
            completed_at = resolved_at

        turnaround_h = round((completed_at - created_at).total_seconds() / 3600.0, 2)
        sla_breached = 1 if completed_at > sla_deadline else 0

        tasks_rows.append(
            {
                "task_id": task_id,
                "sprint_day": day,
                "sprint_week": week,
                "domain": domain,
                "priority": priority,
                "sla_target_hours": sla_hours,
                "is_gold_honeypot": is_gold,
                "gold_label": gold_label,
                "true_latent_label": true_label,
                "created_at": created_at.isoformat(),
                "completed_at": completed_at.isoformat(),
                "sla_deadline_at": sla_deadline.isoformat(),
                "turnaround_hours": turnaround_h,
                "sla_breached": sla_breached,
                "final_status": final_status,
                "final_label": final_label,
            }
        )

    return {
        "annotators": annotators_rows,
        "tasks": tasks_rows,
        "annotations": annotations_rows,
        "adjudications": adjudications_rows,
    }
