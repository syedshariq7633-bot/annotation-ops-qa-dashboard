"""Publication-quality PNG analytics charts for README and Executive SLA Review."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BG = "#0b1120"
AX_BG = "#111827"
GRID = "#334155"
TEXT = "#f1f5f9"
BLUE = "#38bdf8"
INDIGO = "#818cf8"
GREEN = "#34d399"
AMBER = "#fbbf24"
RED = "#f87171"


def _style_fig(title: str, ncols: int = 2) -> tuple[plt.Figure, np.ndarray]:
    fig, axes = plt.subplots(1, ncols, figsize=(13.0, 4.8), dpi=150)
    fig.patch.set_facecolor(BG)
    fig.suptitle(title, color=TEXT, fontsize=13, fontweight="bold", y=0.98)
    ax_list = axes if isinstance(axes, np.ndarray) else np.array([axes])
    for ax in ax_list:
        ax.set_facecolor(AX_BG)
        ax.tick_params(colors=TEXT, labelsize=9)
        ax.xaxis.label.set_color(TEXT)
        ax.yaxis.label.set_color(TEXT)
        ax.title.set_color(TEXT)
        ax.grid(True, color=GRID, linestyle="--", linewidth=0.6, alpha=0.65)
        for spine in ax.spines.values():
            spine.set_color(GRID)
    return fig, ax_list


def generate_executive_charts(analytics: dict[str, Any], charts_dir: Path) -> list[Path]:
    charts_dir.mkdir(parents=True, exist_ok=True)
    daily: pd.DataFrame = analytics["daily_df"]
    annotators: pd.DataFrame = analytics["annotators_df"]
    domains: pd.DataFrame = analytics["domains_df"]
    out_paths: list[Path] = []

    # Chart 1: 500-Task Burn-Up + Turnaround Velocity & SLA Trend
    p1 = charts_dir / "01_velocity_and_sla_burnup.png"
    fig, (ax1, ax2) = _style_fig(
        "Sprint Throughput Burn-Up, Turnaround Velocity & Daily SLA Compliance"
    )
    days = daily["sprint_day"].to_numpy()
    ax1.bar(days, daily["tasks_completed"], color=BLUE, alpha=0.55, label="Daily Completed Tasks")
    ax1_r = ax1.twinx()
    ax1_r.plot(
        days,
        daily["cumulative_tasks"],
        color=GREEN,
        linewidth=2.4,
        marker="o",
        markersize=4,
        label="Cumulative Burn-Up (500 Target)",
    )
    ax1_r.tick_params(colors=GREEN, labelsize=9)
    ax1_r.set_ylabel("Cumulative Tasks", color=GREEN)
    ax1.set_title("14-Day 500-Task Throughput & Burn-Up")
    ax1.set_xlabel("Sprint Day")
    ax1.set_ylabel("Daily Tasks Completed")
    ax1.legend(loc="upper left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8)
    ax1_r.legend(loc="lower right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8)

    ax2.plot(
        days,
        daily["rolling_3d_turnaround_hours"],
        color=AMBER,
        linewidth=2.3,
        marker="s",
        markersize=4,
        label="Rolling 3-Day Avg Turnaround (hrs)",
    )
    ax2_r = ax2.twinx()
    ax2_r.plot(
        days,
        daily["sla_compliance_rate"] * 100.0,
        color=BLUE,
        linewidth=2.2,
        linestyle="--",
        marker="^",
        markersize=4,
        label="Daily SLA Compliance (%)",
    )
    ax2_r.axhline(90.0, color=RED, linestyle=":", linewidth=1.3, label="90% SLA Target")
    ax2_r.set_ylim(55, 105)
    ax2_r.tick_params(colors=BLUE, labelsize=9)
    ax2_r.set_ylabel("SLA Compliance (%)", color=BLUE)
    ax2.set_title("Turnaround Velocity vs. SLA Compliance")
    ax2.set_xlabel("Sprint Day")
    ax2.set_ylabel("Turnaround Hours")
    ax2.legend(loc="upper left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8)
    ax2_r.legend(loc="lower left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8)

    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(p1, facecolor=BG)
    plt.close(fig)
    out_paths.append(p1)

    # Chart 2: Annotator Speed-vs-Quality Anomaly Matrix + Week 1 -> Week 2 Drift
    p2 = charts_dir / "02_annotator_speed_vs_quality_matrix.png"
    fig, (ax1, ax2) = _style_fig(
        "Workforce QA Diagnostics: Speed-Gaming Quarantine & Week-over-Week Drift"
    )

    tier_colors = {"TRUSTED": GREEN, "COACHING": AMBER, "QUARANTINE": RED}
    ax1.axvspan(0, 4.2, ymin=0, ymax=0.76, color=RED, alpha=0.12)
    ax1.text(
        2.1,
        47.0,
        "Speed-Gaming\nQuarantine Zone",
        color=RED,
        fontsize=8,
        ha="center",
        fontweight="bold",
    )
    for tier, color in tier_colors.items():
        sub = annotators[annotators["qa_tier"] == tier]
        ax1.scatter(
            sub["avg_minutes_per_task"],
            sub["gold_pass_rate"] * 100.0,
            s=sub["tasks_completed"] * 1.9,
            color=color,
            edgecolors=TEXT,
            linewidths=0.7,
            alpha=0.92,
            label=f"{tier} ({len(sub)})",
        )
        for r in sub.itertuples():
            ax1.annotate(
                r.annotator_id,
                (r.avg_minutes_per_task, r.gold_pass_rate * 100.0),
                xytext=(5, 4),
                textcoords="offset points",
                color=TEXT,
                fontsize=7.5,
            )
    ax1.axhline(85.0, color=GREEN, linestyle=":", linewidth=1.1)
    ax1.set_xlim(1.0, 14.5)
    ax1.set_ylim(38.0, 105.0)
    ax1.set_title("Speed (min/task) vs. Gold Honeypot Pass Rate")
    ax1.set_xlabel("Avg Active Minutes per Task")
    ax1.set_ylabel("Gold-Set Honeypot Pass Rate (%)")
    ax1.legend(loc="lower right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8)

    drift_sorted = annotators.sort_values("wow_gold_delta", ascending=True).head(8)
    y_pos = np.arange(len(drift_sorted))
    ax2.hlines(
        y_pos,
        drift_sorted["week2_gold_pass_rate"] * 100.0,
        drift_sorted["week1_gold_pass_rate"] * 100.0,
        color=GRID,
        linewidth=2.2,
    )
    ax2.scatter(
        drift_sorted["week1_gold_pass_rate"] * 100.0,
        y_pos,
        color=BLUE,
        s=55,
        label="Week 1 Gold Pass %",
        zorder=3,
    )
    ax2.scatter(
        drift_sorted["week2_gold_pass_rate"] * 100.0,
        y_pos,
        color=RED,
        s=55,
        label="Week 2 Gold Pass %",
        zorder=3,
    )
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([f"{r.annotator_id} ({r.qa_tier[:4]})" for r in drift_sorted.itertuples()])
    ax2.set_xlim(30, 105)
    ax2.set_title("Week-1 → Week-2 Gold Quality Drift (Top 8 Movers)")
    ax2.set_xlabel("Gold Honeypot Pass Rate (%)")
    ax2.legend(loc="lower left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8)

    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(p2, facecolor=BG)
    plt.close(fig)
    out_paths.append(p2)

    # Chart 3: Domain Cohen's Kappa Lift (Raw vs Post-Quarantine) + SLA & Honeypot QA
    p3 = charts_dir / "03_domain_kappa_and_honeypot_qa.png"
    fig, (ax1, ax2) = _style_fig("Domain Inter-Annotator Agreement (Cohen's κ) & SLA Risk Matrix")

    x = np.arange(len(domains))
    w = 0.36
    ax1.bar(
        x - w / 2,
        domains["cohens_kappa"],
        width=w,
        color=AMBER,
        label="Raw Cohen's κ (All Annotators)",
    )
    ax1.bar(
        x + w / 2,
        domains["post_quarantine_kappa"],
        width=w,
        color=GREEN,
        label="Clean κ (Post-Quarantine)",
    )
    ax1.axhline(0.75, color=BLUE, linestyle=":", linewidth=1.3, label="Target κ = 0.75")
    ax1.set_xticks(x)
    ax1.set_xticklabels(domains["domain"], rotation=15, ha="right")
    ax1.set_ylim(0.0, 1.05)
    ax1.set_title("Cohen's κ Lift from Quarantining Speed-Gamers")
    ax1.set_ylabel("Cohen's Kappa (κ)")
    ax1.legend(loc="lower right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8)

    ax2.bar(
        x - w / 2,
        domains["sla_compliance_rate"] * 100.0,
        width=w,
        color=BLUE,
        label="SLA Compliance (%)",
    )
    ax2.bar(
        x + w / 2,
        domains["gold_pass_rate"] * 100.0,
        width=w,
        color=INDIGO,
        label="Gold Honeypot Pass (%)",
    )
    ax2.axhline(90.0, color=RED, linestyle=":", linewidth=1.3, label="90% Target")
    ax2.set_xticks(x)
    ax2.set_xticklabels(domains["domain"], rotation=15, ha="right")
    ax2.set_ylim(50, 105)
    ax2.set_title("Domain SLA Compliance vs. Gold Honeypot Accuracy")
    ax2.set_ylabel("Percentage (%)")
    ax2.legend(loc="lower right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8)

    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(p3, facecolor=BG)
    plt.close(fig)
    out_paths.append(p3)

    return out_paths
