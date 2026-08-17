"""
Source company_boards — interroge directement les APIs publiques des ATS
(Greenhouse, Lever, Ashby, Workable) pour les entreprises listées dans
`company_boards` (config/search_config.yaml).

Complète les agrégateurs (France Travail, Apec, WTTJ, HelloWork) : beaucoup
de scale-ups tech ne publient leurs offres que sur leur propre page carrière,
jamais sur les job boards agrégés. Chaque entreprise du config expose un
`provider` (greenhouse|lever|ashby|workable) et un `slug` — l'identifiant
ATS visible dans l'URL publique de la page carrière ou dans l'onglet réseau
du navigateur (voir README pour la méthode de découverte).

Un slug invalide (entreprise qui a changé d'ATS, typo) déclenche un simple
warning loggé — jamais un crash du run global.
"""

from __future__ import annotations

import logging
import os
import time
from datetime import date
from typing import Any, Callable

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from scraper.models import Config, JobOffer
from scraper.normalize import clean_whitespace, extract_hr_contact, parse_date_fr
from scraper.sources.base import Source

logger = logging.getLogger(__name__)

RATE_LIMIT_SECONDS = 2.0


class CompanyBoardsSource(Source):
    name = "company_boards"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self.user_agent = os.environ.get(
            "SCRAPER_USER_AGENT",
            "job-search-cdi/1.0 (+https://github.com/)",
        )
        self.companies = config.company_boards

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10), reraise=True)
    def _get_json(self, client: httpx.Client, url: str, **kwargs: Any) -> Any:
        resp = client.get(
            url,
            headers={"User-Agent": self.user_agent, "Accept": "application/json"},
            timeout=20.0,
            **kwargs,
        )
        resp.raise_for_status()
        return resp.json()

    def _make_offer(
        self,
        company: str,
        title: str,
        url: str,
        location: str,
        posted: date | None,
        description: str,
        raw: dict[str, Any],
    ) -> JobOffer:
        return JobOffer(
            source="company_boards",
            company=company,
            title=title,
            url=url,
            location=location,
            posted_at=posted,
            description=description,
            contact_hr=extract_hr_contact(description),
            raw_payload=raw,
        )

    def _fetch_greenhouse(self, client: httpx.Client, slug: str, company: str) -> list[JobOffer]:
        data = self._get_json(client, f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
        offers = []
        for j in data.get("jobs", []):
            location = clean_whitespace((j.get("location") or {}).get("name", ""))
            description = clean_whitespace(j.get("content") or "")
            offers.append(self._make_offer(
                company,
                clean_whitespace(j.get("title", "")),
                j.get("absolute_url", ""),
                location,
                parse_date_fr(j.get("updated_at")),
                description,
                j,
            ))
        return offers

    def _fetch_lever(self, client: httpx.Client, slug: str, company: str) -> list[JobOffer]:
        data = self._get_json(client, f"https://api.lever.co/v0/postings/{slug}?mode=json")
        offers = []
        for j in data:
            categories = j.get("categories") or {}
            posted = None
            created_ms = j.get("createdAt")
            if created_ms:
                try:
                    posted = date.fromtimestamp(int(created_ms) / 1000)
                except (ValueError, OSError, OverflowError):
                    posted = None
            description = clean_whitespace(j.get("descriptionPlain") or "")
            offers.append(self._make_offer(
                company,
                clean_whitespace(j.get("text", "")),
                j.get("hostedUrl") or j.get("applyUrl", ""),
                clean_whitespace(categories.get("location") or ""),
                posted,
                description,
                j,
            ))
        return offers

    def _fetch_ashby(self, client: httpx.Client, slug: str, company: str) -> list[JobOffer]:
        data = self._get_json(client, f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=false")
        offers = []
        for j in data.get("jobs", []):
            description = clean_whitespace(j.get("descriptionPlain") or "")
            offers.append(self._make_offer(
                company,
                clean_whitespace(j.get("title", "")),
                j.get("jobUrl", ""),
                clean_whitespace(j.get("location") or ""),
                parse_date_fr(j.get("publishedAt")),
                description,
                j,
            ))
        return offers

    def _fetch_workable(self, client: httpx.Client, slug: str, company: str) -> list[JobOffer]:
        data = self._get_json(client, f"https://apply.workable.com/api/v1/widget/accounts/{slug}")
        offers = []
        for j in data.get("jobs", []):
            shortcode = j.get("shortcode", "")
            url = j.get("url") or (f"https://apply.workable.com/{slug}/j/{shortcode}/" if shortcode else "")
            location = clean_whitespace(", ".join(p for p in [j.get("city", ""), j.get("country", "")] if p))
            offers.append(self._make_offer(
                company,
                clean_whitespace(j.get("title", "")),
                url,
                location,
                parse_date_fr(j.get("published_on")),
                "",
                j,
            ))
        return offers

    def fetch(self) -> list[JobOffer]:
        if not self.companies:
            logger.info("company_boards: aucune entreprise configurée (voir company_boards: dans search_config.yaml)")
            return []

        fetchers: dict[str, Callable[[httpx.Client, str, str], list[JobOffer]]] = {
            "greenhouse": self._fetch_greenhouse,
            "lever": self._fetch_lever,
            "ashby": self._fetch_ashby,
            "workable": self._fetch_workable,
        }

        offers: list[JobOffer] = []
        with httpx.Client() as client:
            first = True
            for entry in self.companies:
                if not entry.get("enabled", True):
                    continue
                provider = entry.get("provider", "")
                slug = entry.get("slug", "")
                company = entry.get("name") or slug
                fetcher = fetchers.get(provider)
                if not fetcher or not slug:
                    logger.warning("company_boards: entrée invalide ignorée: %s", entry)
                    continue

                if not first:
                    time.sleep(RATE_LIMIT_SECONDS)
                first = False

                try:
                    company_offers = fetcher(client, slug, company)
                except httpx.HTTPStatusError as exc:
                    logger.warning(
                        "company_boards: %s (%s/%s) → HTTP %s, slug probablement invalide ou entreprise a changé d'ATS",
                        company, provider, slug, exc.response.status_code,
                    )
                    continue
                except httpx.HTTPError as exc:
                    logger.warning("company_boards: %s (%s/%s) a échoué: %s", company, provider, slug, exc)
                    continue

                logger.info("company_boards: %s → %d offres", company, len(company_offers))
                offers.extend(company_offers)

        logger.info("company_boards: %d offres récupérées au total (%d entreprises configurées)", len(offers), len(self.companies))
        return offers
