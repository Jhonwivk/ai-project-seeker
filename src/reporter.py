"""Report generation module.

Generates comprehensive Markdown reports from analysis results,
including summary statistics, rankings, and chart references.
"""

import logging
from datetime import datetime
from pathlib import Path

from .analyzer import AnalysisResult

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generates Markdown analysis reports."""

    def __init__(self, config: dict):
        out_config = config.get("output", {})
        self.output_dir = Path(out_config.get("output_dir", "output"))
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _format_number(self, n: float) -> str:
        if n >= 1_000_000:
            return f"{n / 1_000_000:.1f}M"
        if n >= 1_000:
            return f"{n / 1_000:.1f}K"
        return f"{n:,.0f}"

    def _table_row(self, cells: list[str]) -> str:
        return "| " + " | ".join(str(c) for c in cells) + " |"

    def _table_header(self, headers: list[str]) -> str:
        header = self._table_row(headers)
        separator = "| " + " | ".join("---" for _ in headers) + " |"
        return f"{header}\n{separator}"

    def generate_report(self, result: AnalysisResult, chart_paths: list[str]) -> str:
        """Generate a comprehensive Markdown report.

        Args:
            result: AnalysisResult with analysis data.
            chart_paths: List of chart file paths.

        Returns:
            Path to the generated report file.
        """
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        report_date = datetime.utcnow().strftime("%Y%m%d")

        sections = [
            self._header(now),
            self._executive_summary(result),
            self._overview_stats(result),
            self._language_analysis(result),
            self._tech_direction_analysis(result),
            self._project_type_analysis(result),
            self._app_scenario_analysis(result),
            self._top_projects(result),
            self._growth_analysis(result),
            self._period_analysis(result),
            self._keyword_analysis(result),
            self._org_analysis(result),
            self._llm_insights_section(result),
            self._charts_section(chart_paths),
            self._methodology(),
            self._footer(),
        ]

        report_content = "\n\n".join(sections)

        filepath = self.output_dir / f"ai_trending_report_{report_date}.md"
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report_content)

        logger.info("Generated report: %s", filepath)
        return str(filepath)

    def _header(self, timestamp: str) -> str:
        return f"""# GitHub Trending AI Projects Analysis Report

