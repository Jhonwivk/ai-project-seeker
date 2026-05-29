"""LLM-powered statistical analysis module.

Uses Large Language Models to provide deeper analysis of AI trending data,
including enhanced classification, trend insights, competitive analysis,
and natural language summaries.
"""

import json
import logging
import os
from dataclasses import dataclass, field

from .analyzer import AnalysisResult
from .classifier import ClassifiedProject

logger = logging.getLogger(__name__)

# Direction / type display labels
DIRECTION_LABELS = {
    "llm": "Large Language Models",
    "agent": "AI Agents",
    "cv": "Computer Vision",
    "nlp": "Natural Language Processing",
    "generative": "Generative AI",
    "rag": "RAG / Retrieval",
    "speech": "Speech / Audio",
    "multimodal": "Multimodal AI",
    "ml_infra": "ML Infrastructure",
    "unknown": "Other / Uncategorized",
}


@dataclass
class LLMInsights:
    """Container for LLM-generated analysis insights."""

    executive_summary: str = ""
    trend_analysis: str = ""
    tech_direction_insights: str = ""
    competitive_landscape: str = ""
    emerging_patterns: str = ""
    investment_signals: str = ""
    recommendations: str = ""
    raw_responses: list[dict] = field(default_factory=list)
    model_used: str = ""
    total_tokens: int = 0


