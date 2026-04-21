"""Normalisation des champs d'offre (titres, dates, localisation, contact RH)."""

from __future__ import annotations

import hashlib
import re
from datetime import date, datetime
from urllib.parse import urlparse

from dateutil import parser as dateparser


_WS_RE = re.compile(r"\s+")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_DEPT_RE = re.compile(r"\b(\d{2}|2A|2B)\b")

# Mapping ville / métropole → département dominant
_CITY_TO_DEPT = {
    "paris": "75",
    "lyon": "69",
    "marseille": "13",
    "toulouse": "31",
    "nice": "06",
    "nantes": "44",
    "strasbourg": "67",
    "montpellier": "34",
    "bordeaux": "33",
    "lille": "59",
    "rennes": "35",
    "reims": "51",
    "saint-étienne": "42",
    "le havre": "76",
    "toulon": "83",
    "grenoble": "38",
    "dijon": "21",
    "angers": "49",
    "nîmes": "30",
    "saint-denis": "93",
    "aix-en-provence": "13",
    "brest": "29",
    "le mans": "72",
    "amiens": "80",
    "tours": "37",
    "limoges": "87",
    "clermont-ferrand": "63",
    "villeurbanne": "69",
    "besançon": "25",
    "metz": "57",
    "perpignan": "66",
    "orléans": "45",
    "mulhouse": "68",
    "rouen": "76",
    "caen": "14",
    "nancy": "54",
    "boulogne-billancourt": "92",
    "argenteuil": "95",
    "montreuil": "93",
    "roubaix": "59",
    "tourcoing": "59",
    "nanterre": "92",
    "avignon": "84",
    "créteil": "94",
    "versailles": "78",
    "courbevoie": "92",
    "vitry-sur-seine": "94",
    "colombes": "92",
    "asnières-sur-seine": "92",
    "aulnay-sous-bois": "93",
    "rueil-malmaison": "92",
    "saint-maur-des-fossés": "94",
    "champigny-sur-marne": "94",
    "antibes": "06",
    "issy-les-moulineaux": "92",
    "neuilly-sur-seine": "92",
    "levallois-perret": "92",
    "cergy": "95",
    "noisy-le-grand": "93",
    "la défense": "92",
    "puteaux": "92",
}


def slugify(s: str) -> str:
    """'La Société ABC, SARL' → 'la-societe-abc-sarl'"""
    s = s.lower().strip()
    s = (
        s.replace("é", "e").replace("è", "e").replace("ê", "e").replace("ë", "e")
        .replace("à", "a").replace("â", "a").replace("ä", "a")
        .replace("î", "i").replace("ï", "i")
        .replace("ô", "o").replace("ö", "o")
        .replace("ù", "u").replace("û", "u").replace("ü", "u")
        .replace("ç", "c")
    )
    s = _NON_ALNUM_RE.sub("-", s)
    return s.strip("-")


def clean_whitespace(s: str) -> str:
    return _WS_RE.sub(" ", s).strip()


def normalize_title(title: str) -> str:
    """Titre simplifié pour matching fuzzy et détection mots-clés."""
    t = title.lower()
    t = clean_whitespace(t)
    # Retire genre/nombre à la Pôle Emploi
    t = re.sub(r"\s*\(h/f\)\s*", " ", t)
    t = re.sub(r"\s*h/f\s*", " ", t)
    t = re.sub(r"\s*\(f/h\)\s*", " ", t)
    t = re.sub(r"\s*f/h\s*", " ", t)
    return clean_whitespace(t)


def registrable_domain(url: str) -> str:
    """'https://jobs.example.com/foo/bar' → 'example.com'. Best-effort sans tld-list."""
    try:
        host = urlparse(url).hostname or ""
    except Exception:
        return ""
    host = host.lower()
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    # tld composé type .co.uk ignoré (France → quasi tous .fr / .com)
    return ".".join(parts[-2:])


def dedupe_key(company: str, title: str, url: str) -> str:
    """Clé stable sha1 pour dédup."""
    parts = [
        slugify(company),
        slugify(normalize_title(title)),
        registrable_domain(url),
    ]
    raw = "|".join(parts).encode("utf-8")
    return hashlib.sha1(raw).hexdigest()


def parse_date_fr(raw: str | None) -> date | None:
    """Parse une date source (string ISO ou FR). Retourne None si invalide."""
    if not raw:
        return None
    raw = raw.strip()
    if not raw:
        return None
    try:
        return dateparser.parse(raw, dayfirst=True).date()
    except (ValueError, TypeError):
        return None


def detect_department(location: str) -> str | None:
    """Essaie de détecter le code département depuis une localisation brute."""
    if not location:
        return None
    loc_low = location.lower()

    # 1. Match direct sur ville connue
    for city, dept in _CITY_TO_DEPT.items():
        if city in loc_low:
            return dept

    # 2. Match parenthèse (75), (92), (2A)...
    m = re.search(r"\((\d{2}|2A|2B)\)", location)
    if m:
        return m.group(1)

    # 3. Code postal 5 chiffres → 2 premiers
    m = re.search(r"\b(\d{5})\b", location)
    if m:
        cp = m.group(1)
        return cp[:2] if cp[:2] != "00" else None

    # 4. Code département seul
    m = _DEPT_RE.search(location)
    if m:
        return m.group(1)

    return None


def detect_remote(location: str, description: str) -> bool:
    """True si l'offre mentionne remote / télétravail."""
    text = (location + " " + description).lower()
    remote_markers = [
        "full remote",
        "100% remote",
        "100% télétravail",
        "full télétravail",
        "télétravail complet",
        "remote france",
        "télétravail total",
        "teletravail total",
        "anywhere in france",
    ]
    return any(m in text for m in remote_markers)


def extract_hr_contact(description: str) -> str:
    """Extrait un email de contact RH depuis la description si présent."""
    if not description:
        return ""
    match = _EMAIL_RE.search(description)
    return match.group(0) if match else ""


def is_fresh(posted_at: date | None, max_age_days: int, today: date | None = None) -> bool:
    """True si l'offre est dans la fenêtre de fraîcheur."""
    if posted_at is None:
        # Pas de date → on garde (on ne peut pas exclure à tort)
        return True
    today = today or date.today()
    delta = (today - posted_at).days
    return 0 <= delta <= max_age_days


def to_datetime_now() -> datetime:
    """Timestamp uniforme pour first_seen_at / last_seen_at."""
    return datetime.utcnow().replace(microsecond=0)
