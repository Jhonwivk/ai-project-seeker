"""GitHub Trending page scraper module.

Scrapes GitHub trending pages for daily/weekly/monthly periods,
extracting project metadata including stars, forks, descriptions, and language.
"""

import json
import logging
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


@dataclass
class TrendingProject:
    """Represents a single trending project from GitHub."""

    rank: int
    name: str
    owner: str
    url: str
    description: str
    language: str
    total_stars: int
    total_forks: int
    period_stars: int
    built_by: list[str] = field(default_factory=list)
    topics: list[str] = field(default_factory=list)
    period: str = ""
    scraped_at: str = ""
    filter_language: str = ""

    @property
    def full_name(self) -> str:
        return f"{self.owner}/{self.name}"


class GitHubTrendingScraper:
    """Scrapes GitHub trending pages to collect project data."""

    BASE_URL = "https://github.com/trending"

    def __init__(self, config: dict):
        self.config = config.get("scraper", {})
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": self.config.get(
                    "user_agent",
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
            }
        )
        self.delay = self.config.get("request_delay", 2)
        self.max_retries = self.config.get("max_retries", 3)
        self.timeout = self.config.get("timeout", 30)

    def _build_url(self, language: str = "", spoken_language: str = "") -> str:
        url = self.BASE_URL
        if language:
            url += f"/{language}"
        return url

    def _fetch_page(self, url: str, params: Optional[dict] = None) -> Optional[str]:
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info("Fetching %s (attempt %d/%d)", url, attempt, self.max_retries)
                resp = self.session.get(url, params=params, timeout=self.timeout)
                resp.raise_for_status()
                return resp.text
            except requests.RequestException as e:
                logger.warning("Request failed (attempt %d): %s", attempt, e)
                if attempt < self.max_retries:
                    wait = self.delay * attempt
                    logger.info("Retrying in %d seconds...", wait)
                    time.sleep(wait)
        logger.error("All %d attempts failed for %s", self.max_retries, url)
        return None

    def _parse_number(self, text: str) -> int:
        text = text.strip().replace(",", "")
        if not text:
            return 0
        multiplier = 1
        if text.endswith("k"):
            multiplier = 1000
            text = text[:-1]
        elif text.endswith("m"):
            multiplier = 1_000_000
            text = text[:-1]
        try:
            return int(float(text) * multiplier)
        except ValueError:
            return 0

    def _parse_trending_page(
        self, html: str, period: str, filter_language: str
    ) -> list[TrendingProject]:
        soup = BeautifulSoup(html, "lxml")
        projects = []
        now = datetime.utcnow().isoformat()

        articles = soup.select("article.Box-row")
        if not articles:
            logger.warning("No trending articles found on page")
            return projects

        for rank, article in enumerate(articles, 1):
            try:
                project = self._parse_article(article, rank, period, filter_language, now)
                if project:
                    projects.append(project)
            except Exception as e:
                logger.warning("Failed to parse article at rank %d: %s", rank, e)

        logger.info(
            "Parsed %d projects for period=%s, language=%s",
            len(projects),
            period,
            filter_language or "all",
        )
        return projects

    def _parse_article(
        self,
        article: BeautifulSoup,
        rank: int,
        period: str,
        filter_language: str,
        now: str,
    ) -> Optional[TrendingProject]:
        # Project name and owner
        h2 = article.select_one("h2")
        if not h2:
            return None
        link = h2.select_one("a")
        if not link:
            return None

        href = link.get("href", "").strip("/")
        parts = href.split("/")
        if len(parts) < 2:
            return None
        owner, name = parts[0], parts[1]

        # Description
        desc_tag = article.select_one("p")
        description = desc_tag.get_text(strip=True) if desc_tag else ""

        # Language
        lang_tag = article.select_one("[itemprop='programmingLanguage']")
        language = lang_tag.get_text(strip=True) if lang_tag else ""

        # Stars and forks
        stat_links = article.select("a.Link--muted")
        total_stars = 0
        total_forks = 0
        for slink in stat_links:
            href_val = slink.get("href", "")
            text = slink.get_text(strip=True)
            if "/stargazers" in href_val:
                total_stars = self._parse_number(text)
            elif "/forks" in href_val or "/network/members" in href_val:
                total_forks = self._parse_number(text)

        # Period stars
        period_stars = 0
        period_tag = article.select_one("span.d-inline-block.float-sm-right")
        if period_tag:
            period_text = period_tag.get_text(strip=True)
            period_stars = self._parse_number(period_text.split(" ")[0])

        # Built by
        built_by = []
        avatar_links = article.select("a img[data-hovercard-type='user']")
        for avatar in avatar_links:
            alt = avatar.get("alt", "").lstrip("@")
            if alt:
                built_by.append(alt)

        return TrendingProject(
            rank=rank,
            name=name,
            owner=owner,
            url=f"https://github.com/{owner}/{name}",
            description=description,
            language=language,
            total_stars=total_stars,
            total_forks=total_forks,
            period_stars=period_stars,
            built_by=built_by,
            period=period,
            scraped_at=now,
            filter_language=filter_language or "all",
        )

    def _fetch_repo_topics(self, owner: str, name: str) -> list[str]:
        url = f"https://github.com/{owner}/{name}"
        html = self._fetch_page(url)
        if not html:
            return []
        soup = BeautifulSoup(html, "lxml")
        topic_tags = soup.select("a.topic-tag")
        topics = [t.get_text(strip=True) for t in topic_tags]
        return topics

    def scrape_trending(
        self,
        periods: Optional[list[str]] = None,
        languages: Optional[list[str]] = None,
        fetch_topics: bool = False,
    ) -> list[TrendingProject]:
        """Scrape GitHub trending pages.

        Args:
            periods: List of periods to scrape ("daily", "weekly", "monthly").
            languages: List of programming languages to filter by.
            fetch_topics: Whether to fetch topics for each repo (slower).

        Returns:
            List of TrendingProject objects.
        """
        if periods is None:
            periods = self.config.get("periods", ["daily", "weekly", "monthly"])
        if languages is None:
            languages = self.config.get("languages", [""])

        all_projects: list[TrendingProject] = []
        seen = set()

        period_map = {
            "daily": "daily",
            "weekly": "weekly",
            "monthly": "monthly",
        }

        for period in periods:
            since = period_map.get(period, "daily")
            for lang in languages:
                url = self._build_url(language=lang)
                params = {"since": since}
                if lang:
                    params["spoken_language_code"] = ""

                html = self._fetch_page(url, params=params)
                if not html:
                    continue

                projects = self._parse_trending_page(html, period, lang)

                for proj in projects:
                    key = (proj.full_name, period)
                    if key not in seen:
                        seen.add(key)
                        if fetch_topics:
                            proj.topics = self._fetch_repo_topics(proj.owner, proj.name)
                            time.sleep(self.delay)
                        all_projects.append(proj)

                time.sleep(self.delay)

        logger.info("Total projects scraped: %d", len(all_projects))
        return all_projects

    @staticmethod
    def save_projects(projects: list[TrendingProject], filepath: str) -> None:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = [asdict(p) for p in projects]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info("Saved %d projects to %s", len(data), filepath)

    @staticmethod
    def load_projects(filepath: str) -> list[TrendingProject]:
        path = Path(filepath)
        if not path.exists():
            logger.warning("File not found: %s", filepath)
            return []
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        projects = []
        for item in data:
            item.pop("full_name", None)
            projects.append(TrendingProject(**item))
        return projects
