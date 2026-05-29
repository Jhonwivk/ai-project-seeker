"""Visualization module for generating charts and graphs.

Generates various charts for AI project analysis results,
including bar charts, pie charts, heatmaps, word clouds, and scatter plots.
"""

import logging
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from wordcloud import WordCloud

from .analyzer import AnalysisResult

matplotlib.use("Agg")
logger = logging.getLogger(__name__)

# Color palette
COLORS = [
    "#4C72B0",
    "#DD8452",
    "#55A868",
    "#C44E52",
    "#8172B3",
    "#937860",
    "#DA8BC3",
    "#8C8C8C",
    "#CCB974",
    "#64B5CD",
    "#4878D0",
    "#EE854A",
    "#6ACC64",
    "#D65F5F",
    "#956CB4",
]


class TrendingVisualizer:
    """Generates charts for AI trending analysis."""

    def __init__(self, config: dict):
        out_config = config.get("output", {})
        self.output_dir = Path(out_config.get("output_dir", "output"))
        self.chart_format = out_config.get("chart_format", "png")
        self.dpi = out_config.get("chart_dpi", 150)
        self.style = out_config.get("chart_style", "seaborn-v0_8-whitegrid")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        try:
            plt.style.use(self.style)
        except OSError:
            plt.style.use("ggplot")

        plt.rcParams.update(
            {
                "font.size": 11,
                "axes.titlesize": 14,
                "axes.labelsize": 12,
                "figure.titlesize": 16,
                "figure.dpi": self.dpi,
            }
        )

    def _save_fig(self, fig: plt.Figure, name: str) -> str:
        filepath = self.output_dir / f"{name}.{self.chart_format}"
        fig.savefig(filepath, dpi=self.dpi, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        logger.info("Saved chart: %s", filepath)
        return str(filepath)

    def plot_ai_ratio(self, result: AnalysisResult) -> str:
        fig, ax = plt.subplots(figsize=(8, 6))
        sizes = [result.total_ai, result.total_trending - result.total_ai]
        labels = [
            f"AI Projects\n({result.total_ai})",
            f"Non-AI Projects\n({result.total_trending - result.total_ai})",
        ]
        colors = [COLORS[0], COLORS[7]]
        explode = (0.05, 0)
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            colors=colors,
            autopct="%1.1f%%",
            startangle=90,
            explode=explode,
            textprops={"fontsize": 12},
        )
        for autotext in autotexts:
            autotext.set_fontweight("bold")
        ax.set_title("AI vs Non-AI Projects on GitHub Trending", fontsize=15, fontweight="bold")
        return self._save_fig(fig, "ai_ratio_pie")

    def plot_language_distribution(self, result: AnalysisResult) -> str:
        fig, ax = plt.subplots(figsize=(12, 7))
        data = dict(sorted(result.language_distribution.items(), key=lambda x: x[1], reverse=True)[:15])
        if not data:
            ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "language_distribution")

        bars = ax.barh(
            list(reversed(data.keys())),
            list(reversed(data.values())),
            color=COLORS[: len(data)],
            edgecolor="white",
            linewidth=0.5,
        )
        for bar in bars:
            width = bar.get_width()
            ax.text(
                width + 0.3,
                bar.get_y() + bar.get_height() / 2,
                f"{int(width)}",
                ha="left",
                va="center",
                fontsize=10,
                fontweight="bold",
            )
        ax.set_xlabel("Number of Projects")
        ax.set_title("Programming Language Distribution of AI Projects", fontsize=15, fontweight="bold")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        return self._save_fig(fig, "language_distribution")

    def plot_tech_direction(self, result: AnalysisResult) -> str:
        fig, ax = plt.subplots(figsize=(10, 7))
        data = dict(sorted(result.tech_direction_distribution.items(), key=lambda x: x[1], reverse=True))
        if not data:
            ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "tech_direction")

        labels = list(data.keys())
        values = list(data.values())
        colors_used = COLORS[: len(labels)]

        bars = ax.bar(labels, values, color=colors_used, edgecolor="white", linewidth=0.5)
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + 0.2,
                f"{int(height)}",
                ha="center",
                va="bottom",
                fontsize=10,
                fontweight="bold",
            )
        ax.set_ylabel("Number of Projects")
        ax.set_title("AI Technology Direction Distribution", fontsize=15, fontweight="bold")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        plt.xticks(rotation=30, ha="right")
        return self._save_fig(fig, "tech_direction")

    def plot_project_type(self, result: AnalysisResult) -> str:
        fig, ax = plt.subplots(figsize=(10, 7))
        data = dict(sorted(result.project_type_distribution.items(), key=lambda x: x[1], reverse=True))
        if not data:
            ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "project_type")

        wedges, texts, autotexts = ax.pie(
            data.values(),
            labels=data.keys(),
            colors=COLORS[: len(data)],
            autopct="%1.1f%%",
            startangle=140,
            textprops={"fontsize": 11},
        )
        for autotext in autotexts:
            autotext.set_fontweight("bold")
        ax.set_title("AI Project Type Distribution", fontsize=15, fontweight="bold")
        return self._save_fig(fig, "project_type")

    def plot_app_scenario(self, result: AnalysisResult) -> str:
        fig, ax = plt.subplots(figsize=(12, 7))
        data = dict(sorted(result.app_scenario_distribution.items(), key=lambda x: x[1], reverse=True))
        if not data:
            ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "app_scenario")

        bars = ax.barh(
            list(reversed(data.keys())),
            list(reversed(data.values())),
            color=COLORS[: len(data)],
            edgecolor="white",
        )
        for bar in bars:
            width = bar.get_width()
            ax.text(
                width + 0.2,
                bar.get_y() + bar.get_height() / 2,
                f"{int(width)}",
                ha="left",
                va="center",
                fontsize=10,
                fontweight="bold",
            )
        ax.set_xlabel("Number of Projects")
        ax.set_title("AI Application Scenario Distribution", fontsize=15, fontweight="bold")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        return self._save_fig(fig, "app_scenario")

    def plot_stars_scatter(self, result: AnalysisResult) -> str:
        fig, ax = plt.subplots(figsize=(12, 8))
        df = result.df
        if df.empty:
            ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "stars_scatter")

        df_unique = df.drop_duplicates(subset=["full_name"])
        directions = df_unique["tech_direction"].unique()
        color_map = {d: COLORS[i % len(COLORS)] for i, d in enumerate(directions)}

        for direction in directions:
            subset = df_unique[df_unique["tech_direction"] == direction]
            ax.scatter(
                subset["total_stars"],
                subset["period_stars"],
                c=color_map[direction],
                label=direction,
                alpha=0.7,
                s=60,
                edgecolors="white",
                linewidth=0.5,
            )

        ax.set_xlabel("Total Stars")
        ax.set_ylabel("Period Stars (Growth)")
        ax.set_title("AI Project Stars vs Growth", fontsize=15, fontweight="bold")
        ax.legend(loc="upper left", fontsize=9, framealpha=0.8)
        ax.set_xscale("symlog")
        ax.set_yscale("symlog")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        return self._save_fig(fig, "stars_scatter")

    def plot_keyword_cloud(self, result: AnalysisResult) -> str:
        fig, ax = plt.subplots(figsize=(14, 8))
        if not result.keyword_frequency:
            ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "keyword_cloud")

        wc = WordCloud(
            width=1400,
            height=800,
            background_color="white",
            max_words=50,
            colormap="viridis",
            prefer_horizontal=0.7,
        )
        wc.generate_from_frequencies(result.keyword_frequency)
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")
        ax.set_title("AI Keywords Word Cloud", fontsize=15, fontweight="bold", pad=20)
        return self._save_fig(fig, "keyword_cloud")

    def plot_top_projects_bar(self, result: AnalysisResult) -> str:
        fig, ax = plt.subplots(figsize=(14, 8))
        top = result.top_by_stars[:15]
        if not top:
            ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "top_projects")

        names = [p["full_name"] for p in reversed(top)]
        stars = [p["total_stars"] for p in reversed(top)]

        bars = ax.barh(names, stars, color=COLORS[0], edgecolor="white", linewidth=0.5)
        for bar in bars:
            width = bar.get_width()
            label = f"{width:,.0f}" if width < 10000 else f"{width / 1000:.1f}k"
            ax.text(
                width + max(stars) * 0.01,
                bar.get_y() + bar.get_height() / 2,
                label,
                ha="left",
                va="center",
                fontsize=9,
                fontweight="bold",
            )
        ax.set_xlabel("Total Stars")
        ax.set_title("Top 15 AI Projects by Stars", fontsize=15, fontweight="bold")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        return self._save_fig(fig, "top_projects")

    def plot_period_comparison(self, result: AnalysisResult) -> str:
        fig, axes = plt.subplots(1, 2, figsize=(16, 7))

        periods = list(result.period_comparison.keys())
        if not periods:
            for ax in axes:
                ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "period_comparison")

        counts = [result.period_comparison[p]["count"] for p in periods]
        avg_stars = [result.period_comparison[p]["avg_stars"] for p in periods]

        axes[0].bar(periods, counts, color=COLORS[:len(periods)], edgecolor="white")
        axes[0].set_title("AI Project Count by Period", fontweight="bold")
        axes[0].set_ylabel("Number of Projects")
        for i, v in enumerate(counts):
            axes[0].text(i, v + 0.3, str(v), ha="center", fontweight="bold")

        axes[1].bar(periods, avg_stars, color=COLORS[3 : 3 + len(periods)], edgecolor="white")
        axes[1].set_title("Average Stars by Period", fontweight="bold")
        axes[1].set_ylabel("Average Stars")
        for i, v in enumerate(avg_stars):
            axes[1].text(i, v + max(avg_stars) * 0.01, f"{v:,.0f}", ha="center", fontweight="bold")

        fig.suptitle("Period Comparison Analysis", fontsize=16, fontweight="bold", y=1.02)
        plt.tight_layout()
        return self._save_fig(fig, "period_comparison")

    def plot_heatmap_direction_language(self, result: AnalysisResult) -> str:
        fig, ax = plt.subplots(figsize=(14, 8))
        cross = result.language_by_direction
        if not cross:
            ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "heatmap_direction_language")

        df = pd.DataFrame(cross).fillna(0).astype(int)
        # Keep top languages only
        top_langs = df.sum(axis=1).nlargest(10).index
        df = df.loc[df.index.isin(top_langs)]

        if df.empty:
            ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "heatmap_direction_language")

        sns.heatmap(
            df,
            annot=True,
            fmt="d",
            cmap="YlOrRd",
            ax=ax,
            linewidths=0.5,
            cbar_kws={"label": "Project Count"},
        )
        ax.set_title("Tech Direction vs Programming Language", fontsize=15, fontweight="bold")
        ax.set_xlabel("Tech Direction")
        ax.set_ylabel("Programming Language")
        plt.xticks(rotation=30, ha="right")
        return self._save_fig(fig, "heatmap_direction_language")

    def plot_owner_distribution(self, result: AnalysisResult) -> str:
        fig, ax = plt.subplots(figsize=(12, 7))
        data = dict(sorted(result.owner_distribution.items(), key=lambda x: x[1], reverse=True)[:15])
        if not data:
            ax.text(0.5, 0.5, "No data available", ha="center", va="center", fontsize=14)
            return self._save_fig(fig, "owner_distribution")

        bars = ax.barh(
            list(reversed(data.keys())),
            list(reversed(data.values())),
            color=COLORS[2],
            edgecolor="white",
        )
        for bar in bars:
            width = bar.get_width()
            ax.text(
                width + 0.1,
                bar.get_y() + bar.get_height() / 2,
                f"{int(width)}",
                ha="left",
                va="center",
                fontsize=10,
                fontweight="bold",
            )
        ax.set_xlabel("Number of Projects")
        ax.set_title("Top Organizations/Users with AI Projects", fontsize=15, fontweight="bold")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        return self._save_fig(fig, "owner_distribution")

    def generate_all_charts(self, result: AnalysisResult) -> list[str]:
        """Generate all available charts.

        Args:
            result: AnalysisResult from the analyzer.

        Returns:
            List of file paths for generated charts.
        """
        charts = []
        chart_methods = [
            ("AI Ratio Pie", self.plot_ai_ratio),
            ("Language Distribution", self.plot_language_distribution),
            ("Tech Direction", self.plot_tech_direction),
            ("Project Type", self.plot_project_type),
            ("App Scenario", self.plot_app_scenario),
            ("Stars Scatter", self.plot_stars_scatter),
            ("Keyword Cloud", self.plot_keyword_cloud),
            ("Top Projects", self.plot_top_projects_bar),
            ("Period Comparison", self.plot_period_comparison),
            ("Heatmap Direction-Language", self.plot_heatmap_direction_language),
            ("Owner Distribution", self.plot_owner_distribution),
        ]

        for name, method in chart_methods:
            try:
                path = method(result)
                charts.append(path)
                logger.info("Generated chart: %s", name)
            except Exception as e:
                logger.error("Failed to generate chart '%s': %s", name, e)

        logger.info("Generated %d charts total", len(charts))
        return charts
