#!/usr/bin/env python3
"""GitHub AI Trending Analyzer - Main entry point.

Automated analysis of AI-related projects on GitHub Trending.
Supports daily/weekly/monthly scraping, classification, analysis,
visualization, and report generation.

Usage:
    python main.py                          # Full pipeline (scrape + analyze)
    python main.py --scrape-only            # Only scrape data
    python main.py --analyze-only           # Analyze existing data
    python main.py --periods daily weekly   # Specific periods
    python main.py --fetch-topics           # Also fetch repo topics (slower)
    python main.py --schedule               # Run on schedule
"""

import argparse
import logging
import sys
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import schedule as schedule_lib
from rich.console import Console
from rich.panel import Panel

from src.analyzer import TrendingAnalyzer
from src.classifier import AIProjectClassifier
from src.reporter import ReportGenerator
from src.scraper import GitHubTrendingScraper
from src.utils import (
    export_to_csv,
    export_to_json,
    load_config,
    print_project_table,
    print_summary_table,
    setup_logging,
)
from src.visualizer import TrendingVisualizer
from src.web import run_web
from src.llm_analyzer import LLMAnalyzer

console = Console()
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="GitHub AI Trending Analyzer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to configuration file (default: config.yaml)",
    )
    parser.add_argument(
        "--scrape-only",
        action="store_true",
        help="Only scrape data, skip analysis",
    )
    parser.add_argument(
        "--analyze-only",
        action="store_true",
        help="Only analyze existing data (skip scraping)",
    )
    parser.add_argument(
        "--data-file",
        help="Path to existing data file for --analyze-only mode",
    )
    parser.add_argument(
        "--periods",
        nargs="+",
        choices=["daily", "weekly", "monthly"],
        help="Trending periods to scrape",
    )
    parser.add_argument(
        "--languages",
        nargs="+",
        help="Programming languages to filter",
    )
    parser.add_argument(
        "--fetch-topics",
        action="store_true",
        help="Fetch repository topics (slower, more accurate classification)",
    )
    parser.add_argument(
        "--no-charts",
        action="store_true",
        help="Skip chart generation",
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="Skip report generation",
    )
    parser.add_argument(
        "--schedule",
        action="store_true",
        help="Run on schedule (configured in config.yaml)",
    )
    parser.add_argument(
        "--enrich",
        action="store_true",
        help="Enrich projects with GitHub API data (issues, PRs, contributors)",
    )
    parser.add_argument(
        "--llm",
        action="store_true",
        help="Enable LLM-powered deep analysis (requires OPENAI_API_KEY)",
    )
    parser.add_argument(
        "--llm-provider",
        default=None,
        choices=["openai", "glm", "deepseek"],
        help="LLM provider (default: from config or openai)",
    )
    parser.add_argument(
        "--llm-model",
        default=None,
        help="LLM model to use (default: from config or auto-detected)",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Launch web dashboard after analysis",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=5000,
        help="Port for web dashboard (default: 5000)",
    )
    parser.add_argument(
        "--output-dir",
        help="Override output directory",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level",
    )
    return parser.parse_args()


