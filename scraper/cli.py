"""
CLI : `python -m scraper.cli <command>`

Commands:
  run [--source X] [--dry-run]   Lance l'ingestion (toutes sources ou une seule)
  export                         Régénère data/jobs.xlsx depuis la DB
  stats                          Affiche les compteurs
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from datetime import date
from pathlib import Path

import yaml
from dotenv import load_dotenv

from scraper.dedupe import dedupe_within_run
from scraper.export_excel import export_to_excel
from scraper.models import Config, JobOffer
from scraper.normalize import detect_department, detect_remote, is_fresh, normalize_title
from scraper.scoring import score_offer
from scraper.sources import SOURCES
from scraper.storage import Storage, get_default_db_path

logger = logging.getLogger("scraper")


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-7s %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def load_config() -> Config:
    cfg_path = Path(__file__).resolve().parent.parent / "config" / "search_config.yaml"
    with cfg_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return Config(**data)


def filter_offer(offer: JobOffer, config: Config, today: date | None = None) -> tuple[bool, str]:
    """Applique les filtres dur : contrat, titre, localisation, fraîcheur."""
    today = today or date.today()

    # Exclusions titre
    t_low = normalize_title(offer.title)
    for excl in config.exclude_title_keywords:
        if excl.lower() in t_low:
            return False, f"exclusion titre: {excl}"

    # Match mot-clé rôle (au moins un)
    matched = [kw for kw in config.role_keywords if kw.lower() in t_low]
    if not matched:
        return False, "aucun mot-clé rôle matché"

    # Fraîcheur
    if not is_fresh(offer.posted_at, config.max_age_days, today=today):
        return False, f"trop ancien ({offer.posted_at})"

    # Localisation : France métro OU remote France
    remote = detect_remote(offer.location, offer.description)
    if remote and config.accept_full_remote_france:
        return True, "ok (remote france)"

    dept = detect_department(offer.location)
    if dept is None:
        # Pas identifiable → on garde (on préfère le faux positif au faux négatif)
        return True, "ok (localisation non identifiée)"
    if dept in config.france_metropolitaine_departments:
        return True, "ok"
    return False, f"hors France métropolitaine (dept={dept})"


def cmd_run(args: argparse.Namespace) -> int:
    config = load_config()
    sources_to_run = [args.source] if args.source else list(SOURCES.keys())

    all_offers: list[JobOffer] = []
    for src_name in sources_to_run:
        if src_name not in SOURCES:
            logger.error("Source inconnue: %s (disponibles: %s)", src_name, ", ".join(SOURCES))
            return 2
        cls = SOURCES[src_name]
        logger.info("=== Source: %s ===", src_name)
        try:
            offers = cls(config).fetch()
        except Exception:
            logger.exception("Source %s a planté, skip", src_name)
            continue
        all_offers.extend(offers)

    logger.info("Total brut: %d offres", len(all_offers))

    # Dédup intra-run
    deduped = dedupe_within_run(all_offers)
    logger.info("Après dédup intra-run: %d offres", len(deduped))

    # Filtrage
    today = date.today()
    kept: list[JobOffer] = []
    rejected = 0
    for offer in deduped:
        ok, reason = filter_offer(offer, config, today=today)
        if not ok:
            rejected += 1
            logger.debug("REJET [%s] %s — %s", offer.source, offer.title, reason)
            continue
        score_offer(offer, config, today=today)
        kept.append(offer)

    logger.info("Filtrés: %d — Conservés: %d (dont score ≥ %d: %d)",
                rejected, len(kept), config.excel_min_score,
                sum(1 for o in kept if o.score >= config.excel_min_score))

    if args.dry_run:
        # Affiche les 10 meilleures, n'écrit rien
        top = sorted(kept, key=lambda o: o.score, reverse=True)[:10]
        print("\n--- DRY RUN — TOP 10 ---")
        for o in top:
            print(f"[{o.score:3}] {o.source:15} | {o.company[:25]:25} | {o.title[:50]:50} | {o.location[:20]:20}")
        return 0

    # Persist
    db_path = get_default_db_path()
    storage = Storage(db_path)
    inserted, updated = storage.upsert(kept)
    logger.info("DB %s: %d inserted, %d updated", db_path, inserted, updated)

    # Export Excel
    xlsx_path = db_path.parent / "jobs.xlsx"
    count = export_to_excel(storage, config, xlsx_path)
    logger.info("Export Excel %s: %d lignes", xlsx_path, count)
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    config = load_config()
    db_path = get_default_db_path()
    if not db_path.exists():
        logger.error("Aucune DB trouvée à %s — lance d'abord `run`", db_path)
        return 1
    storage = Storage(db_path)
    xlsx_path = db_path.parent / "jobs.xlsx"
    count = export_to_excel(storage, config, xlsx_path)
    logger.info("Export régénéré: %d lignes", count)
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    db_path = get_default_db_path()
    if not db_path.exists():
        logger.error("Aucune DB trouvée à %s — lance d'abord `run`", db_path)
        return 1
    storage = Storage(db_path)
    stats = storage.stats()
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    load_dotenv()

    parser = argparse.ArgumentParser(prog="scraper", description="job-search-cdi scraper CLI")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser("run", help="Run ingestion")
    p_run.add_argument("--source", choices=list(SOURCES.keys()), help="Une seule source (défaut: toutes)")
    p_run.add_argument("--dry-run", action="store_true", help="N'écrit pas en DB, affiche top 10")
    p_run.set_defaults(func=cmd_run)

    p_export = sub.add_parser("export", help="Régénère data/jobs.xlsx depuis la DB")
    p_export.set_defaults(func=cmd_export)

    p_stats = sub.add_parser("stats", help="Affiche des compteurs DB")
    p_stats.set_defaults(func=cmd_stats)

    args = parser.parse_args(argv)
    setup_logging(verbose=args.verbose)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