> Generated: {timestamp}
> Data Source: GitHub Trending (https://github.com/trending)

---"""

    def _executive_summary(self, result: AnalysisResult) -> str:
        top_lang = max(result.language_distribution, key=result.language_distribution.get) if result.language_distribution else "N/A"
        top_dir = max(result.tech_direction_distribution, key=result.tech_direction_distribution.get) if result.tech_direction_distribution else "N/A"
        top_type = max(result.project_type_distribution, key=result.project_type_distribution.get) if result.project_type_distribution else "N/A"

        return f"""## Executive Summary

This report analyzes **{result.total_trending}** projects from GitHub Trending,
identifying **{result.total_ai}** AI-related projects (**{result.ai_ratio * 100:.1f}%** of total).

**Key Findings:**
- **Dominant Language:** {top_lang} leads AI project development
- **Hottest Direction:** {top_dir} is the most active technology direction
- **Common Type:** {top_type} projects are most prevalent
- **Total Stars:** {self._format_number(result.total_stars_sum)} across all AI projects
- **Average Stars:** {self._format_number(result.avg_stars)} per project"""

    def _overview_stats(self, result: AnalysisResult) -> str:
        return f"""## Overview Statistics

| Metric | Value |
| --- | --- |
| Total Trending Projects | {result.total_trending} |
| AI-Related Projects | {result.total_ai} |
| AI Project Ratio | {result.ai_ratio * 100:.1f}% |
| Total Stars (AI) | {self._format_number(result.total_stars_sum)} |
| Average Stars | {self._format_number(result.avg_stars)} |
| Median Stars | {self._format_number(result.median_stars)} |
| Average Forks | {self._format_number(result.avg_forks)} |
| Average Period Stars | {self._format_number(result.avg_period_stars)} |"""

    def _language_analysis(self, result: AnalysisResult) -> str:
        if not result.language_distribution:
            return "## Programming Language Analysis\n\nNo data available."

        lines = ["## Programming Language Analysis\n"]
        lines.append(self._table_header(["Rank", "Language", "Projects", "Percentage"]))
        total = sum(result.language_distribution.values())
        for rank, (lang, count) in enumerate(
            sorted(result.language_distribution.items(), key=lambda x: x[1], reverse=True),
            1,
        ):
            pct = count / total * 100 if total else 0
            lines.append(self._table_row([rank, lang, count, f"{pct:.1f}%"]))
            if rank >= 15:
                break
        return "\n".join(lines)

    def _tech_direction_analysis(self, result: AnalysisResult) -> str:
        if not result.tech_direction_distribution:
            return "## Technology Direction Analysis\n\nNo data available."

        lines = ["## Technology Direction Analysis\n"]
        lines.append(self._table_header(["Direction", "Projects", "Percentage"]))
        total = sum(result.tech_direction_distribution.values())
        for direction, count in sorted(
            result.tech_direction_distribution.items(), key=lambda x: x[1], reverse=True
        ):
            pct = count / total * 100 if total else 0
            lines.append(self._table_row([direction, count, f"{pct:.1f}%"]))
        return "\n".join(lines)

    def _project_type_analysis(self, result: AnalysisResult) -> str:
        if not result.project_type_distribution:
            return "## Project Type Analysis\n\nNo data available."

        lines = ["## Project Type Analysis\n"]
        lines.append(self._table_header(["Type", "Projects", "Percentage"]))
        total = sum(result.project_type_distribution.values())
        for ptype, count in sorted(
            result.project_type_distribution.items(), key=lambda x: x[1], reverse=True
        ):
            pct = count / total * 100 if total else 0
            lines.append(self._table_row([ptype, count, f"{pct:.1f}%"]))
        return "\n".join(lines)

    def _app_scenario_analysis(self, result: AnalysisResult) -> str:
        if not result.app_scenario_distribution:
            return "## Application Scenario Analysis\n\nNo data available."

        lines = ["## Application Scenario Analysis\n"]
        lines.append(self._table_header(["Scenario", "Projects", "Percentage"]))
        total = sum(result.app_scenario_distribution.values())
        for scenario, count in sorted(
            result.app_scenario_distribution.items(), key=lambda x: x[1], reverse=True
        ):
            pct = count / total * 100 if total else 0
            lines.append(self._table_row([scenario, count, f"{pct:.1f}%"]))
        return "\n".join(lines)

    def _top_projects(self, result: AnalysisResult) -> str:
        lines = ["## Top AI Projects\n"]

        # By total stars
        lines.append("### Top by Total Stars\n")
        lines.append(
            self._table_header(
                ["Rank", "Project", "Stars", "Forks", "Language", "Direction"]
            )
        )
        for rank, p in enumerate(result.top_by_stars[:15], 1):
            lines.append(
                self._table_row(
                    [
                        rank,
                        f"[{p['full_name']}](https://github.com/{p['full_name']})",
                        self._format_number(p["total_stars"]),
                        self._format_number(p["total_forks"]),
                        p["language"],
                        p["tech_direction"],
                    ]
                )
            )

        lines.append("")

        # By period growth
        lines.append("### Top by Period Growth (Stars Gained)\n")
        lines.append(
            self._table_header(
                ["Rank", "Project", "Period Stars", "Total Stars", "Language", "Direction"]
            )
        )
        for rank, p in enumerate(result.top_by_period_stars[:15], 1):
            lines.append(
                self._table_row(
                    [
                        rank,
                        f"[{p['full_name']}](https://github.com/{p['full_name']})",
                        self._format_number(p["period_stars"]),
                        self._format_number(p["total_stars"]),
                        p["language"],
                        p["tech_direction"],
                    ]
                )
            )

        return "\n".join(lines)

    def _growth_analysis(self, result: AnalysisResult) -> str:
        if result.df.empty:
            return "## Growth Analysis\n\nNo data available."

        df = result.df.drop_duplicates(subset=["full_name"])
        high_growth = df[df["period_stars"] > df["period_stars"].quantile(0.75)] if len(df) > 4 else df

        lines = ["## Growth Analysis\n"]
        lines.append(
            f"- **High-growth projects** (top 25% by period stars): {len(high_growth)}"
        )

        if not high_growth.empty:
            top_growth_langs = high_growth["language"].value_counts().head(5)
            lines.append(
                "- **Top languages in high-growth projects:** "
                + ", ".join(f"{l} ({c})" for l, c in top_growth_langs.items())
            )
            top_growth_dirs = high_growth["tech_direction"].value_counts().head(5)
            lines.append(
                "- **Top directions in high-growth projects:** "
                + ", ".join(f"{d} ({c})" for d, c in top_growth_dirs.items())
            )

        return "\n".join(lines)

    def _period_analysis(self, result: AnalysisResult) -> str:
        if not result.period_comparison:
            return "## Period Comparison\n\nNo data available."

        lines = ["## Period Comparison\n"]
        lines.append(
            self._table_header(["Period", "AI Projects", "Avg Stars", "Avg Period Stars"])
        )
        for period, data in result.period_comparison.items():
            lines.append(
                self._table_row(
                    [
                        period,
                        data["count"],
                        self._format_number(data["avg_stars"]),
                        self._format_number(data["avg_period_stars"]),
                    ]
                )
            )

        for period, data in result.period_comparison.items():
            if data.get("top_languages"):
                lines.append(f"\n**{period.capitalize()} - Top Languages:** " + ", ".join(
                    f"{l} ({c})" for l, c in list(data["top_languages"].items())[:5]
                ))

        return "\n".join(lines)

    def _keyword_analysis(self, result: AnalysisResult) -> str:
        if not result.keyword_frequency:
            return "## Keyword Analysis\n\nNo data available."

        lines = ["## Keyword Analysis\n"]
        lines.append("Most frequently matched AI keywords:\n")
        lines.append(self._table_header(["Rank", "Keyword", "Frequency"]))
        for rank, (kw, freq) in enumerate(
            sorted(result.keyword_frequency.items(), key=lambda x: x[1], reverse=True)[:20],
            1,
        ):
            lines.append(self._table_row([rank, f"`{kw}`", freq]))
        return "\n".join(lines)

    def _org_analysis(self, result: AnalysisResult) -> str:
        if not result.owner_distribution:
            return "## Organization / User Analysis\n\nNo data available."

        lines = ["## Organization / User Analysis\n"]
        lines.append("Top organizations/users contributing AI projects:\n")
        lines.append(self._table_header(["Rank", "Owner", "Projects"]))
        for rank, (owner, count) in enumerate(
            sorted(result.owner_distribution.items(), key=lambda x: x[1], reverse=True)[:15],
            1,
        ):
            lines.append(
                self._table_row(
                    [rank, f"[{owner}](https://github.com/{owner})", count]
                )
            )
        return "\n".join(lines)

    def _llm_insights_section(self, result: "AnalysisResult") -> str:
        """Generate the LLM insights section if available."""
        insights = result.llm_insights
        if not insights:
            return ""

        sections = ["## AI Deep Analysis (LLM-Powered)\n"]
        if insights.get("model_used"):
            sections.append(f"*Analysis by: {insights['model_used']}*\n")

        mapping = [
            ("executive_summary", "Executive Summary"),
            ("trend_analysis", "Trend Analysis"),
            ("tech_direction_insights", "Technology Direction Deep Dive"),
            ("competitive_landscape", "Competitive Landscape"),
            ("emerging_patterns", "Emerging Patterns"),
            ("investment_signals", "Investment & Strategy Signals"),
            ("recommendations", "Recommendations"),
        ]
        for key, title in mapping:
            content = insights.get(key, "")
            if content:
                sections.append(f"### {title}\n\n{content}")

        return "\n\n".join(sections)

    def _charts_section(self, chart_paths: list[str]) -> str:
        if not chart_paths:
            return "## Visualization Charts\n\nNo charts generated."

        lines = ["## Visualization Charts\n"]
        chart_names = {
            "ai_ratio_pie": "AI vs Non-AI Project Ratio",
            "language_distribution": "Programming Language Distribution",
            "tech_direction": "Technology Direction Distribution",
            "project_type": "Project Type Distribution",
            "app_scenario": "Application Scenario Distribution",
            "stars_scatter": "Stars vs Growth Scatter Plot",
            "keyword_cloud": "AI Keywords Word Cloud",
            "top_projects": "Top 15 AI Projects by Stars",
            "period_comparison": "Period Comparison Analysis",
            "heatmap_direction_language": "Tech Direction vs Language Heatmap",
            "owner_distribution": "Top Organizations/Users",
        }

        for path in chart_paths:
            name = Path(path).stem
            title = chart_names.get(name, name)
            lines.append(f"### {title}\n")
            lines.append(f"![{title}]({path})\n")

        return "\n".join(lines)

    def _methodology(self) -> str:
        return """## Methodology

### Data Collection
- Source: GitHub Trending page (https://github.com/trending)
- Periods: Daily, Weekly, Monthly
- Languages: All languages + specific filters (Python, JavaScript, TypeScript, Rust, Go, Java, C++)

### AI Project Identification
- Keyword-based matching against project name, description, and topics
- Confidence scoring with weighted factors (keyword count, name match, topic match, language bonus)
- Threshold-based classification (confidence >= 0.2)

### Classification Dimensions
- **Project Type:** Framework, Model, Application, Dataset, Tutorial, Infrastructure
- **Technology Direction:** LLM, Computer Vision, NLP, Generative AI, Agent, RAG, Speech, Multimodal, ML Infrastructure
- **Application Scenario:** Chatbot, Code Assistant, Content Creation, Image/Video, Data Analysis, Automation, Search, Education, Security

### Limitations
- Data reflects a single snapshot in time
- Classification is keyword-based and may miss some projects or produce false positives
- GitHub trending algorithm may have inherent biases
- Topic data requires additional API calls and may not be available for all projects"""

    def _footer(self) -> str:
        return """---

*This report was generated by [GitHub AI Trending Analyzer](https://github.com/Jhonwivk/github-ai-trending-analyzer)*
*For questions or feedback, please open an issue on the repository.*"""
