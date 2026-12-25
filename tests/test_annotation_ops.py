"""End-to-end verification tests for 500-task simulation, SQL views, Cohen's Kappa, QA quarantine, and BI exports."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from annot_ops.analytics import cohens_kappa, compute_full_qa_analytics
from annot_ops.cli import run_full_pipeline
from annot_ops.simulator import simulate_pipeline
from annot_ops.warehouse import build_warehouse, query_df


def test_cohens_kappa_exact_math_identities() -> None:
    # Perfect agreement -> κ = 1.0
    assert cohens_kappa(["a", "b", "c", "a"], ["a", "b", "c", "a"]) == 1.0
    # Chance-level independent symmetric disagreement -> κ <= 0.0
    assert cohens_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == 0.0
    # Known hand-verified 2x2 table: [[20, 5], [10, 15]] -> p_o=0.70, p_e=0.50 -> κ=0.40
    a = ["yes"] * 25 + ["no"] * 25
    b = ["yes"] * 20 + ["no"] * 5 + ["yes"] * 10 + ["no"] * 15
    assert cohens_kappa(a, b, ["yes", "no"]) == pytest.approx(0.40, abs=1e-4)


def test_500_task_simulation_and_sql_warehouse_integrity(tmp_path: Path) -> None:
    sim = simulate_pipeline(n_tasks=500, seed=42)
    assert len(sim["tasks"]) == 500
    assert len(sim["annotations"]) == 1000  # 100% dual-annotated
    assert len(sim["annotators"]) == 16
    assert sum(t["is_gold_honeypot"] for t in sim["tasks"]) == 75  # 15% gold honeypots

    db_path = tmp_path / "ops.db"
    conn = build_warehouse(sim, db_path=db_path)
    try:
        analytics = compute_full_qa_analytics(conn)
        kpis = analytics["kpis"]
        annotators_df = analytics["annotators_df"]

        # All 3 speed-gaming annotators MUST be automatically flagged QUARANTINE
        speed_gamers = annotators_df[annotators_df["cohort"] == "speed_gamer"]
        assert len(speed_gamers) == 3
        assert (speed_gamers["qa_tier"] == "QUARANTINE").all(), (
            f"Speed gamers escaped quarantine: {speed_gamers[['annotator_id', 'qa_tier', 'gold_pass_rate']]}"
        )

        # Quarantining speed-gamers must produce measurable Cohen's Kappa lift
        assert kpis["post_quarantine_cohens_kappa"] > kpis["overall_cohens_kappa"] + 0.05
        assert kpis["post_quarantine_cohens_kappa"] >= 0.72

        # Senior specialists must never be quarantined and >= 80% remain TRUSTED
        seniors = annotators_df[annotators_df["cohort"] == "senior_specialist"]
        assert (seniors["qa_tier"] != "QUARANTINE").all()
        assert (seniors["qa_tier"] == "TRUSTED").mean() >= 0.80

        # Verify SQL executive queries execute cleanly against populated warehouse
        exec_sql = (
            Path(__file__).resolve().parents[1] / "sql" / "003_executive_sla_queries.sql"
        ).read_text(encoding="utf-8")
        for stmt in [s.strip() for s in exec_sql.split(";") if s.strip()]:
            df = query_df(conn, stmt)
            assert len(df) >= 1
    finally:
        conn.close()


def test_full_end_to_end_cli_generates_all_bi_charts_and_dashboard(tmp_path: Path) -> None:
    result = run_full_pipeline(n_tasks=500, seed=42, root_dir=tmp_path)

    assert Path(result["db_path"]).exists()
    assert Path(result["report_path"]).exists()
    assert Path(result["dashboard_path"]).exists()
    assert len(result["chart_paths"]) == 3
    for chart in result["chart_paths"]:
        assert Path(chart).exists() and Path(chart).stat().st_size > 10_000

    # Verify Google Sheets Excel workbook & Looker Studio JSON schema
    bi_files = result["bi_files"]
    assert Path(bi_files["workbook_xlsx"]).exists()
    looker = json.loads(Path(bi_files["looker_schema"]).read_text(encoding="utf-8"))
    assert len(looker["calculated_fields"]) >= 4

    # Verify qa_alerts table was populated in SQLite
    conn = sqlite3.connect(result["db_path"])
    try:
        alert_count = conn.execute("SELECT COUNT(*) FROM qa_alerts;").fetchone()[0]
        assert alert_count >= 3
    finally:
        conn.close()
