"""Data analysis and statistics module.

Provides multi-dimensional analysis of classified AI projects,
including distribution analysis, trend analysis, and ranking.
"""

import logging
from collections import Counter
from dataclasses import dataclass, field

import pandas as pd

from .classifier import ClassifiedProject

logger = logging.getLogger(__name__)


@dataclass
class AnalysisResult:
    """Container for analysis results."""

    total_trending: int = 0
    total_ai: int = 0
    ai_ratio: float = 0.0

    # Distribution data
    language_distribution: dict[str, int] = field(default_factory=dict)
    project_type_distribution: dict[str, int] = field(default_factory=dict)
    tech_direction_distribution: dict[str, int] = field(default_factory=dict)
    app_scenario_distribution: dict[str, int] = field(default_factory=dict)
    period_distribution: dict[str, int] = field(default_factory=dict)
    owner_distribution: dict[str, int] = field(default_factory=dict)

    # Rankings
    top_by_stars: list[dict] = field(default_factory=list)
    top_by_period_stars: list[dict] = field(default_factory=list)
    top_by_forks: list[dict] = field(default_factory=list)

    # Aggregated metrics
    avg_stars: float = 0.0
    median_stars: float = 0.0
    avg_forks: float = 0.0
    avg_period_stars: float = 0.0
    total_stars_sum: int = 0

    # Cross-dimensional analysis
    language_by_direction: dict[str, dict[str, int]] = field(default_factory=dict)
    type_by_direction: dict[str, dict[str, int]] = field(default_factory=dict)
    scenario_by_language: dict[str, dict[str, int]] = field(default_factory=dict)

    # Keyword frequency
    keyword_frequency: dict[str, int] = field(default_factory=dict)

    # Period comparison
    period_comparison: dict[str, dict] = field(default_factory=dict)

    # Tech direction ranking (sorted by composite heat score)
    direction_ranking: list[dict] = field(default_factory=list)

    # Top projects by heat score
    top_by_heat: list[dict] = field(default_factory=list)

    # DataFrame for advanced analysis
    df: pd.DataFrame = field(default_factory=pd.DataFrame)

    # LLM-generated insights (populated when --llm is used)
    llm_insights: dict = field(default_factory=dict)


