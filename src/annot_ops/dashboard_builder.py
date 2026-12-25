"""Self-contained interactive Executive Annotation Ops & QA HTML Dashboard builder."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def build_interactive_dashboard(analytics: dict[str, Any], out_path: Path) -> Path:
    """Emit a standalone interactive HTML dashboard (zero backend required, GitHub Pages ready)."""
    payload = {
        "kpis": analytics["kpis"],
        "domains": analytics["domains_df"].to_dict(orient="records"),
        "annotators": analytics["annotators_df"].to_dict(orient="records"),
        "daily": analytics["daily_df"].to_dict(orient="records"),
        "priority": analytics["priority_df"].to_dict(orient="records"),
        "alerts": analytics["alerts"],
    }
    data_json = json.dumps(payload, default=str)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Annotation Ops &amp; QA Control Tower — 500-Task Executive Dashboard</title>
  <style>
    :root {{
      --bg: #0b1120; --surface: #111827; --surface2: #1e293b; --border: #334155;
      --text: #f1f5f9; --muted: #94a3b8; --blue: #38bdf8; --indigo: #818cf8;
      --green: #34d399; --amber: #fbbf24; --red: #f87171;
      --font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; background: radial-gradient(circle at top right, #172554 0%, var(--bg) 48%);
      color: var(--text); font-family: var(--font); line-height: 1.45;
    }}
    header {{
      border-bottom: 1px solid var(--border); background: rgba(11,17,32,0.92);
      position: sticky; top: 0; z-index: 20; backdrop-filter: blur(8px);
    }}
    .wrap {{ max-width: 1280px; margin: 0 auto; padding: 18px 20px; }}
    .hdr {{ display: flex; justify-content: space-between; align-items: center; gap: 14px; flex-wrap: wrap; }}
    .hdr h1 {{ margin: 0; font-size: 1.25rem; }}
    .hdr p {{ margin: 2px 0 0; font-size: 0.84rem; color: var(--muted); }}
    .controls {{ display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }}
    select {{
      background: var(--surface2); color: var(--text); border: 1px solid var(--border);
      border-radius: 8px; padding: 7px 10px; font-size: 0.84rem;
    }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); gap: 12px; margin-bottom: 18px; }}
    .kpi {{
      background: rgba(17,24,39,0.92); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px;
    }}
    .kpi .lbl {{ font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); font-weight: 600; }}
    .kpi .val {{ font-size: 1.55rem; font-weight: 700; font-family: var(--mono); margin-top: 4px; }}
    .kpi .sub {{ font-size: 0.78rem; color: var(--muted); margin-top: 2px; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(440px, 1fr)); gap: 16px; margin-bottom: 18px; }}
    .card {{
      background: rgba(17,24,39,0.92); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; margin-bottom: 16px;
    }}
    .card h2 {{ margin: 0 0 10px; font-size: 1.02rem; }}
    .badge {{
      display: inline-block; padding: 2px 8px; border-radius: 6px; font-size: 0.72rem;
      font-weight: 700; font-family: var(--mono); text-transform: uppercase;
    }}
    .TRUSTED, .OK {{ background: rgba(52,211,153,0.16); color: var(--green); }}
    .COACHING, .MEDIUM {{ background: rgba(251,191,36,0.16); color: var(--amber); }}
    .QUARANTINE, .CRITICAL, .HIGH {{ background: rgba(248,113,113,0.18); color: var(--red); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; }}
    th, td {{ border-bottom: 1px solid var(--border); padding: 8px 8px; text-align: left; }}
    th {{ color: var(--muted); font-size: 0.74rem; text-transform: uppercase; }}
    .bar-track {{ background: #0f172a; border-radius: 6px; height: 8px; width: 100px; display: inline-block; overflow: hidden; vertical-align: middle; }}
    .bar-fill {{ height: 100%; border-radius: 6px; }}
    svg {{ width: 100%; height: auto; display: block; }}
    .alert-row {{
      border: 1px solid var(--border); border-left: 3px solid var(--red); border-radius: 8px;
      padding: 10px 12px; margin-bottom: 10px; background: #0f172a;
    }}
    .alert-row.HIGH {{ border-left-color: var(--amber); }}
    .alert-row.MEDIUM {{ border-left-color: var(--blue); }}
  </style>
</head>
<body>
  <header>
    <div class="wrap hdr">
      <div>
        <h1>Annotation Ops &amp; QA Control Tower</h1>
        <p>500-Task Multi-Annotator Pipeline · Cohen's Kappa (κ) · Gold-Set Honeypots · SLA &amp; Risk Governance</p>
      </div>
      <div class="controls">
        <select id="domainFilter" onchange="renderAll()">
          <option value="ALL">All Domains</option>
        </select>
        <select id="tierFilter" onchange="renderAll()">
          <option value="ALL">All QA Tiers</option>
          <option value="TRUSTED">TRUSTED</option>
          <option value="COACHING">COACHING</option>
          <option value="QUARANTINE">QUARANTINE</option>
        </select>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="kpi-grid" id="kpiStrip"></section>

    <div class="grid-2">
      <div class="card">
        <h2>Annotator Speed vs. Gold Honeypot Quality Matrix</h2>
        <div id="scatterChart"></div>
      </div>
      <div class="card">
        <h2>14-Day 500-Task Burn-Up &amp; SLA Compliance Trend</h2>
        <div id="burnupChart"></div>
      </div>
    </div>

    <div class="card">
      <h2>Domain Inter-Annotator Agreement (Cohen's κ) &amp; SLA Matrix</h2>
      <div style="overflow-x:auto;"><table id="domainTable"></table></div>
    </div>

    <div class="card">
      <h2>Workforce QA Scorecard (Filterable by Domain &amp; QA Tier)</h2>
      <div style="overflow-x:auto;"><table id="annotatorTable"></table></div>
    </div>

    <div class="card">
      <h2>Executive Risk Register &amp; Quarantine Action Center</h2>
      <div id="alertList"></div>
    </div>
  </main>

  <script>
    const DATA = {data_json};

    function initFilters() {{
      const domSel = document.getElementById('domainFilter');
      DATA.domains.forEach(d => {{
        const opt = document.createElement('option');
        opt.value = d.domain; opt.textContent = d.domain;
        domSel.appendChild(opt);
      }});
    }}

    function renderKpis() {{
      const k = DATA.kpis;
      const cards = [
        ['Total Tasks (Dual-Labeled)', k.total_tasks, `${{k.total_primary_annotations}} primary annotations · ${{k.throughput_tasks_per_day}}/day`, 'var(--blue)'],
        ["Overall Cohen's κ", k.overall_cohens_kappa.toFixed(3), `Clean Post-Quarantine: ${{k.post_quarantine_cohens_kappa.toFixed(3)}} (+${{k.kappa_lift_from_quarantine.toFixed(3)}})`, 'var(--green)'],
        ['Gold Honeypot Pass Rate', (k.overall_gold_pass_rate*100).toFixed(1)+'%', `${{k.gold_honeypot_evals}} hidden honeypot checks`, k.overall_gold_pass_rate>=0.85?'var(--green)':'var(--amber)'],
        ['SLA Compliance', (k.overall_sla_compliance_rate*100).toFixed(1)+'%', `${{k.sla_breached_tasks}} breached · P50 ${{k.turnaround_p50_hours}}h / P90 ${{k.turnaround_p90_hours}}h`, k.overall_sla_compliance_rate>=0.9?'var(--green)':'var(--amber)'],
        ['Quarantined Annotators', k.quarantined_annotators_count, `${{k.coaching_annotators_count}} Coaching · ${{k.trusted_annotators_count}} Trusted`, 'var(--red)'],
        ['Sprint Spend & Cost/Task', '$'+k.total_sprint_spend_usd.toLocaleString(), `$${{k.avg_cost_per_task_usd.toFixed(2)}}/task · $${{k.adjudication_rework_spend_usd.toFixed(0)}} rework`, 'var(--indigo)']
      ];
      document.getElementById('kpiStrip').innerHTML = cards.map(([l,v,s,c]) => `
        <div class="kpi">
          <div class="lbl">${{l}}</div>
          <div class="val" style="color:${{c}}">${{v}}</div>
          <div class="sub">${{s}}</div>
        </div>
      `).join('');
    }}

    function renderScatter(rows) {{
      const W=520, H=260, pad=38;
      const xScale = m => pad + ((Math.min(Math.max(m,1),14)-1)/13)*(W-2*pad);
      const yScale = p => H-pad - ((Math.min(Math.max(p,40),102)-40)/62)*(H-2*pad);
      const colors = {{TRUSTED:'#34d399', COACHING:'#fbbf24', QUARANTINE:'#f87171'}};
      const qx = xScale(4.2), qy = yScale(78);
      let dots = rows.map(r => {{
        const cx = xScale(r.avg_minutes_per_task).toFixed(1);
        const cy = yScale(r.gold_pass_rate*100).toFixed(1);
        const rad = Math.max(5, Math.min(11, r.tasks_completed/10)).toFixed(1);
        return `<circle cx="${{cx}}" cy="${{cy}}" r="${{rad}}" fill="${{colors[r.qa_tier]}}" stroke="#f8fafc" stroke-width="1"><title>${{r.annotator_id}} ${{r.full_name}}: ${{r.avg_minutes_per_task}}m, Gold ${{(r.gold_pass_rate*100).toFixed(1)}}%, κ=${{r.cohens_kappa}}</title></circle>
                <text x="${{Number(cx)+7}}" y="${{Number(cy)+3}}" fill="#cbd5e1" font-size="9">${{r.annotator_id}}</text>`;
      }}).join('');
      document.getElementById('scatterChart').innerHTML = `
        <svg viewBox="0 0 ${{W}} ${{H}}">
          <rect x="${{pad}}" y="${{qy}}" width="${{qx-pad}}" height="${{H-pad-qy}}" fill="rgba(248,113,113,0.14)" />
          <text x="${{(pad+qx)/2}}" y="${{H-pad-10}}" fill="#f87171" font-size="9" text-anchor="middle">Speed-Gaming Zone</text>
          <line x1="${{pad}}" y1="${{H-pad}}" x2="${{W-pad}}" y2="${{H-pad}}" stroke="#334155"/>
          <line x1="${{pad}}" y1="${{pad}}" x2="${{pad}}" y2="${{H-pad}}" stroke="#334155"/>
          <line x1="${{pad}}" y1="${{yScale(85)}}" x2="${{W-pad}}" y2="${{yScale(85)}}" stroke="#34d399" stroke-dasharray="4 4"/>
          <text x="${{W/2}}" y="${{H-8}}" fill="#94a3b8" font-size="10" text-anchor="middle">Avg Active Minutes / Task</text>
          <text x="12" y="${{H/2}}" fill="#94a3b8" font-size="10" transform="rotate(-90 12 ${{H/2}})" text-anchor="middle">Gold Pass (%)</text>
          ${{dots}}
        </svg>`;
    }}

    function renderBurnup() {{
      const W=520, H=260, pad=38;
      const d = DATA.daily;
      const maxCum = Math.max(...d.map(x => x.cumulative_tasks), 500);
      const xS = i => pad + (i/(d.length-1))*(W-2*pad);
      const yCum = v => H-pad - (v/maxCum)*(H-2*pad);
      const ySla = v => H-pad - ((v*100 - 50)/55)*(H-2*pad);
      const cumPts = d.map((x,i) => `${{xS(i).toFixed(1)}},${{yCum(x.cumulative_tasks).toFixed(1)}}`).join(' ');
      const slaPts = d.map((x,i) => `${{xS(i).toFixed(1)}},${{ySla(x.sla_compliance_rate).toFixed(1)}}`).join(' ');
      const bars = d.map((x,i) => {{
        const bh = (x.tasks_completed/65)*(H-2*pad);
        return `<rect x="${{(xS(i)-8).toFixed(1)}}" y="${{(H-pad-bh).toFixed(1)}}" width="16" height="${{bh.toFixed(1)}}" fill="rgba(56,189,248,0.28)" rx="3"/>`;
      }}).join('');
      document.getElementById('burnupChart').innerHTML = `
        <svg viewBox="0 0 ${{W}} ${{H}}">
          ${{bars}}
          <polyline fill="none" stroke="#34d399" stroke-width="2.5" points="${{cumPts}}" />
          <polyline fill="none" stroke="#fbbf24" stroke-width="2" stroke-dasharray="4 3" points="${{slaPts}}" />
          <line x1="${{pad}}" y1="${{H-pad}}" x2="${{W-pad}}" y2="${{H-pad}}" stroke="#334155"/>
          <text x="${{W/2}}" y="${{H-8}}" fill="#94a3b8" font-size="10" text-anchor="middle">Sprint Day (1–14) · Green: Cumulative Burn-Up · Amber: Daily SLA %</text>
        </svg>`;
    }}

    function renderAll() {{
      const dom = document.getElementById('domainFilter').value;
      const tier = document.getElementById('tierFilter').value;
      const filtDom = DATA.domains.filter(d => dom==='ALL' || d.domain===dom);
      const filtAnn = DATA.annotators.filter(a => (dom==='ALL' || a.primary_domain===dom) && (tier==='ALL' || a.qa_tier===tier));

      renderKpis();
      renderScatter(filtAnn);
      renderBurnup();

      document.getElementById('domainTable').innerHTML = `
        <thead><tr><th>Domain</th><th>Tasks</th><th>Raw κ</th><th>Post-Quarantine κ</th><th>Gold Pass</th><th>SLA Compliance</th><th>Adjudication %</th><th>Cost/Task</th></tr></thead>
        <tbody>${{filtDom.map(d => `
          <tr>
            <td><code>${{d.domain}}</code></td><td>${{d.total_tasks}}</td>
            <td>${{d.cohens_kappa.toFixed(3)}}</td><td><strong style="color:var(--green)">${{d.post_quarantine_kappa.toFixed(3)}}</strong></td>
            <td>${{(d.gold_pass_rate*100).toFixed(1)}}%</td>
            <td>${{(d.sla_compliance_rate*100).toFixed(1)}}%</td>
            <td>${{(d.adjudication_rate*100).toFixed(1)}}%</td><td>$${{d.cost_per_task_usd.toFixed(2)}}</td>
          </tr>`).join('')}}</tbody>`;

      document.getElementById('annotatorTable').innerHTML = `
        <thead><tr><th>Annotator</th><th>Domain</th><th>Tasks</th><th>Avg Min</th><th>Gold Pass</th><th>W1 → W2</th><th>Cohen's κ</th><th>QA Tier</th></tr></thead>
        <tbody>${{filtAnn.map(a => `
          <tr>
            <td><code>${{a.annotator_id}}</code> ${{a.full_name}}</td><td><code>${{a.primary_domain}}</code></td>
            <td>${{a.tasks_completed}}</td><td>${{a.avg_minutes_per_task.toFixed(1)}}m</td>
            <td>${{(a.gold_pass_rate*100).toFixed(1)}}%</td>
            <td>${{(a.week1_gold_pass_rate*100).toFixed(0)}}% → ${{(a.week2_gold_pass_rate*100).toFixed(0)}}%</td>
            <td>${{a.cohens_kappa.toFixed(3)}}</td><td><span class="badge ${{a.qa_tier}}">${{a.qa_tier}}</span></td>
          </tr>`).join('')}}</tbody>`;

      document.getElementById('alertList').innerHTML = DATA.alerts.map(al => `
        <div class="alert-row ${{al.severity}}">
          <div><span class="badge ${{al.severity}}">${{al.severity}}</span> <code>${{al.alert_id}}</code> · <strong>${{al.entity_id}}</strong></div>
          <div style="margin-top:4px;">${{al.summary}}</div>
          <div style="margin-top:4px; color:var(--blue); font-size:0.82rem;"><strong>Action:</strong> ${{al.recommended_action}}</div>
        </div>
      `).join('');
    }}

    initFilters();
    renderAll();
  </script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return out_path
