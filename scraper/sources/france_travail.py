"""
Source France Travail — API officielle "Offres d'emploi v2".

Doc : https://francetravail.io/data/api/offres-emploi
Auth : OAuth2 client_credentials, scope = "api_offresdemploiv2 o2dsoffre"
"""

from __future__ import annotations

import logging
import os
from datetime import date, timedelta
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from scraper.models import Config, JobOffer
from scraper.normalize import clean_whitespace, extract_hr_contact, parse_date_fr
from scraper.sources.base import Source

logger = logging.getLogger(__name__)

TOKEN_URL = "https://entreprise.francetravail.fr/connexion/oauth2/access_token"
SEARCH_URL = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"
SCOPE = "api_offresdemploiv2 o2dsoffre"

# Code ROME le plus proche du marketing digital / data marketing
# M1705 = Marketing / E1103 = Communication / M1402 = Conseil en organisation
# On utilise plutôt les mots-clés via paramètre `motsCles`.
# France métropolitaine = commune inutile, on filtre via département ensuite.


class FranceTravailSource(Source):
    name = "france_travail"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self.client_id = os.environ.get("FRANCE_TRAVAIL_CLIENT_ID", "")
        self.client_secret = os.environ.get("FRANCE_TRAVAIL_CLIENT_SECRET", "")
        self._token: str | None = None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _get_token(self, client: httpx.Client) -> str:
        if self._token:
            return self._token
        if not self.client_id or not self.client_secret:
            raise RuntimeError(
                "FRANCE_TRAVAIL_CLIENT_ID et FRANCE_TRAVAIL_CLIENT_SECRET doivent être "
                "renseignés dans .env. Voir .env.example."
            )
        resp = client.post(
            TOKEN_URL,
            params={"realm": "/partenaire"},
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "scope": SCOPE,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15.0,
        )
        resp.raise_for_status()
        self._token = resp.json()["access_token"]
        return self._token

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _search_page(
        self, client: httpx.Client, motscles: str, range_header: str
    ) -> dict[str, Any]:
        token = self._get_token(client)
        today = date.today()
        min_date = today - timedelta(days=self.config.max_age_days)
        params = {
            "motsCles": motscles,
            "typeContrat": "CDI",
            "minCreationDate": f"{min_date.isoformat()}T00:00:00Z",
            "maxCreationDate": f"{today.isoformat()}T23:59:59Z",
            "range": range_header,
        }
        resp = client.get(
            SEARCH_URL,
            params=params,
            headers={"Authorization": f"Bearer {token}"},
            timeout=20.0,
        )
        if resp.status_code == 204:
            return {"resultats": []}
        if resp.status_code == 206:
            return resp.json()
        resp.raise_for_status()
        return resp.json()

    def _build_motscles(self) -> str:
        """
        Concatène les mots-clés de rôle en syntaxe motsCles France Travail.
        L'API accepte max ~3 mots-clés : on prend les plus discriminants.
        """
        top = [
            "CRM Manager",
            "Marketing Automation",
            "Data Marketing",
        ]
        return ",".join(top)

    def _to_offer(self, raw: dict[str, Any]) -> JobOffer | None:
        """Mappe une offre France Travail brute vers JobOffer."""
        try:
            title = raw.get("intitule", "").strip()
            company_info = raw.get("entreprise") or {}
            company = (company_info.get("nom") or "Non précisée").strip()
            offer_id = raw.get("id", "")
            url = f"https://candidat.francetravail.fr/offres/recherche/detail/{offer_id}" if offer_id else ""
            lieu = raw.get("lieuTravail") or {}
            location = clean_whitespace(
                f"{lieu.get('libelle', '')} {lieu.get('codePostal', '')}".strip()
            )
            posted = parse_date_fr(raw.get("dateCreation"))
            description = clean_whitespace(raw.get("description", ""))
            contact_hr = extract_hr_contact(description)

            return JobOffer(
                source="france_travail",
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
            logger.warning("france_travail: offre ignorée (%s): %s", exc, raw.get("id"))
            return None

    def fetch(self) -> list[JobOffer]:
        offers: list[JobOffer] = []
        if not self.client_id or not self.client_secret:
            logger.warning(
                "france_travail: credentials manquants, source ignorée. "
                "Renseigne FRANCE_TRAVAIL_CLIENT_ID et FRANCE_TRAVAIL_CLIENT_SECRET."
            )
            return offers

        motscles = self._build_motscles()
        with httpx.Client() as client:
            # Pagination par tranches de 150 (limite API)
            start = 0
            page_size = 149
            max_total = 450  # safety cap
            while start < max_total:
                range_header = f"{start}-{start + page_size}"
                data = self._search_page(client, motscles, range_header)
                results = data.get("resultats", [])
                if not results:
                    break
                for raw in results:
                    offer = self._to_offer(raw)
                    if offer:
                        offers.append(offer)
                if len(results) < page_size + 1:
                    break
                start += page_size + 1

        logger.info("france_travail: %d offres récupérées", len(offers))
        return offers