class LLMAnalyzer:
    """Generates deep insights using LLM APIs.

    Supports multiple providers (OpenAI, GLM/ZhipuAI, DeepSeek) via
    OpenAI-compatible chat completions endpoint.
    """

    PROVIDER_DEFAULTS = {
        "openai": {
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "env_key": "OPENAI_API_KEY",
        },
        "glm": {
            "base_url": "https://open.bigmodel.cn/api/paas/v4",
            "model": "glm-4-flash",
            "env_key": "GLM_API_KEY",
        },
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
            "env_key": "DEEPSEEK_API_KEY",
        },
    }

    def __init__(self, config: dict):
        llm_config = config.get("llm", {})
        self.provider = llm_config.get("provider", "openai")
        defaults = self.PROVIDER_DEFAULTS.get(self.provider, self.PROVIDER_DEFAULTS["openai"])
        self.model = llm_config.get("model", defaults["model"])
        self.api_key = (
            llm_config.get("api_key")
            or os.environ.get(defaults["env_key"], "")
            or os.environ.get("OPENAI_API_KEY", "")
        )
        self.base_url = llm_config.get("base_url", defaults["base_url"])
        self.max_tokens = llm_config.get("max_tokens", 2000)
        self.temperature = llm_config.get("temperature", 0.7)

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """Call the LLM API and return the response text."""
        import requests

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }

        try:
            resp = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            tokens = data.get("usage", {}).get("total_tokens", 0)
            logger.info("LLM call OK: model=%s, tokens=%d", self.model, tokens)
            return content
        except Exception as e:
            logger.error("LLM call failed: %s", e)
            return ""

    def _build_data_summary(
        self,
        result: AnalysisResult,
        ai_projects: list[ClassifiedProject],
    ) -> str:
        """Build a compact data summary for the LLM prompt."""
        lines = [
            f"Total trending projects: {result.total_trending}",
            f"AI projects found: {result.total_ai} ({result.ai_ratio * 100:.1f}%)",
            f"Total stars (AI): {result.total_stars_sum:,}",
            f"Average stars: {result.avg_stars:,.0f}",
            f"Median stars: {result.median_stars:,.0f}",
            "",
            "=== Language Distribution ===",
        ]
        for lang, count in sorted(result.language_distribution.items(), key=lambda x: x[1], reverse=True):
            pct = count / result.total_ai * 100 if result.total_ai else 0
            lines.append(f"  {lang}: {count} ({pct:.1f}%)")

        lines.append("\n=== Technology Direction Distribution ===")
        for d, count in sorted(result.tech_direction_distribution.items(), key=lambda x: x[1], reverse=True):
            label = DIRECTION_LABELS.get(d, d)
            pct = count / result.total_ai * 100 if result.total_ai else 0
            lines.append(f"  {label} ({d}): {count} ({pct:.1f}%)")

        lines.append("\n=== Project Type Distribution ===")
        for t, count in sorted(result.project_type_distribution.items(), key=lambda x: x[1], reverse=True):
            lines.append(f"  {t}: {count}")

        lines.append("\n=== Application Scenario Distribution ===")
        for s, count in sorted(result.app_scenario_distribution.items(), key=lambda x: x[1], reverse=True):
            lines.append(f"  {s}: {count}")

        # Direction ranking with activity data
        if result.direction_ranking:
            lines.append("\n=== Technology Direction Ranking (by Heat Score) ===")
            for i, d in enumerate(result.direction_ranking, 1):
                lines.append(
                    f"  #{i} {d['direction']}: {d['project_count']} projects, "
                    f"avg_heat={d['avg_heat']}, total_stars={d['total_stars']:,}, "
                    f"growth={d['total_growth']:,}, issues={d['total_issues']:,}, "
                    f"PRs(30d)={d['total_prs']:,}, contributors={d['total_contributors']:,}, "
                    f"top_project={d['top_project']}"
                )

        lines.append("\n=== Top 15 Projects by Heat Score ===")
        heat_list = result.top_by_heat if result.top_by_heat else result.top_by_stars[:15]
        for p in heat_list[:15]:
            lines.append(
                f"  {p['full_name']} | Stars: {p['total_stars']:,} | "
                f"Growth: {p.get('period_stars', 0):,} | "
                f"Issues: {p.get('open_issues', 0):,} | PRs: {p.get('recent_prs', 0):,} | "
                f"Contributors: {p.get('contributors_count', 0):,} | "
                f"Heat: {p.get('heat_score', 0)} | "
                f"Lang: {p.get('language', '?')} | Dir: {p.get('tech_direction', '?')}"
            )
            desc = p.get("description", "")
            if desc:
                lines.append(f"    Desc: {desc[:120]}")

        lines.append("\n=== Top 15 Projects by Growth (Period Stars) ===")
        for p in result.top_by_period_stars[:15]:
            lines.append(
                f"  {p['full_name']} | Period Stars: {p.get('period_stars', 0):,} | "
                f"Total Stars: {p['total_stars']:,} | Dir: {p.get('tech_direction', '?')}"
            )

        if result.period_comparison:
            lines.append("\n=== Period Comparison ===")
            for period, data in result.period_comparison.items():
                lines.append(
                    f"  {period}: {data['count']} AI projects, "
                    f"avg stars: {data['avg_stars']:,.0f}, "
                    f"avg period stars: {data['avg_period_stars']:,.0f}"
                )
                top_langs = data.get("top_languages", {})
                if top_langs:
                    lines.append(f"    Top languages: {', '.join(f'{l}({c})' for l, c in top_langs.items())}")

        lines.append("\n=== Keyword Frequency (Top 15) ===")
        for kw, freq in list(result.keyword_frequency.items())[:15]:
            lines.append(f"  {kw}: {freq}")

        return "\n".join(lines)

    def analyze(
        self,
        result: AnalysisResult,
        ai_projects: list[ClassifiedProject],
    ) -> LLMInsights:
        """Run LLM-powered analysis on the data.

        Args:
            result: AnalysisResult from the statistical analyzer.
            ai_projects: List of classified AI projects.

        Returns:
            LLMInsights with generated analysis.
        """
        if not self.api_key:
            logger.warning("No LLM API key configured. Skipping LLM analysis.")
            return LLMInsights()

        insights = LLMInsights(model_used=self.model)
        data_summary = self._build_data_summary(result, ai_projects)

        system_prompt = (
            "You are a senior AI industry analyst specializing in open-source technology trends. "
            "Your primary mission is to identify THE HOTTEST technology directions right now "
            "and areas most worth researching/investing in. "
            "You use multi-dimensional signals: GitHub stars, growth velocity, issue activity, "
            "PR merge frequency, contributor count, and heat scores to judge true project vitality. "
            "A project with many issues and PRs is actively developed; one with only stars but "
            "no activity may be hype. Provide data-driven, actionable insights. "
            "Use specific numbers from the data. "
            "Write in Chinese (Simplified) for the main body, with English for technical terms. "
            "Be concise and structured. Use markdown formatting."
        )

        # 1. Executive Summary — focus on hottest directions
        logger.info("LLM: generating executive summary...")
        insights.executive_summary = self._call_llm(
            system_prompt,
            f"Based on the following GitHub AI Trending data (including Issue/PR activity metrics), "
            f"write an executive summary (200-300 words) focusing on:\n"
            f"(1) 当前最热门的 AI 技术方向是什么？用数据排名\n"
            f"(2) 哪些方向不仅受关注(stars)，而且开发活跃(issues/PRs/contributors)？\n"
            f"(3) 最值得关注的 3-5 个项目及其为什么值得研究\n"
            f"(4) 对开发者和研究者的核心启示\n\n{data_summary}",
        )

        # 2. Tech Direction Ranking & Trend Analysis
        logger.info("LLM: generating trend analysis...")
        insights.trend_analysis = self._call_llm(
            system_prompt,
            f"请基于以下数据，对 AI 技术方向进行深度趋势分析:\n"
            f"(1) 按综合热度(heat score)排列各技术方向，分析每个方向的真实热度\n"
            f"(2) 区分「虚火」(仅高 stars 但低活跃度)和「实火」(高 stars 且 issues/PRs 活跃)\n"
            f"(3) 哪些方向正在爆发增长？哪些方向已趋于成熟/饱和？\n"
            f"(4) 编程语言生态如何反映技术趋势\n"
            f"Write 300-400 words with specific data points.\n\n{data_summary}",
        )

        # 3. Research Value Analysis — what's worth studying
        logger.info("LLM: generating tech direction insights...")
        insights.tech_direction_insights = self._call_llm(
            system_prompt,
            f"请从「值得深入研究」的角度分析每个主要技术方向:\n"
            f"(1) 该方向的核心技术突破点在哪里？\n"
            f"(2) 代表性项目的技术架构和创新点\n"
            f"(3) 该方向的学术/工程研究价值(是否有论文、新范式)\n"
            f"(4) 入门门槛和学习路径建议\n"
            f"(5) 该方向未来 6-12 个月的发展预判\n"
            f"请特别关注 Issue/PR 活跃的项目，因为它们代表真正有社区在推动的方向。"
            f"Write 400-500 words.\n\n{data_summary}",
        )

        # 4. Competitive Landscape
        logger.info("LLM: generating competitive landscape...")
        insights.competitive_landscape = self._call_llm(
            system_prompt,
            f"分析 AI 开源生态的竞争格局:\n"
            f"(1) 哪些组织/公司在主导各技术方向？\n"
            f"(2) 有哪些值得关注的新兴挑战者？\n"
            f"(3) 哪些领域存在空白，适合新项目切入？\n"
            f"(4) 开源社区的协作模式和竞争态势\n"
            f"特别关注 contributor 数量多的项目,它们代表了真正的社区驱动力。"
            f"Write 200-300 words.\n\n{data_summary}",
        )

        # 5. Emerging Patterns & Breakout Signals
        logger.info("LLM: generating emerging patterns...")
        insights.emerging_patterns = self._call_llm(
            system_prompt,
            f"识别数据中的新兴趋势和早期信号:\n"
            f"(1) 有哪些「异常增长」的项目？(period_stars 高但 total_stars 还不高)\n"
            f"(2) 技术融合趋势(如 Agent+RAG, LLM+Speech, Agent+Code)\n"
            f"(3) 哪些小众方向可能成为下一个热点？\n"
            f"(4) Issue/PR 活跃度异常高的项目说明了什么？\n"
            f"Write 200-300 words.\n\n{data_summary}",
        )

        # 6. Research & Investment Recommendations
        logger.info("LLM: generating investment signals...")
        insights.investment_signals = self._call_llm(
            system_prompt,
            f"基于数据提供战略建议:\n"
            f"(1) 如果你是开发者，应该优先学习/研究哪个方向？为什么？\n"
            f"(2) 如果你要创业或做产品，哪些方向有最大机会？\n"
            f"(3) 哪些技术栈/工具链最值得投入？\n"
            f"(4) 哪些方向存在过度炒作的风险？\n"
            f"请用热度数据和活跃度数据来支撑你的判断。"
            f"Write 200-300 words.\n\n{data_summary}",
        )

        # 7. Actionable Recommendations
        logger.info("LLM: generating recommendations...")
        insights.recommendations = self._call_llm(
            system_prompt,
            f"请提供 5-8 条具体、可执行的建议，格式为编号列表:\n"
            f"每条建议需要:\n"
            f"- 明确指出推荐的技术方向或行动\n"
            f"- 用数据支撑(引用具体的项目、stars数、活跃度指标)\n"
            f"- 说明「为什么现在是好时机」\n"
            f"- 给出具体的第一步行动\n"
            f"目标读者: 希望了解 AI 技术趋势、寻找值得深入研究方向的开发者和技术决策者。\n\n{data_summary}",
        )

        logger.info("LLM analysis complete: %d sections generated", 7)
        return insights
