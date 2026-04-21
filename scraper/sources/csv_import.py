"""
Source csv_import — ingère les CSV déposés dans data/imports/.

Workflow manuel pour LinkedIn / Indeed :
1. Rechercher sur LinkedIn Sales Navigator ou Indeed
2. Exporter ou copier-coller dans un CSV avec colonnes :
     company, title, url, location, posted_at, contact_hr, notes
3. Déposer le fichier dans data/imports/
4. Lancer : python -m scraper.cli run --source csv_import

Une fois traité, le fichier est déplacé vers data/imports/processed/.
"""

from __future__ import annotations

import csv
import logging
import os
import shutil
from datetime import date, datetime
from pathlib import Path

from scraper.models import Config, JobOffer, SourceName
from scraper.normalize import clean_whitespace, extract_hr_contact, parse_date_fr
from scraper.sources.base import Source

logger = logging.getLogger(__name__)


class CsvImportSource(Source):
    name = "csv_import"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        data_dir = Path(os.environ.get("DATA_DIR", "./data")).resolve()
        self.imports_dir = data_dir / "imports"
        self.processed_dir = self.imports_dir / "processed"

    def _detect_source_name(self, filename: str) -> SourceName:
        """Détecte la source depuis le nom de fichier."""
        low = filename.lower()
        if "linkedin" in low:
            return "linkedin_csv"
        if "indeed" in low:
            return "indeed_csv"
        return "csv_import"

    def _parse_row(self, row: dict, source_name: SourceName) -> JobOffer | None:
        """Construit une JobOffer depuis une ligne CSV."""
        try:
            # Mapping case-insensitive
            norm = {k.lower().strip(): (v or "").strip() for k, v in row.items()}

            company = norm.get("company") or norm.get("entreprise") or ""
            title = norm.get("title") or norm.get("poste") or norm.get("intitule", "")
            url = norm.get("url") or norm.get("lien", "")
            location = norm.get("location") or norm.get("localisation", "")
            posted_raw = norm.get("posted_at") or norm.get("date", "") or norm.get("date_publication", "")
            contact_hr = norm.get("contact_hr") or norm.get("contact", "")
            notes = norm.get("notes", "")
            description = norm.get("description", "")

            if not company or not title or not url:
                logger.warning("csv_import: ligne incomplète ignorée: %s", row)
                return None

            posted = parse_date_fr(posted_raw)

            if not contact_hr:
                contact_hr = extract_hr_contact(description)

            return JobOffer(
                source=source_name,
                company=clean_whitespace(company),
                title=clean_whitespace(title),
                url=clean_whitespace(url),
                location=clean_whitespace(location),
                posted_at=posted,
                description=description,
                contact_hr=contact_hr,
                notes=notes,
                raw_payload=row,
            )
        except Exception as exc:
            logger.warning("csv_import: erreur parse ligne (%s): %s", exc, row)
            return None

    def _process_file(self, path: Path) -> list[JobOffer]:
        offers: list[JobOffer] = []
        source_name = self._detect_source_name(path.name)
        try:
            with path.open(encoding="utf-8-sig", newline="") as f:
                # Détection délimiteur
                sample = f.read(4096)
                f.seek(0)
                try:
                    dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
                except csv.Error:
                    dialect = csv.excel
                reader = csv.DictReader(f, dialect=dialect)
                for row in reader:
                    offer = self._parse_row(row, source_name)
                    if offer:
                        offers.append(offer)
        except UnicodeDecodeError:
            # Fallback latin-1 (Excel Windows)
            with path.open(encoding="latin-1", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    offer = self._parse_row(row, source_name)
                    if offer:
                        offers.append(offer)
        return offers

    def fetch(self) -> list[JobOffer]:
        if not self.imports_dir.exists():
            self.imports_dir.mkdir(parents=True, exist_ok=True)
            return []

        offers: list[JobOffer] = []
        files = sorted(self.imports_dir.glob("*.csv"))
        if not files:
            logger.info("csv_import: aucun fichier à ingérer dans %s", self.imports_dir)
            return offers

        self.processed_dir.mkdir(parents=True, exist_ok=True)
        for f in files:
            logger.info("csv_import: ingestion %s", f.name)
            file_offers = self._process_file(f)
            offers.extend(file_offers)
            # Déplace avec timestamp pour éviter collision
            ts = datetime.now().strftime("%Y%m%d-%H%M%S")
            dest = self.processed_dir / f"{ts}__{f.name}"
            shutil.move(str(f), str(dest))

        logger.info("csv_import: %d offres ingérées depuis %d fichiers", len(offers), len(files))
        return offers
