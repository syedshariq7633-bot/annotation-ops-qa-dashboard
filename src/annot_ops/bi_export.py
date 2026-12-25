"""Google Sheets / Excel multi-tab workbook and Looker Studio schema exporter."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows

from annot_ops.warehouse import query_df


def export_sheets_and_looker(
    conn: sqlite3.Connection,
    analytics: dict[str, Any],
    exports_root: Path,
) -> dict[str, Path]:
    """Export BI-ready CSVs, a styled Google Sheets/Excel workbook, and Looker Studio schema."""
    sheets_dir = exports_root / "sheets"
    looker_dir = exports_root / "looker"
    sheets_dir.mkdir(parents=True, exist_ok=True)
    looker_dir.mkdir(parents=True, exist_ok=True)

    tables: dict[str, pd.DataFrame] = {
        "tasks_fact": analytics["tasks_df"],
        "annotations_fact": query_df(conn, "SELECT * FROM annotations ORDER BY annotation_id;"),
        "annotator_scorecards": analytics["annotators_df"],
        "daily_velocity": analytics["daily_df"],
        "domain_sla_summary": analytics["domains_df"],
        "priority_sla_summary": analytics["priority_df"],
        "risk_register": pd.DataFrame(analytics["alerts"]),
    }

    written: dict[str, Path] = {}
    for name, df in tables.items():
        csv_path = sheets_dir / f"{name}.csv"
        df.to_csv(csv_path, index=False)
        written[name] = csv_path

    # Multi-sheet Google Sheets / Excel workbook with executive styling
    wb = Workbook()
    wb.remove(wb.active)

    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="F8FAFC")

    sheet_order = [
        (
            "Executive_KPIs",
            pd.DataFrame(list(analytics["kpis"].items()), columns=["Metric", "Value"]),
        ),
        ("Risk_Register", tables["risk_register"]),
        ("Domain_SLA_Matrix", tables["domain_sla_summary"]),
        ("Annotator_Scorecards", tables["annotator_scorecards"]),
        ("Daily_Velocity", tables["daily_velocity"]),
        ("Tasks_Fact", tables["tasks_fact"]),
    ]

    for sheet_name, df in sheet_order:
        ws = wb.create_sheet(title=sheet_name[:31])
        ws.freeze_panes = "A2"
        for r_idx, row in enumerate(dataframe_to_rows(df, index=False, header=True), start=1):
            clean_row = [str(v) if isinstance(v, list) else v for v in row]
            ws.append(clean_row)
            if r_idx == 1:
                for col_idx in range(1, len(clean_row) + 1):
                    cell = ws.cell(row=1, column=col_idx)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal="center", vertical="center")
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 12), 46)

    xlsx_path = sheets_dir / "annotation_ops_qa_workbook.xlsx"
    wb.save(xlsx_path)
    written["workbook_xlsx"] = xlsx_path

    # Looker Studio Connector & Calculated Fields Spec
    looker_spec = {
        "dashboard_name": "Annotation Ops & QA Executive Control Tower",
        "recommended_connector": "Google Sheets (import annotation_ops_qa_workbook.xlsx) OR PostgreSQL / BigQuery",
        "data_sources": [
            {
                "name": "Tasks_Fact",
                "file": "exports/sheets/tasks_fact.csv",
                "primary_key": "task_id",
                "dimensions": ["sprint_day", "sprint_week", "domain", "priority", "final_status"],
                "metrics": [
                    "turnaround_hours",
                    "total_task_cost_usd",
                    "sla_breached",
                    "raw_agreed",
                ],
            },
            {
                "name": "Annotator_Scorecards",
                "file": "exports/sheets/annotator_scorecards.csv",
                "primary_key": "annotator_id",
                "dimensions": ["annotator_id", "full_name", "primary_domain", "region", "qa_tier"],
                "metrics": [
                    "tasks_completed",
                    "avg_minutes_per_task",
                    "gold_pass_rate",
                    "week1_gold_pass_rate",
                    "week2_gold_pass_rate",
                    "cohens_kappa",
                ],
            },
            {
                "name": "Daily_Velocity",
                "file": "exports/sheets/daily_velocity.csv",
                "primary_key": "sprint_day",
                "dimensions": ["sprint_day", "sprint_week"],
                "metrics": [
                    "tasks_completed",
                    "cumulative_tasks",
                    "sla_compliance_rate",
                    "rolling_3d_turnaround_hours",
                    "daily_gold_pass_rate",
                ],
            },
        ],
        "calculated_fields": [
            {
                "name": "SLA Compliance %",
                "formula": "1 - (SUM(sla_breached) / COUNT_DISTINCT(task_id))",
                "format": "PERCENT",
            },
            {
                "name": "Adjudication Escalation Rate",
                "formula": "SUM(CASE WHEN adjudication_count > 0 THEN 1 ELSE 0 END) / COUNT_DISTINCT(task_id)",
                "format": "PERCENT",
            },
            {
                "name": "Speed-Gaming Risk Flag",
                "formula": "CASE WHEN avg_minutes_per_task < 4.0 AND gold_pass_rate < 0.75 THEN 'QUARANTINE' ELSE 'OK' END",
                "format": "TEXT",
            },
            {
                "name": "WoW Gold Quality Drift",
                "formula": "week2_gold_pass_rate - week1_gold_pass_rate",
                "format": "PERCENT",
            },
        ],
    }
    looker_path = looker_dir / "looker_studio_schema.json"
    looker_path.write_text(json.dumps(looker_spec, indent=2), encoding="utf-8")
    written["looker_schema"] = looker_path
    return written