class TrendingAnalyzer:
    """Analyzes classified AI projects with multi-dimensional statistics."""

    def __init__(self, config: dict):
        self.config = config.get("analysis", {})
        self.min_stars = self.config.get("min_stars", 10)

    def _to_dataframe(self, ai_projects: list[ClassifiedProject]) -> pd.DataFrame:
        records = []
        for cp in ai_projects:
            p = cp.project
            records.append(
                {
                    "name": p.name,
                    "owner": p.owner,
                    "full_name": p.full_name,
                    "url": p.url,
                    "description": p.description,
                    "language": p.language or "Unknown",
                    "total_stars": p.total_stars,
                    "total_forks": p.total_forks,
                    "period_stars": p.period_stars,
                    "period": p.period,
                    "filter_language": p.filter_language,
                    "scraped_at": p.scraped_at,
                    "ai_confidence": cp.ai_confidence,
                    "project_type": cp.project_type,
                    "tech_direction": cp.tech_direction,
                    "app_scenario": cp.app_scenario,
                    "matched_keywords": ", ".join(cp.matched_keywords),
                    "keyword_count": len(cp.matched_keywords),
                    # Activity metrics
                    "open_issues": p.open_issues,
                    "recent_prs": p.recent_prs,
                    "contributors_count": p.contributors_count,
                    "watchers": p.watchers,
                }
            )
        return pd.DataFrame(records)

    @staticmethod
    def _heat_score(row: pd.Series) -> float:
        """Compute composite heat score for a project.

        Weights: stars (30%), period growth (25%), issues (15%),
        PRs (15%), forks (10%), contributors (5%).
        """
        import math
        s = (
            0.30 * math.log1p(row.get("total_stars", 0))
            + 0.25 * math.log1p(row.get("period_stars", 0))
            + 0.15 * math.log1p(row.get("open_issues", 0))
            + 0.15 * math.log1p(row.get("recent_prs", 0))
            + 0.10 * math.log1p(row.get("total_forks", 0))
            + 0.05 * math.log1p(row.get("contributors_count", 0))
        )
        return round(s, 3)

    def _distribution(self, df: pd.DataFrame, column: str) -> dict[str, int]:
        return df[column].value_counts().to_dict()

    def _top_projects(
        self, df: pd.DataFrame, sort_by: str, n: int = 20
    ) -> list[dict]:
        deduped = df.drop_duplicates(subset=["full_name"])
        top = deduped.nlargest(n, sort_by)
        return top[
            ["full_name", "description", "language", "total_stars", "total_forks", "period_stars", "project_type", "tech_direction"]
        ].to_dict("records")

    def _top_projects_extended(
        self, df: pd.DataFrame, sort_by: str, n: int = 20
    ) -> list[dict]:
        deduped = df.drop_duplicates(subset=["full_name"])
        top = deduped.nlargest(n, sort_by)
        cols = [
            "full_name", "description", "language", "total_stars", "total_forks",
            "period_stars", "project_type", "tech_direction",
            "open_issues", "recent_prs", "contributors_count", "heat_score",
        ]
        available = [c for c in cols if c in top.columns]
        return top[available].to_dict("records")

    def _direction_ranking(self, df: pd.DataFrame) -> list[dict]:
        """Rank tech directions by aggregate heat score and activity."""
        ranking = []
        for direction, group in df.groupby("tech_direction"):
            ranking.append({
                "direction": direction,
                "project_count": len(group),
                "total_stars": int(group["total_stars"].sum()),
                "avg_stars": round(group["total_stars"].mean(), 0),
                "total_growth": int(group["period_stars"].sum()),
                "avg_growth": round(group["period_stars"].mean(), 0),
                "total_issues": int(group["open_issues"].sum()),
                "total_prs": int(group["recent_prs"].sum()),
                "total_contributors": int(group["contributors_count"].sum()),
                "avg_heat": round(group["heat_score"].mean(), 2) if "heat_score" in group.columns else 0,
                "max_heat": round(group["heat_score"].max(), 2) if "heat_score" in group.columns else 0,
                "top_project": group.nlargest(1, "heat_score" if "heat_score" in group.columns else "total_stars").iloc[0]["full_name"],
            })
        ranking.sort(key=lambda x: x["avg_heat"], reverse=True)
        return ranking

    def _cross_distribution(
        self, df: pd.DataFrame, col_a: str, col_b: str
    ) -> dict[str, dict[str, int]]:
        cross = {}
        for val_a, group in df.groupby(col_a):
            cross[val_a] = group[col_b].value_counts().to_dict()
        return cross

    def _keyword_frequency(self, ai_projects: list[ClassifiedProject]) -> dict[str, int]:
        counter: Counter[str] = Counter()
        for cp in ai_projects:
            counter.update(cp.matched_keywords)
        return dict(counter.most_common(30))

    def _period_comparison(self, df: pd.DataFrame) -> dict[str, dict]:
        comparison = {}
        for period, group in df.groupby("period"):
            deduped = group.drop_duplicates(subset=["full_name"])
            comparison[period] = {
                "count": len(deduped),
                "avg_stars": round(deduped["total_stars"].mean(), 1) if len(deduped) > 0 else 0,
                "avg_period_stars": round(deduped["period_stars"].mean(), 1) if len(deduped) > 0 else 0,
                "top_languages": deduped["language"].value_counts().head(5).to_dict(),
                "top_directions": deduped["tech_direction"].value_counts().head(5).to_dict(),
            }
        return comparison

    def analyze(
        self,
        all_classified: list[ClassifiedProject],
        ai_projects: list[ClassifiedProject],
    ) -> AnalysisResult:
        """Run full analysis on classified projects.

        Args:
            all_classified: All classified projects (AI and non-AI).
            ai_projects: Only the AI-related projects.

        Returns:
            AnalysisResult with all statistics.
        """
        result = AnalysisResult()
        result.total_trending = len(all_classified)
        result.total_ai = len(ai_projects)
        result.ai_ratio = (
            round(len(ai_projects) / len(all_classified), 4) if all_classified else 0
        )

        if not ai_projects:
            logger.warning("No AI projects to analyze")
            return result

        df = self._to_dataframe(ai_projects)
        result.df = df

        # Deduplicated for stats
        df_unique = df.drop_duplicates(subset=["full_name"])

        # Basic distributions
        result.language_distribution = self._distribution(df_unique, "language")
        result.project_type_distribution = self._distribution(df_unique, "project_type")
        result.tech_direction_distribution = self._distribution(df_unique, "tech_direction")
        result.app_scenario_distribution = self._distribution(df_unique, "app_scenario")
        result.period_distribution = self._distribution(df, "period")
        result.owner_distribution = dict(
            df_unique["owner"].value_counts().head(20).to_dict()
        )

        # Heat score
        df_unique["heat_score"] = df_unique.apply(self._heat_score, axis=1)
        df["heat_score"] = df.apply(self._heat_score, axis=1)

        # Rankings
        result.top_by_stars = self._top_projects(df, "total_stars", 20)
        result.top_by_period_stars = self._top_projects(df, "period_stars", 20)
        result.top_by_forks = self._top_projects(df, "total_forks", 20)
        result.top_by_heat = self._top_projects_extended(df, "heat_score", 20)

        # Aggregate metrics
        result.avg_stars = round(df_unique["total_stars"].mean(), 1)
        result.median_stars = round(df_unique["total_stars"].median(), 1)
        result.avg_forks = round(df_unique["total_forks"].mean(), 1)
        result.avg_period_stars = round(df_unique["period_stars"].mean(), 1)
        result.total_stars_sum = int(df_unique["total_stars"].sum())

        # Cross-dimensional analysis
        result.language_by_direction = self._cross_distribution(
            df_unique, "tech_direction", "language"
        )
        result.type_by_direction = self._cross_distribution(
            df_unique, "tech_direction", "project_type"
        )
        result.scenario_by_language = self._cross_distribution(
            df_unique, "app_scenario", "language"
        )

        # Keyword frequency
        result.keyword_frequency = self._keyword_frequency(ai_projects)

        # Period comparison
        result.period_comparison = self._period_comparison(df)

        # Tech direction ranking
        result.direction_ranking = self._direction_ranking(df_unique)

        logger.info(
            "Analysis complete: %d total trending, %d AI projects (%.1f%%)",
            result.total_trending,
            result.total_ai,
            result.ai_ratio * 100,
        )
        return result
