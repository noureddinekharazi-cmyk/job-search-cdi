"""Interface commune aux sources d'offres."""

from __future__ import annotations

from abc import ABC, abstractmethod

from scraper.models import Config, JobOffer


class Source(ABC):
    """Une source d'offres d'emploi (API ou pages publiques)."""

    name: str

    def __init__(self, config: Config) -> None:
        self.config = config

    @abstractmethod
    def fetch(self) -> list[JobOffer]:
        """
        Récupère les offres depuis la source, retourne une liste normalisée.
        Gère elle-même rate-limiting, retries, pagination.
        """
        raise NotImplementedError