def run_pipeline(config: dict, args: argparse.Namespace) -> None:
    """Execute the full analysis pipeline."""
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    data_dir = Path(config.get("output", {}).get("data_dir", "data"))
    output_dir = Path(args.output_dir or config.get("output", {}).get("output_dir", "output"))
    data_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Override output dir in config
    config.setdefault("output", {})["output_dir"] = str(output_dir)

    console.print(
        Panel(
            "[bold blue]GitHub AI Trending Analyzer[/bold blue]\n"
            f"Timestamp: {timestamp}",
            title="Starting Analysis",
            border_style="blue",
        )
    )

    # Step 1: Scrape or load data
    if args.analyze_only:
        data_file = args.data_file
        if not data_file:
            # Find latest data file
            data_files = sorted(data_dir.glob("trending_*.json"))
            if not data_files:
                console.print("[red]No data files found. Run without --analyze-only first.[/red]")
                sys.exit(1)
            data_file = str(data_files[-1])
        console.print(f"[yellow]Loading existing data from {data_file}[/yellow]")
        projects = GitHubTrendingScraper.load_projects(data_file)
        console.print(f"[green]Loaded {len(projects)} projects[/green]")
    else:
        console.print("[bold]Step 1/5: Scraping GitHub Trending...[/bold]")
        scraper = GitHubTrendingScraper(config)
        projects = scraper.scrape_trending(
            periods=args.periods,
            languages=args.languages,
            fetch_topics=args.fetch_topics,
        )
        data_file = str(data_dir / f"trending_{timestamp}.json")
        scraper.save_projects(projects, data_file)
        console.print(f"[green]Scraped {len(projects)} projects, saved to {data_file}[/green]")

    if args.scrape_only:
        console.print("[green]Scrape-only mode: done.[/green]")
        return

    if not projects:
        console.print("[red]No projects found. Exiting.[/red]")
        return

    # Enrich with GitHub API data (optional)
    if args.enrich or args.llm:
        console.print("[bold cyan]Enriching projects with GitHub API data (issues, PRs, contributors)...[/bold cyan]")
        enrich_scraper = GitHubTrendingScraper(config)
        enrich_scraper.enrich_projects(projects, max_projects=50)
        console.print("[green]Enrichment complete[/green]")

    # Step 2: Classify projects
    console.print("[bold]Step 2/5: Classifying AI projects...[/bold]")
    classifier = AIProjectClassifier(config)
    classified = classifier.classify(projects)
    ai_projects = classifier.get_ai_projects(classified)
    console.print(
        f"[green]Found {len(ai_projects)} AI projects out of {len(classified)} total "
        f"({len(ai_projects) / len(classified) * 100:.1f}%)[/green]"
    )

    # Step 3: Analyze
    console.print("[bold]Step 3/5: Analyzing data...[/bold]")
    analyzer = TrendingAnalyzer(config)
    result = analyzer.analyze(classified, ai_projects)

    # Print console summaries
    print_summary_table("Language Distribution", result.language_distribution)
    print_summary_table("Tech Direction Distribution", result.tech_direction_distribution)
    print_summary_table("Project Type Distribution", result.project_type_distribution)
    print_project_table("Top AI Projects by Stars", result.top_by_stars)
    print_project_table("Top AI Projects by Growth", result.top_by_period_stars)

    # Step 4: Generate charts
    chart_paths = []
    if not args.no_charts:
        console.print("[bold]Step 4/5: Generating visualization charts...[/bold]")
        visualizer = TrendingVisualizer(config)
        chart_paths = visualizer.generate_all_charts(result)
        console.print(f"[green]Generated {len(chart_paths)} charts[/green]")
    else:
        console.print("[yellow]Step 4/5: Chart generation skipped[/yellow]")

    # Step 5: Generate report
    if not args.no_report:
        console.print("[bold]Step 5/5: Generating analysis report...[/bold]")
        reporter = ReportGenerator(config)
        report_path = reporter.generate_report(result, chart_paths)
        console.print(f"[green]Report saved to {report_path}[/green]")
    else:
        console.print("[yellow]Step 5/5: Report generation skipped[/yellow]")

    # Export CSV
    if not result.df.empty:
        csv_path = str(output_dir / f"ai_projects_{timestamp}.csv")
        result.df.to_csv(csv_path, index=False, encoding="utf-8")
        console.print(f"[green]CSV exported to {csv_path}[/green]")

    # Export classified data as JSON
    ai_data = []
    for cp in ai_projects:
        entry = asdict(cp.project)
        entry["ai_confidence"] = cp.ai_confidence
        entry["project_type"] = cp.project_type
        entry["tech_direction"] = cp.tech_direction
        entry["app_scenario"] = cp.app_scenario
        entry["matched_keywords"] = cp.matched_keywords
        ai_data.append(entry)
    json_path = str(output_dir / f"ai_projects_{timestamp}.json")
    export_to_json(ai_data, json_path)
    console.print(f"[green]JSON exported to {json_path}[/green]")

    # LLM Analysis (optional)
    if args.llm:
        console.print("[bold magenta]Step 6: LLM Deep Analysis...[/bold magenta]")
        if args.llm_provider:
            config.setdefault("llm", {})["provider"] = args.llm_provider
        if args.llm_model:
            config.setdefault("llm", {})["model"] = args.llm_model
        llm = LLMAnalyzer(config)
        llm_insights = llm.analyze(result, ai_projects)
        if llm_insights.executive_summary:
            result.llm_insights = {
                "executive_summary": llm_insights.executive_summary,
                "trend_analysis": llm_insights.trend_analysis,
                "tech_direction_insights": llm_insights.tech_direction_insights,
                "competitive_landscape": llm_insights.competitive_landscape,
                "emerging_patterns": llm_insights.emerging_patterns,
                "investment_signals": llm_insights.investment_signals,
                "recommendations": llm_insights.recommendations,
                "model_used": llm_insights.model_used,
            }
            console.print("[green]LLM analysis complete[/green]")
        else:
            console.print("[yellow]LLM analysis skipped (no API key or API error)[/yellow]")

    # Summary
    console.print(
        Panel(
            f"[bold green]Analysis Complete![/bold green]\n\n"
            f"Total Trending Projects: {result.total_trending}\n"
            f"AI Projects Found: {result.total_ai} ({result.ai_ratio * 100:.1f}%)\n"
            f"Charts Generated: {len(chart_paths)}\n"
            f"Output Directory: {output_dir}",
            title="Summary",
            border_style="green",
        )
    )

    # Launch web dashboard if requested
    if args.web:
        console.print("[bold blue]Launching web dashboard...[/bold blue]")
        run_web(result, chart_paths, config, port=args.port)


def run_scheduled(config: dict, args: argparse.Namespace) -> None:
    """Run the pipeline on a schedule."""
    sched_config = config.get("schedule", {})
    daily_time = sched_config.get("daily_time", "08:00")

    console.print(
        f"[bold blue]Scheduled mode: will run daily at {daily_time} UTC[/bold blue]"
    )

    schedule_lib.every().day.at(daily_time).do(run_pipeline, config=config, args=args)

    # Run immediately on start
    run_pipeline(config, args)

    while True:
        schedule_lib.run_pending()
        time.sleep(60)


def main() -> None:
    args = parse_args()
    setup_logging(args.log_level)

    try:
        config = load_config(args.config)
    except FileNotFoundError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)

    if args.schedule:
        run_scheduled(config, args)
    else:
        run_pipeline(config, args)


if __name__ == "__main__":
    main()
