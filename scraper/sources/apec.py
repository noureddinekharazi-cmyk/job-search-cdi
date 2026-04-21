"""
Source Apec — endpoint JSON public de recherche d'offres cadres.

L'Apec expose un endpoint JSON utilisé par son site web. Pas de clé requise
mais il faut un User-Agent identifiable et respecter le rate limit (1 req / 2s).
"""

from __future__ import annotations

import logging
import os
import time
from datetime import date, timedelta
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from scraper.models import Config, JobOffer
from scraper.normalize import clean_whitespace, extract_hr_contact, parse_date_fr
from scraper.sources.base import Source

logger = logging.getLogger(__name__)

APEC_API = "https://www.apec.fr/cms/webservices/rechercheOffre"

# Mots-clés combinés côté Apec (champ motsCles)
APEC_QUERIES = [
    "CRM Manager",
    "Marketing Automation",
    "Data Marketing",
    "Marketing Operations",
    "Growth Marketing",
]


class ApecSource(Source):
    name = "apec"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self.user_agent = os.environ.get(
            "SCRAPER_USER_AGENT",
            "job-search-cdi/1.0 (+https://github.com/)",
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _search(self, client: httpx.Client, query: str) -> list[dict[str, Any]]:
        today = date.today()
        min_date = today - timedelta(days=self.config.max_age_days)
        payload = {
            "motsCles": query,
            "typeContrat": ["101888"],  # code Apec pour CDI
            "pagination": {"startIndex": 0, "range": 50},
            "sorts": [{"type": "SCORE", "direction": "DESCENDING"}],
            "datePublication": min_date.isoformat(),
        }
        resp = client.post(
            APEC_API,
            json=payload,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            timeout=20.0,
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("resultats", [])

    def _to_offer(self, raw: dict[str, Any]) -> JobOffer | None:
        try:
            title = clean_whitespace(raw.get("intitule") or raw.get("title", ""))
            company = clean_whitespace(
                raw.get("nomCommercial") or raw.get("entreprise", {}).get("nom") or "Non précisée"
            )
            numero = raw.get("numeroOffre") or raw.get("id") or ""
            slug = raw.get("slug") or ""
            url = f"https://www.apec.fr/candidat/recherche-emploi.html/emploi/detail-offre/{numero}" if numero else ""
            if slug:
                url = f"https://www.apec.fr/candidat/recherche-emploi.html/emploi/detail-offre/{numero}/{slug}"

            location_parts = []
            lieu = raw.get("lieuTravail") or {}
            if isinstance(lieu, dict):
                location_parts.append(lieu.get("libelleLieu", ""))
                location_parts.append(lieu.get("codePostal", ""))
            elif isinstance(lieu, str):
                location_parts.append(lieu)
            location = clean_whitespace(" ".join(p for p in location_parts if p))

            posted = parse_date_fr(raw.get("datePublication") or raw.get("dateCreation"))
            description = clean_whitespace(raw.get("texteOffre") or raw.get("description", ""))
            contact_hr = extract_hr_contact(description)

            return JobOffer(
                source="apec",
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
            logger.warning("apec: offre ignorée (%s)", exc)
            return None

    def fetch(self) -> list[JobOffer]:
        offers: list[JobOffer] = []
        with httpx.Client() as client:
            for i, query in enumerate(APEC_QUERIES):
                if i > 0:
                    time.sleep(2.0)  # rate limit courtoisie
                try:
                    results = self._search(client, query)
                except httpx.HTTPError as exc:
                    logger.warning("apec: query '%s' a échoué: %s", query, exc)
                    continue
                for raw in results:
                    offer = self._to_offer(raw)
                    if offer:
                        offers.append(offer)

        logger.info("apec: %d offres récupérées", len(offers))
        return offers
