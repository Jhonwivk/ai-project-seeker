"""AI project classifier module.

Filters trending projects to identify AI-related ones,
and classifies them by project type, technology direction,
and application scenario.
"""

import logging
import re
from dataclasses import dataclass, field

from .scraper import TrendingProject

logger = logging.getLogger(__name__)


@dataclass
class ClassifiedProject:
    """A trending project enriched with AI classification metadata."""

    project: TrendingProject
    is_ai: bool = False
    ai_confidence: float = 0.0
    matched_keywords: list[str] = field(default_factory=list)
    project_type: str = "unknown"
    tech_direction: str = "unknown"
    app_scenario: str = "unknown"


class AIProjectClassifier:
    """Classifies GitHub trending projects as AI-related and categorizes them."""

    # Well-known AI repositories that should always be classified as AI
    KNOWN_AI_REPOS = {
        "pytorch/pytorch",
        "tensorflow/tensorflow",
        "huggingface/transformers",
        "langchain-ai/langchain",
        "openai/openai-python",
        "microsoft/autogen",
        "run-llama/llama_index",
        "ggerganov/llama.cpp",
        "ollama/ollama",
        "AUTOMATIC1111/stable-diffusion-webui",
        "comfyanonymous/ComfyUI",
        "meta-llama/llama",
        "lm-sys/FastChat",
        "vllm-project/vllm",
        "chatchat-space/Langchain-Chatchat",
        "openai/whisper",
        "facebookresearch/segment-anything",
        "ultralytics/ultralytics",
        "Lightning-AI/pytorch-lightning",
        "keras-team/keras",
    }

    def __init__(self, config: dict):
        cls_config = config.get("classifier", {})
        self.ai_keywords = cls_config.get("ai_keywords", [])
        self.project_types = cls_config.get("project_types", {})
        self.tech_directions = cls_config.get("tech_directions", {})
        self.app_scenarios = cls_config.get("app_scenarios", {})

        # Compile keyword patterns for faster matching
        self._keyword_patterns = [
            re.compile(r"\b" + re.escape(kw.replace("-", r"[\s\-_]?")) + r"\b", re.IGNORECASE)
            for kw in self.ai_keywords
        ]

    def _get_searchable_text(self, project: TrendingProject) -> str:
        parts = [
            project.name,
            project.owner,
            project.description,
            " ".join(project.topics),
        ]
        return " ".join(parts).lower()

    def _match_keywords(self, text: str) -> list[str]:
        matched = []
        text_lower = text.lower()
        for kw in self.ai_keywords:
            kw_normalized = kw.replace("-", " ").replace("_", " ")
            kw_variants = [
                kw,
                kw.replace("-", ""),
                kw.replace("-", " "),
                kw.replace("-", "_"),
            ]
            for variant in kw_variants:
                if variant.lower() in text_lower:
                    matched.append(kw)
                    break
        return list(set(matched))

    def _calculate_confidence(self, matched_keywords: list[str], project: TrendingProject) -> float:
        if not matched_keywords:
            return 0.0

        score = 0.0

        # Base score from keyword count
        score += min(len(matched_keywords) * 0.15, 0.6)

        # Bonus for name/owner match
        name_lower = f"{project.owner}/{project.name}".lower()
        for kw in matched_keywords:
            if kw.lower().replace("-", "") in name_lower.replace("-", ""):
                score += 0.2
                break

        # Bonus for known AI repos
        if project.full_name in self.KNOWN_AI_REPOS:
            score = 1.0

        # Bonus for topic matches
        topic_matches = sum(
            1
            for t in project.topics
            if any(kw.lower() in t.lower() for kw in self.ai_keywords)
        )
        score += min(topic_matches * 0.1, 0.3)

        # AI-specific languages bonus
        ai_languages = {"python", "jupyter notebook", "cuda"}
        if project.language.lower() in ai_languages:
            score += 0.05

        return min(score, 1.0)

    def _classify_type(self, text: str) -> str:
        best_type = "unknown"
        best_count = 0
        for ptype, keywords in self.project_types.items():
            count = sum(1 for kw in keywords if kw.lower() in text)
            if count > best_count:
                best_count = count
                best_type = ptype
        return best_type

    def _classify_tech_direction(self, text: str) -> str:
        best_dir = "unknown"
        best_count = 0
        for direction, keywords in self.tech_directions.items():
            count = sum(1 for kw in keywords if kw.lower() in text)
            if count > best_count:
                best_count = count
                best_dir = direction
        return best_dir

    def _classify_app_scenario(self, text: str) -> str:
        best_scenario = "unknown"
        best_count = 0
        for scenario, keywords in self.app_scenarios.items():
            count = sum(1 for kw in keywords if kw.lower() in text)
            if count > best_count:
                best_count = count
                best_scenario = scenario
        return best_scenario

    def classify(
        self,
        projects: list[TrendingProject],
        confidence_threshold: float = 0.2,
    ) -> list[ClassifiedProject]:
        """Classify a list of trending projects.

        Args:
            projects: List of TrendingProject to classify.
            confidence_threshold: Minimum confidence to consider as AI project.

        Returns:
            List of ClassifiedProject with classification metadata.
        """
        classified = []

        for project in projects:
            text = self._get_searchable_text(project)
            matched_keywords = self._match_keywords(text)
            confidence = self._calculate_confidence(matched_keywords, project)

            is_ai = confidence >= confidence_threshold

            classified_proj = ClassifiedProject(
                project=project,
                is_ai=is_ai,
                ai_confidence=round(confidence, 3),
                matched_keywords=matched_keywords,
            )

            if is_ai:
                classified_proj.project_type = self._classify_type(text)
                classified_proj.tech_direction = self._classify_tech_direction(text)
                classified_proj.app_scenario = self._classify_app_scenario(text)

            classified.append(classified_proj)

        ai_count = sum(1 for c in classified if c.is_ai)
        logger.info(
            "Classified %d projects: %d AI, %d non-AI (threshold=%.2f)",
            len(classified),
            ai_count,
            len(classified) - ai_count,
            confidence_threshold,
        )
        return classified

    def get_ai_projects(
        self, classified: list[ClassifiedProject]
    ) -> list[ClassifiedProject]:
        return [c for c in classified if c.is_ai]
