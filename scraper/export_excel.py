"""Export Excel formaté depuis la base SQLite."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from scraper.models import Config
from scraper.storage import Storage

logger = logging.getLogger(__name__)

COLUMNS = [
    ("entreprise", "Entreprise", 28),
    ("poste", "Poste", 40),
    ("url", "Lien", 40),
    ("source", "Plateforme", 14),
    ("posted_at", "Date pub.", 12),
    ("location", "Localisation", 22),
    ("contact_hr", "Contact RH", 22),
    ("score", "Score", 8),
    ("keywords_matched", "Mots-clés", 30),
    ("status", "Statut", 14),
    ("notes", "Notes", 30),
]

SOURCE_LABEL = {
    "france_travail": "France Travail",
    "apec": "Apec",
    "wttj": "WTTJ",
    "hellowork": "HelloWork",
    "company_boards": "Page carrière",
    "linkedin_csv": "LinkedIn",
    "indeed_csv": "Indeed",
    "csv_import": "CSV",
}


def export_to_excel(storage: Storage, config: Config, output_path: str | Path) -> int:
    """Génère jobs.xlsx. Retourne le nombre de lignes écrites."""
    rows = storage.all_for_export(min_score=config.excel_min_score)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Pipeline"

    # Header
    header_fill = PatternFill("solid", fgColor="1F2937")
    header_font = Font(bold=True, color="FFFFFF")
    for idx, (_, label, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=idx, value=label)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(idx)].width = width
    ws.row_dimensions[1].height = 22

    green_fill = PatternFill("solid", fgColor="C6EFCE")
    yellow_fill = PatternFill("solid", fgColor="FFEB9C")
    green_min = int(config.excel_highlight.get("green_min", 70))
    yellow_min = int(config.excel_highlight.get("yellow_min", 40))

    # Lignes
    for r_idx, row in enumerate(rows, start=2):
        kws = row.get("keywords_matched")
        kws_str = ""
        if kws:
            try:
                parsed = json.loads(kws)
                kws_str = ", ".join(parsed) if isinstance(parsed, list) else str(parsed)
            except json.JSONDecodeError:
                kws_str = str(kws)

        cells = {
            "entreprise": row.get("company", ""),
            "poste": row.get("title", ""),
            "url": row.get("url", ""),
            "source": SOURCE_LABEL.get(row.get("source", ""), row.get("source", "")),
            "posted_at": row.get("posted_at") or "",
            "location": row.get("location", ""),
            "contact_hr": row.get("contact_hr", ""),
            "score": row.get("score", 0),
            "keywords_matched": kws_str,
            "status": row.get("status", "nouveau"),
            "notes": row.get("notes", ""),
        }

        score = int(row.get("score", 0) or 0)
        row_fill = green_fill if score >= green_min else (yellow_fill if score >= yellow_min else None)

        for c_idx, (key, _, _) in enumerate(COLUMNS, start=1):
            val = cells[key]
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.alignment = Alignment(vertical="center", wrap_text=(key in {"poste", "notes", "keywords_matched"}))
            if row_fill is not None:
                cell.fill = row_fill
            if key == "url" and val:
                cell.hyperlink = val
                cell.font = Font(color="2563EB", underline="single")

    # Filtre auto + freeze pane
    ws.freeze_panes = "A2"
    last_col = get_column_letter(len(COLUMNS))
    ws.auto_filter.ref = f"A1:{last_col}{max(1, len(rows) + 1)}"

    wb.save(output_path)
    logger.info("export_excel: %d lignes écrites dans %s", len(rows), output_path)
    return len(rows)
