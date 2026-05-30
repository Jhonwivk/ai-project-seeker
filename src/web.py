"""Web dashboard module.

Serves an interactive web dashboard for AI trending analysis results
using Flask with Chart.js for data visualization.
"""

import base64
import json
import logging
from pathlib import Path

from flask import Flask, render_template, send_from_directory

from .analyzer import AnalysisResult

logger = logging.getLogger(__name__)


def _encode_chart(path: str) -> str:
    """Encode a chart image as base64 data URI."""
    p = Path(path)
    if not p.exists():
        return ""
    data = p.read_bytes()
    return f"data:image/png;base64,{base64.b64encode(data).decode()}"


def _format_number(n: float) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return f"{n:,.0f}"


def build_app(
    result: AnalysisResult,
    chart_paths: list[str],
    config: dict,
) -> Flask:
    """Build a Flask app serving the analysis dashboard.

    Args:
        result: AnalysisResult with analysis data.
        chart_paths: Paths to generated chart PNG files.
        config: Application config dict.

    Returns:
        Configured Flask application.
    """
    template_dir = Path(__file__).parent.parent / "templates"
    static_dir = Path(__file__).parent.parent / "static"
    output_dir = Path(config.get("output", {}).get("output_dir", "output"))

    app = Flask(
        __name__,
        template_folder=str(template_dir),
        static_folder=str(static_dir),
    )

    # Pre-compute template context
    chart_images = {}
    for path in chart_paths:
        name = Path(path).stem
        chart_images[name] = _encode_chart(path)

    # Build top projects list
    top_stars = []
    for p in result.top_by_stars[:15]:
        top_stars.append({
            "full_name": p["full_name"],
            "url": f"https://github.com/{p['full_name']}",
            "total_stars": p["total_stars"],
            "total_stars_fmt": _format_number(p["total_stars"]),
            "total_forks": p.get("total_forks", 0),
            "total_forks_fmt": _format_number(p.get("total_forks", 0)),
            "period_stars": p.get("period_stars", 0),
            "period_stars_fmt": _format_number(p.get("period_stars", 0)),
            "language": p.get("language", "Unknown"),
            "tech_direction": p.get("tech_direction", "unknown"),
            "project_type": p.get("project_type", "unknown"),
            "description": p.get("description", ""),
        })

    top_growth = []
    for p in result.top_by_period_stars[:15]:
        top_growth.append({
            "full_name": p["full_name"],
            "url": f"https://github.com/{p['full_name']}",
            "total_stars": p["total_stars"],
            "total_stars_fmt": _format_number(p["total_stars"]),
            "period_stars": p.get("period_stars", 0),
            "period_stars_fmt": _format_number(p.get("period_stars", 0)),
            "language": p.get("language", "Unknown"),
            "tech_direction": p.get("tech_direction", "unknown"),
        })

    # Sorted distributions for charts
    lang_dist = dict(sorted(
        result.language_distribution.items(), key=lambda x: x[1], reverse=True
    ))
    tech_dist = dict(sorted(
        result.tech_direction_distribution.items(), key=lambda x: x[1], reverse=True
    ))
    type_dist = dict(sorted(
        result.project_type_distribution.items(), key=lambda x: x[1], reverse=True
    ))
    scenario_dist = dict(sorted(
        result.app_scenario_distribution.items(), key=lambda x: x[1], reverse=True
    ))
    owner_dist = dict(sorted(
        result.owner_distribution.items(), key=lambda x: x[1], reverse=True
    )[:15])
    keyword_freq = dict(sorted(
        result.keyword_frequency.items(), key=lambda x: x[1], reverse=True
    )[:20])

    ctx = {
        "total_trending": result.total_trending,
        "total_ai": result.total_ai,
        "ai_ratio": round(result.ai_ratio * 100, 1),
        "total_stars": _format_number(result.total_stars_sum),
        "avg_stars": _format_number(result.avg_stars),
        "median_stars": _format_number(result.median_stars),
        "avg_forks": _format_number(result.avg_forks),
        "avg_period_stars": _format_number(result.avg_period_stars),
        # Distribution data (as JSON for Chart.js)
        "lang_labels": json.dumps(list(lang_dist.keys())),
        "lang_values": json.dumps(list(lang_dist.values())),
        "tech_labels": json.dumps(list(tech_dist.keys())),
        "tech_values": json.dumps(list(tech_dist.values())),
        "type_labels": json.dumps(list(type_dist.keys())),
        "type_values": json.dumps(list(type_dist.values())),
        "scenario_labels": json.dumps(list(scenario_dist.keys())),
        "scenario_values": json.dumps(list(scenario_dist.values())),
        "owner_labels": json.dumps(list(owner_dist.keys())),
        "owner_values": json.dumps(list(owner_dist.values())),
        "keyword_labels": json.dumps(list(keyword_freq.keys())),
        "keyword_values": json.dumps(list(keyword_freq.values())),
        # Period comparison
        "period_comparison": result.period_comparison,
        "period_labels": json.dumps(list(result.period_comparison.keys())),
        "period_counts": json.dumps([v["count"] for v in result.period_comparison.values()]),
        "period_avg_stars": json.dumps([v["avg_stars"] for v in result.period_comparison.values()]),
        # Top projects
        "top_stars": top_stars,
        "top_growth": top_growth,
        # Chart images (base64)
        "charts": chart_images,
        # Distribution dicts for tables
        "lang_dist": lang_dist,
        "tech_dist": tech_dist,
        "type_dist": type_dist,
        "scenario_dist": scenario_dist,
        "owner_dist": owner_dist,
        "keyword_freq": keyword_freq,
        # Scatter data
        "scatter_data": _build_scatter_data(result),
        # Heatmap data
        "heatmap_data": _build_heatmap_data(result),
        # LLM insights (if available)
        "llm_insights": result.llm_insights if result.llm_insights else None,
        # Tech direction ranking
        "direction_ranking": result.direction_ranking if result.direction_ranking else None,
    }

    @app.route("/")
    def dashboard():
        return render_template("dashboard.html", **ctx)

    @app.route("/charts/<path:filename>")
    def serve_chart(filename):
        return send_from_directory(str(output_dir), filename)

    return app


