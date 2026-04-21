"""Dédup des offres : clé déterministe + fallback fuzzy sur même entreprise."""

from __future__ import annotations

from rapidfuzz import fuzz

from scraper.models import JobOffer
from scraper.normalize import dedupe_key, normalize_title, slugify

FUZZY_SAME_COMPANY_THRESHOLD = 92


def assign_ids(offers: list[JobOffer]) -> list[JobOffer]:
    """Calcule l'id (hash) pour chaque offre. Mute en place et retourne la liste."""
    for offer in offers:
        offer.id = dedupe_key(offer.company, offer.title, offer.url)
        offer.title_normalized = normalize_title(offer.title)
    return offers


def dedupe_within_run(offers: list[JobOffer]) -> list[JobOffer]:
    """
    Dédup à l'intérieur d'un run : plusieurs sources peuvent renvoyer la même offre.
    - Étape 1 : dédup par id exact (hash) → garde la 1ère rencontrée.
    - Étape 2 : fuzzy dédup par entreprise + titre_normalized ≥ threshold.
    """
    offers = assign_ids(offers)

    by_id: dict[str, JobOffer] = {}
    for o in offers:
        if o.id not in by_id:
            by_id[o.id] = o
        else:
            # Préférer la source avec plus d'info (description plus longue)
            if len(o.description) > len(by_id[o.id].description):
                by_id[o.id] = o

    unique = list(by_id.values())

    # Fuzzy pass : regroupe par slug(company), compare titres 2 à 2
    by_company: dict[str, list[JobOffer]] = {}
    for o in unique:
        key = slugify(o.company)
        by_company.setdefault(key, []).append(o)

    survivors: list[JobOffer] = []
    for _, group in by_company.items():
        kept: list[JobOffer] = []
        for candidate in group:
            matched_existing = False
            for existing in kept:
                ratio = fuzz.ratio(candidate.title_normalized, existing.title_normalized)
                if ratio >= FUZZY_SAME_COMPANY_THRESHOLD:
                    matched_existing = True
                    # Préférer l'offre avec description la plus longue
                    if len(candidate.description) > len(existing.description):
                        kept.remove(existing)
                        kept.append(candidate)
                    break
            if not matched_existing:
                kept.append(candidate)
        survivors.extend(kept)

    return survivors
