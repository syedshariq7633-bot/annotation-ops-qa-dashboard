"""SQLite relational warehouse loader executing schema DDL, analytics views, and alert persistence."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = REPO_ROOT / "sql"


def build_warehouse(
    simulated: dict[str, list[dict[str, Any]]],
    db_path: Path,
    sql_dir: Path = SQL_DIR,
) -> sqlite3.Connection:
    """Create and populate the relational SQL warehouse with all tables and analytical views."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    schema_sql = (sql_dir / "001_schema.sql").read_text(encoding="utf-8")
    conn.executescript(schema_sql)

    conn.executemany(
        """
        INSERT INTO annotators (
            annotator_id, full_name, cohort, primary_domain, region, hourly_rate_usd, active_since
        ) VALUES (
            :annotator_id, :full_name, :cohort, :primary_domain, :region, :hourly_rate_usd, :active_since
        );
        """,
        simulated["annotators"],
    )
    conn.executemany(
        """
        INSERT INTO tasks (
            task_id, sprint_day, sprint_week, domain, priority, sla_target_hours,
            is_gold_honeypot, gold_label, true_latent_label, created_at, completed_at,
            sla_deadline_at, turnaround_hours, sla_breached, final_status, final_label
        ) VALUES (
            :task_id, :sprint_day, :sprint_week, :domain, :priority, :sla_target_hours,
            :is_gold_honeypot, :gold_label, :true_latent_label, :created_at, :completed_at,
            :sla_deadline_at, :turnaround_hours, :sla_breached, :final_status, :final_label
        );
        """,
        simulated["tasks"],
    )
    conn.executemany(
        """
        INSERT INTO annotations (
            annotation_id, task_id, annotator_id, pass_number, submitted_label,
            confidence_score, active_minutes, submitted_at, is_gold_task, gold_passed, annotation_cost
        ) VALUES (
            :annotation_id, :task_id, :annotator_id, :pass_number, :submitted_label,
            :confidence_score, :active_minutes, :submitted_at, :is_gold_task, :gold_passed, :annotation_cost
        );
        """,
        simulated["annotations"],
    )
    conn.executemany(
        """
        INSERT INTO adjudications (
            adjudication_id, task_id, reviewer_id, trigger_reason,
            resolved_label, review_minutes, review_cost_usd, resolved_at
        ) VALUES (
            :adjudication_id, :task_id, :reviewer_id, :trigger_reason,
            :resolved_label, :review_minutes, :review_cost_usd, :resolved_at
        );
        """,
        simulated["adjudications"],
    )

    views_sql = (sql_dir / "002_qa_analytics_views.sql").read_text(encoding="utf-8")
    conn.executescript(views_sql)
    conn.commit()
    return conn


def persist_qa_alerts(conn: sqlite3.Connection, alerts: list[dict[str, Any]]) -> None:
    """Write automated QA risk alerts into the `qa_alerts` warehouse table."""
    conn.execute("DELETE FROM qa_alerts;")
    conn.executemany(
        """
        INSERT INTO qa_alerts (
            alert_id, severity, category, entity_id, summary, recommended_action, created_at
        ) VALUES (
            :alert_id, :severity, :category, :entity_id, :summary, :recommended_action, :created_at
        );
        """,
        alerts,
    )
    conn.commit()


def query_df(conn: sqlite3.Connection, sql: str) -> pd.DataFrame:
    """Execute a SQL query against the warehouse and return a pandas DataFrame."""
    return pd.read_sql_query(sql, conn)
