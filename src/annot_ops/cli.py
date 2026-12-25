"""CLI entrypoint (`annot-ops`) running the full 500-task simulation, SQL warehouse, QA analytics, BI exports, charts, and HTML dashboard."""

from __future__ import annotations

import argparse
from pathlib import Path

from annot_ops.analytics import compute_full_qa_analytics, write_executive_sla_report
from annot_ops.bi_export import export_sheets_and_looker
from annot_ops.charts import generate_executive_charts
from annot_ops.dashboard_builder import build_interactive_dashboard
from annot_ops.simulator import simulate_pipeline
from annot_ops.warehouse import build_warehouse

REPO_ROOT = Path(__file__).resolve().parents[2]


def run_full_pipeline(
    n_tasks: int = 500,
    seed: int = 42,
    root_dir: Path = REPO_ROOT,
) -> dict[str, object]:
    """Execute end-to-end simulation -> SQL warehouse -> QA analytics -> BI exports -> Dashboard."""
    simulated = simulate_pipeline(n_tasks=n_tasks, seed=seed)
    db_path = root_dir / "data" / "annotation_ops.db"
    conn = build_warehouse(simulated, db_path=db_path)

    try:
        analytics = compute_full_qa_analytics(conn)
        report_path = write_executive_sla_report(analytics, root_dir / "reports")
        bi_files = export_sheets_and_looker(conn, analytics, root_dir / "exports")
        chart_paths = generate_executive_charts(analytics, root_dir / "reports" / "charts")
        dashboard_path = build_interactive_dashboard(
            analytics, root_dir / "dashboard" / "index.html"
        )
    finally:
        conn.close()

    return {
        "db_path": db_path,
        "report_path": report_path,
        "bi_files": bi_files,
        "chart_paths": chart_paths,
        "dashboard_path": dashboard_path,
        "kpis": analytics["kpis"],
        "alerts_count": len(analytics["alerts"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Annotation Ops & QA Simulation Pipeline.")
    parser.add_argument("--tasks", type=int, default=500, help="Number of tasks to simulate.")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed.")
    args = parser.parse_args()

    result = run_full_pipeline(n_tasks=args.tasks, seed=args.seed)
    k = result["kpis"]
    print("Annotation Ops & QA Pipeline Completed:")
    print(f"  - SQLite Warehouse:  {result['db_path']}")
    print(f"  - Executive Report:  {result['report_path']}")
    print(f"  - HTML Dashboard:    {result['dashboard_path']}")
    print(
        f"  - Overall Kappa:     {k['overall_cohens_kappa']} -> Post-Quarantine: {k['post_quarantine_cohens_kappa']}"
    )
    print(f"  - Gold Pass Rate:    {k['overall_gold_pass_rate'] * 100:.1f}%")
    print(f"  - SLA Compliance:    {k['overall_sla_compliance_rate'] * 100:.1f}%")
    print(
        f"  - Risk Alerts Fired: {result['alerts_count']} ({k['quarantined_annotators_count']} quarantined)"
    )


if __name__ == "__main__":
    main()