def _build_scatter_data(result: AnalysisResult) -> str:
    """Build scatter chart datasets as JSON."""
    if result.df.empty:
        return json.dumps([])

    df = result.df.drop_duplicates(subset=["full_name"])
    datasets = {}
    colors = [
        "#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3",
        "#937860", "#DA8BC3", "#8C8C8C", "#CCB974", "#64B5CD",
    ]
    for i, (direction, group) in enumerate(df.groupby("tech_direction")):
        datasets[direction] = {
            "label": direction,
            "data": [
                {"x": int(row["total_stars"]), "y": int(row["period_stars"]), "name": row["full_name"]}
                for _, row in group.iterrows()
            ],
            "backgroundColor": colors[i % len(colors)] + "B3",
            "borderColor": colors[i % len(colors)],
            "borderWidth": 1,
        }
    return json.dumps(list(datasets.values()))


def _build_heatmap_data(result: AnalysisResult) -> str:
    """Build heatmap data as JSON for the dashboard."""
    cross = result.language_by_direction
    if not cross:
        return json.dumps({"languages": [], "directions": [], "values": []})

    import pandas as pd
    df = pd.DataFrame(cross).fillna(0).astype(int)
    top_langs = df.sum(axis=1).nlargest(10).index.tolist()
    df = df.loc[df.index.isin(top_langs)]

    return json.dumps({
        "languages": df.index.tolist(),
        "directions": df.columns.tolist(),
        "values": df.values.tolist(),
    })


def run_web(
    result: AnalysisResult,
    chart_paths: list[str],
    config: dict,
    host: str = "0.0.0.0",
    port: int = 5000,
) -> None:
    """Start the web dashboard server."""
    app = build_app(result, chart_paths, config)
    logger.info("Starting web dashboard on http://%s:%d", host, port)
    app.run(host=host, port=port, debug=False)
