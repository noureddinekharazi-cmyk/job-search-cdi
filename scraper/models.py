"""Schéma unifié des offres d'emploi."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SourceName = Literal[
    "france_travail",
    "apec",
    "wttj",
    "hellowork",
    "company_boards",
    "linkedin_csv",
    "indeed_csv",
    "csv_import",
]

Status = Literal[
    "nouveau",
    "à_candidater",
    "candidaté",
    "entretien_rh",
    "entretien_tech",
    "entretien_final",
    "offre",
    "refusé",
    "ignoré",
]


class JobOffer(BaseModel):
    """Offre normalisée, indépendante de la source."""

    model_config = ConfigDict(str_strip_whitespace=True)

    source: SourceName
    company: str
    title: str
    url: str
    location: str = ""
    posted_at: date | None = None
    contact_hr: str = ""
    description: str = ""
    raw_payload: dict[str, Any] = Field(default_factory=dict)

    # Champs calculés après ingestion, pas fournis par les sources
    id: str = ""
    title_normalized: str = ""
    keywords_matched: list[str] = Field(default_factory=list)
    score: int = 0
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    status: Status = "nouveau"
    notes: str = ""


class Config(BaseModel):
    """Configuration chargée depuis config/search_config.yaml."""

    model_config = ConfigDict(extra="allow")

    role_keywords: list[str]
    exclude_title_keywords: list[str]
    accepted_contract_types: list[str]
    max_age_days: int
    france_metropolitaine_departments: list[str]
    accept_full_remote_france: bool
    stack_keywords: list[str]
    sector_keywords: dict[str, list[str]]
    scoring: dict[str, Any]
    excel_min_score: int
    excel_highlight: dict[str, int]
    company_boards: list[dict[str, Any]] = Field(default_factory=list)
