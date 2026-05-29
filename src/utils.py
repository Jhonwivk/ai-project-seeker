"""Utility functions for GitHub AI Trending Analyzer."""

import json
import logging
import sys
from pathlib import Path

import yaml
from rich.console import Console
from rich.table import Table

console = Console()


def setup_logging(level: str = "INFO") -> None:
    """Configure logging with both file and console handlers."""
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(log_dir / "analyzer.log", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level.upper(), logging.INFO))
    console_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.addHandler(file_handler)
    root.addHandler(console_handler)


def load_config(config_path: str = "config.yaml") -> dict:
    """Load configuration from YAML file."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def print_summary_table(title: str, data: dict, max_rows: int = 15) -> None:
    """Print a rich table to console."""
    table = Table(title=title, show_lines=True)
    table.add_column("Item", style="cyan")
    table.add_column("Count", style="green", justify="right")

    sorted_data = sorted(data.items(), key=lambda x: x[1], reverse=True)
    for item, count in sorted_data[:max_rows]:
        table.add_row(str(item), str(count))

    console.print(table)


def print_project_table(title: str, projects: list[dict], max_rows: int = 10) -> None:
    """Print a project ranking table to console."""
    table = Table(title=title, show_lines=True)
    table.add_column("#", style="bold", width=3)
    table.add_column("Project", style="cyan")
    table.add_column("Stars", style="yellow", justify="right")
    table.add_column("Language", style="green")
    table.add_column("Direction", style="magenta")

    for i, p in enumerate(projects[:max_rows], 1):
        stars = p.get("total_stars", 0)
        label = f"{stars:,}" if stars < 10000 else f"{stars / 1000:.1f}k"
        table.add_row(
            str(i),
            p.get("full_name", ""),
            label,
            p.get("language", ""),
            p.get("tech_direction", ""),
        )

    console.print(table)


def export_to_csv(data: list[dict], filepath: str) -> None:
    """Export data to CSV file."""
    import csv

    if not data:
        return
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)


def export_to_json(data: list[dict], filepath: str) -> None:
    """Export data to JSON file."""
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
