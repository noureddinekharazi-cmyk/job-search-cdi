"""Calcul du score de priorité 0-100 pour une offre."""

from __future__ import annotations

from datetime import date

from scraper.models import Config, JobOffer
from scraper.normalize import detect_department, detect_remote, normalize_title

# Départements / métropoles majeures hors petite-grande couronne IDF
_METROPOLES_MAJEURES = {
    "69",  # Lyon (Rhône)
    "33",  # Bordeaux (Gironde)
    "31",  # Toulouse (Haute-Garonne)
    "44",  # Nantes (Loire-Atlantique)
    "59",  # Lille (Nord)
    "13",  # Marseille (Bouches-du-Rhône)
    "67",  # Strasbourg (Bas-Rhin)
    "34",  # Montpellier (Hérault)
    "35",  # Rennes (Ille-et-Vilaine)
    "38",  # Grenoble (Isère)
    "06",  # Nice (Alpes-Maritimes)
}

_PETITE_COURONNE = {"92", "93", "94"}
_GRANDE_COURONNE = {"77", "78", "91", "95"}


def score_role(title: str, role_keywords: list[str], max_points: int) -> tuple[int, list[str]]:
    """Score fit poste + liste des mots-clés matchés."""
    t = normalize_title(title)
    matched = [kw for kw in role_keywords if kw.lower() in t]
    if not matched:
        return 0, []
    # 1 match = 60% des points, 2+ matches = 100%
    if len(matched) >= 2:
        return max_points, matched
    return int(round(max_points * 0.6)), matched


def score_sector(description: str, sector_keywords: dict[str, list[str]], max_points: int) -> int:
    """Fit secteur : B2B/SaaS/scale-up détection."""
    text = description.lower()
    if not text:
        return 0
    b2b_hits = sum(1 for kw in sector_keywords.get("b2b", []) if kw.lower() in text)
    ent_hits = sum(1 for kw in sector_keywords.get("enterprise", []) if kw.lower() in text)

    if b2b_hits >= 2:
        return max_points
    if b2b_hits == 1 and ent_hits >= 1:
        return max_points
    if b2b_hits == 1 or ent_hits >= 2:
        return int(round(max_points * 0.7))
    if ent_hits == 1:
        return int(round(max_points * 0.4))
    return 0


def score_stack(description: str, stack_keywords: list[str], max_points: int) -> tuple[int, list[str]]:
    """Fit stack : nombre d'outils matchés."""
    text = description.lower()
    if not text:
        return 0, []
    matched = [kw for kw in stack_keywords if kw.lower() in text]
    if len(matched) >= 3:
        return max_points, matched
    if len(matched) == 2:
        return int(round(max_points * 0.8)), matched
    if len(matched) == 1:
        return int(round(max_points * 0.5)), matched
    return 0, []


def score_location(location: str, description: str, config: Config) -> int:
    """Score localisation, fonction de la zone."""
    loc_cfg = config.scoring.get("localisation", {})
    default = 0
    remote = detect_remote(location, description)
    if remote and config.accept_full_remote_france:
        return int(loc_cfg.get("remote_france", 10))

    dept = detect_department(location)
    if dept is None:
        return default

    if dept == "75":
        return int(loc_cfg.get("paris_intra", 10))
    if dept in _PETITE_COURONNE:
        return int(loc_cfg.get("petite_couronne", 9))
    if dept in _GRANDE_COURONNE:
        return int(loc_cfg.get("grande_couronne", 8))
    if dept in _METROPOLES_MAJEURES:
        return int(loc_cfg.get("metropoles_majeures", 9))
    if dept in config.france_metropolitaine_departments:
        return int(loc_cfg.get("autres_departements", 6))
    return default


def score_seniority(description: str, max_points: int) -> int:
    """
    Heuristique séniorité à partir d'expressions type '2-5 ans', 'junior', 'senior'.
    On préfère un score modéré plutôt qu'un faux négatif.
    """
    text = description.lower()
    if not text:
        return int(round(max_points * 0.5))

    # "X ans" ou "X années"
    import re
    years_matches = re.findall(r"(\d+)\s*(?:à|-|—)?\s*(\d+)?\s*an(?:s|née|nées)", text)
    ranges = []
    for a, b in years_matches:
        a_i = int(a)
        b_i = int(b) if b else a_i
        ranges.append((min(a_i, b_i), max(a_i, b_i)))

    if ranges:
        low, high = min(r[0] for r in ranges), max(r[1] for r in ranges)
        if 2 <= low <= 5 or 2 <= high <= 5:
            return max_points
        if low <= 2 and high <= 7:
            return int(round(max_points * 0.7))
        return int(round(max_points * 0.3))

    if "junior" in text and "senior" not in text:
        return int(round(max_points * 0.7))
    if "senior" in text and "junior" not in text:
        return int(round(max_points * 0.4))
    if "confirmé" in text or "intermédiaire" in text:
        return max_points
    return int(round(max_points * 0.5))


def score_freshness(posted_at: date | None, config: Config, today: date | None = None) -> int:
    """Score fraîcheur : 10 si ≤ 7j, 7 si ≤ 14j, 4 si ≤ 21j."""
    max_points = int(config.scoring.get("fraicheur_max", 10))
    thresholds = config.scoring.get("fraicheur", {})
    excellent = int(thresholds.get("seuil_excellent_jours", 7))
    bon = int(thresholds.get("seuil_bon_jours", 14))
    acceptable = int(thresholds.get("seuil_acceptable_jours", 21))

    if posted_at is None:
        return int(round(max_points * 0.5))

    today = today or date.today()
    days = (today - posted_at).days
    if days < 0:
        return max_points
    if days <= excellent:
        return max_points
    if days <= bon:
        return int(round(max_points * 0.7))
    if days <= acceptable:
        return int(round(max_points * 0.4))
    return 0


def score_offer(offer: JobOffer, config: Config, today: date | None = None) -> None:
    """Calcule et stocke `score` + `keywords_matched` sur l'offre (mute en place)."""
    s = config.scoring
    role_pts, role_matched = score_role(
        offer.title, config.role_keywords, int(s.get("fit_poste_max", 30))
    )
    sector_pts = score_sector(offer.description, config.sector_keywords, int(s.get("fit_secteur_max", 20)))
    stack_pts, stack_matched = score_stack(
        offer.description, config.stack_keywords, int(s.get("fit_stack_max", 15))
    )
    loc_pts = score_location(offer.location, offer.description, config)
    # Clamp localisation au max configuré
    loc_pts = min(loc_pts, int(s.get("localisation_max", 10)))

    sen_pts = score_seniority(offer.description, int(s.get("seniorite_max", 15)))
    fresh_pts = score_freshness(offer.posted_at, config, today=today)

    total = role_pts + sector_pts + stack_pts + loc_pts + sen_pts + fresh_pts
    offer.score = max(0, min(100, total))
    offer.keywords_matched = sorted(set(role_matched + stack_matched))
