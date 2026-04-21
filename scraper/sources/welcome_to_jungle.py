"""
Source Welcome to the Jungle — scraping pages publiques.

WTTJ expose ses résultats de recherche en HTML avec un payload JSON hydraté
dans un <script id="__NEXT_DATA__">. On parse ce JSON pour éviter le rendering
JS. Respect rate limit 1 req / 2s, User-Agent identifiable.
"""

from __future__ import annotations

import json
import logging
import os
import time
from typing import Any
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

from scraper.models import Config, JobOffer
from scraper.normalize import clean_whitespace, extract_hr_contact, parse_date_fr
from scraper.sources.base import Source

logger = logging.getLogger(__name__)

BASE_URL = "https://www.welcometothejungle.com"
SEARCH_PATH = "/fr/jobs"

WTTJ_QUERIES = [
    "CRM Manager",
    "Marketing Automation",
    "Growth Marketing",
    "Data Marketing",
]


class WelcomeToJungleSource(Source):
    name = "wttj"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self.user_agent = os.environ.get(
            "SCRAPER_USER_AGENT",
            "job-search-cdi/1.0 (+https://github.com/)",
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _fetch_page(self, client: httpx.Client, query: str) -> str:
        url = f"{BASE_URL}{SEARCH_PATH}?query={quote_plus(query)}&refinementList%5Bcontract_type%5D%5B%5D=full_time"
        resp = client.get(
            url,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "fr-FR,fr;q=0.9",
            },
            timeout=20.0,
            follow_redirects=True,
        )
        resp.raise_for_status()
        return resp.text

    def _extract_jobs_from_html(self, html: str) -> list[dict[str, Any]]:
        """Extrait les offres depuis le JSON hydraté __NEXT_DATA__."""
        soup = BeautifulSoup(html, "lxml")
        script = soup.find("script", id="__NEXT_DATA__")
        if not script or not script.string:
            logger.debug("wttj: __NEXT_DATA__ absent, aucun résultat parsé")
            return []
        try:
            data = json.loads(script.string)
        except json.JSONDecodeError:
            return []

        # La structure varie selon les versions ; on fouille défensivement.
        def walk(node: Any) -> list[dict[str, Any]]:
            jobs: list[dict[str, Any]] = []
            if isinstance(node, dict):
                # Détection heuristique d'une offre
                if node.get("reference") and node.get("name") and node.get("organization"):
                    jobs.append(node)
                for v in node.values():
                    jobs.extend(walk(v))
            elif isinstance(node, list):
                for item in node:
                    jobs.extend(walk(item))
            return jobs

        return walk(data)

    def _to_offer(self, raw: dict[str, Any]) -> JobOffer | None:
        try:
            title = clean_whitespace(raw.get("name", ""))
            org = raw.get("organization") or {}
            company = clean_whitespace(org.get("name") or "Non précisée")
            ref = raw.get("reference", "")
            slug = raw.get("slug") or ref
            org_slug = org.get("slug", "")
            url = f"{BASE_URL}/fr/companies/{org_slug}/jobs/{slug}" if org_slug else ""

            offices = raw.get("offices") or []
            loc_parts = []
            for o in offices:
                city = (o.get("city") or {}).get("name") or o.get("city_name")
                country = (o.get("country") or {}).get("name") or o.get("country_name")
                if city:
                    loc_parts.append(city)
                if country:
                    loc_parts.append(country)
            location = clean_whitespace(", ".join(loc_parts[:2]))

            posted = parse_date_fr(raw.get("published_at") or raw.get("created_at"))
            description = clean_whitespace(raw.get("description") or "")
            contact_hr = extract_hr_contact(description)

            return JobOffer(
                source="wttj",
                company=company,
                title=title,
                url=url,
                location=location,
                posted_at=posted,
                description=description,
                contact_hr=contact_hr,
                raw_payload=raw,
            )
        except Exception as exc:
            logger.warning("wttj: offre ignorée (%s)", exc)
            return None

    def fetch(self) -> list[JobOffer]:
        offers: list[JobOffer] = []
        with httpx.Client() as client:
            for i, query in enumerate(WTTJ_QUERIES):
                if i > 0:
                    time.sleep(2.0)
                try:
                    html = self._fetch_page(client, query)
                except httpx.HTTPError as exc:
                    logger.warning("wttj: query '%s' a échoué: %s", query, exc)
                    continue
                raw_jobs = self._extract_jobs_from_html(html)
                for raw in raw_jobs:
                    offer = self._to_offer(raw)
                    if offer:
                        offers.append(offer)

        logger.info("wttj: %d offres récupérées", len(offers))
        return offers
