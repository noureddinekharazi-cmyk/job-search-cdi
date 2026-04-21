"""
Source HelloWork — scraping pages publiques de recherche.

HelloWork expose des pages de résultats HTML (pas d'API publique).
On scrappe les cartes d'offres sur la page de recherche. Rate limit 1 req / 2s.
"""

from __future__ import annotations

import logging
import os
import re
import time
from datetime import date, timedelta
from typing import Any
from urllib.parse import quote_plus, urljoin

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

from scraper.models import Config, JobOffer
from scraper.normalize import clean_whitespace, extract_hr_contact
from scraper.sources.base import Source

logger = logging.getLogger(__name__)

BASE_URL = "https://www.hellowork.com"
SEARCH_PATH = "/fr-fr/emploi/recherche.html"

HW_QUERIES = [
    "CRM Manager",
    "Marketing Automation",
    "Growth Marketing",
    "Data Marketing Manager",
]


class HelloWorkSource(Source):
    name = "hellowork"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self.user_agent = os.environ.get(
            "SCRAPER_USER_AGENT",
            "job-search-cdi/1.0 (+https://github.com/)",
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _fetch_search(self, client: httpx.Client, query: str) -> str:
        params = {
            "k": query,
            "l": "France",
            "c": "CDI",
        }
        qs = "&".join(f"{k}={quote_plus(str(v))}" for k, v in params.items())
        url = f"{BASE_URL}{SEARCH_PATH}?{qs}"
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

    def _parse_cards(self, html: str) -> list[dict[str, Any]]:
        """Parse les cartes d'offres depuis le HTML."""
        soup = BeautifulSoup(html, "lxml")
        cards = soup.select("[data-id-storage-target='item'], li[data-cy='serpCard'], article")
        out: list[dict[str, Any]] = []
        for c in cards:
            link = c.find("a", href=True)
            if not link:
                continue
            href = link.get("href", "")
            if "/emplois/" not in href and "/emploi/" not in href:
                continue
            title = clean_whitespace(link.get_text(" ", strip=True)) or clean_whitespace(
                link.get("aria-label", "")
            )
            company_el = c.find(attrs={"data-cy": "companyName"}) or c.find("p", class_=re.compile("company"))
            company = clean_whitespace(company_el.get_text(" ", strip=True)) if company_el else ""
            location_el = c.find(attrs={"data-cy": "localisationCard"}) or c.find(
                "div", class_=re.compile("tw-tag-contract|location")
            )
            location = clean_whitespace(location_el.get_text(" ", strip=True)) if location_el else ""
            date_el = c.find("time") or c.find(attrs={"data-cy": "publicationDate"})
            date_raw = clean_whitespace(date_el.get_text(" ", strip=True)) if date_el else ""

            out.append(
                {
                    "title": title,
                    "company": company,
                    "location": location,
                    "url": urljoin(BASE_URL, href),
                    "date_raw": date_raw,
                }
            )
        return out

    def _parse_hellowork_date(self, raw: str) -> date | None:
        """'Publié il y a 3 jours', 'Aujourd'hui', 'Hier'…"""
        if not raw:
            return None
        low = raw.lower()
        today = date.today()
        if "aujourd" in low:
            return today
        if "hier" in low:
            return today - timedelta(days=1)
        m = re.search(r"(\d+)\s*jour", low)
        if m:
            return today - timedelta(days=int(m.group(1)))
        m = re.search(r"(\d+)\s*semaine", low)
        if m:
            return today - timedelta(weeks=int(m.group(1)))
        m = re.search(r"(\d+)\s*mois", low)
        if m:
            return today - timedelta(days=int(m.group(1)) * 30)
        return None

    def _to_offer(self, raw: dict[str, Any]) -> JobOffer | None:
        try:
            title = raw["title"]
            company = raw.get("company") or "Non précisée"
            url = raw["url"]
            if not title or not url:
                return None
            posted = self._parse_hellowork_date(raw.get("date_raw", ""))
            description = ""  # cartes = pas de description ; fetch détaillé non fait pour rester léger
            contact_hr = extract_hr_contact(description)
            return JobOffer(
                source="hellowork",
                company=company,
                title=title,
                url=url,
                location=raw.get("location", ""),
                posted_at=posted,
                description=description,
                contact_hr=contact_hr,
                raw_payload=raw,
            )
        except Exception as exc:
            logger.warning("hellowork: offre ignorée (%s)", exc)
            return None

    def fetch(self) -> list[JobOffer]:
        offers: list[JobOffer] = []
        with httpx.Client() as client:
            for i, query in enumerate(HW_QUERIES):
                if i > 0:
                    time.sleep(2.0)
                try:
                    html = self._fetch_search(client, query)
                except httpx.HTTPError as exc:
                    logger.warning("hellowork: query '%s' a échoué: %s", query, exc)
                    continue
                cards = self._parse_cards(html)
                for raw in cards:
                    offer = self._to_offer(raw)
                    if offer:
                        offers.append(offer)

        logger.info("hellowork: %d offres récupérées", len(offers))
        return offers
