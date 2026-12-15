"""
utils/pdf_export.py
============================================================
BRIXIA - Conversion des rapports en PDF
============================================================

Présentation uniquement : le contenu scientifique des rapports
vient du moteur ; ce module le met en page dans un fichier PDF.

Formats pris en charge en entrée : .pdf (inchangé), .txt, .md, .json
============================================================
"""

from __future__ import annotations

import json
import textwrap
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

TEXT_SUFFIXES = {".txt", ".md", ".json"}

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 56.0
BODY_SIZE = 8.5
LINE_HEIGHT = 11.5
WRAP_COLUMNS = 98
HEADER_SIZE = 11

_FONTS: tuple[str, str, bool] | None = None


def _register_fonts() -> tuple[str, str, bool]:
    """Retourne (police du texte, police des titres, Unicode complet ?)."""
    global _FONTS

    if _FONTS is not None:
        return _FONTS

    try:
        import matplotlib

        folder = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
        mono = folder / "DejaVuSansMono.ttf"
        sans_bold = folder / "DejaVuSans-Bold.ttf"

        if mono.is_file() and sans_bold.is_file():
            pdfmetrics.registerFont(TTFont("BrixiaMono", str(mono)))
            pdfmetrics.registerFont(TTFont("BrixiaBold", str(sans_bold)))
            _FONTS = ("BrixiaMono", "BrixiaBold", True)
            return _FONTS

    except Exception:
        pass

    _FONTS = ("Courier", "Helvetica-Bold", False)
    return _FONTS


def _safe_text(text: str, unicode_ok: bool) -> str:
    """Remplace les caractères que la police de secours ne sait pas afficher."""
    text = text.replace("\t", "    ").replace("\r", "")

    if unicode_ok:
        return text

    return text.encode("cp1252", errors="replace").decode("cp1252")


def _json_to_lines(data: Any, indent: int = 0) -> list[str]:
    """Met un contenu JSON en lignes « clé : valeur » lisibles."""
    pad = "  " * indent
    lines: list[str] = []

    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, (dict, list)):
                lines.append(f"{pad}{key} :")
                lines.extend(_json_to_lines(value, indent + 1))
            else:
                lines.append(f"{pad}{key} : {value}")

    elif isinstance(data, list):
        for index, item in enumerate(data, start=1):
            if isinstance(item, (dict, list)):
                lines.append(f"{pad}- #{index}")
                lines.extend(_json_to_lines(item, indent + 1))
            else:
                lines.append(f"{pad}- {item}")

    else:
        lines.append(f"{pad}{data}")

    return lines


def _wrap(line: str) -> list[str]:
    """Coupe une ligne trop longue en conservant son retrait."""
    if len(line) <= WRAP_COLUMNS:
        return [line]

    stripped = line.lstrip(" ")
    indent = " " * (len(line) - len(stripped))

    return textwrap.wrap(
        stripped,
        width=WRAP_COLUMNS,
        initial_indent=indent,
        subsequent_indent=indent + "  ",
        break_long_words=True,
        break_on_hyphens=False,
    ) or [""]


def text_to_pdf_bytes(text: str, title: str = "BRIXIA", subtitle: str = "") -> bytes:
    """Met en page un texte brut dans un PDF A4 et retourne ses octets."""
    body_font, header_font, unicode_ok = _register_fonts()

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle(_safe_text(title, unicode_ok))
    pdf.setAuthor("BRIXIA")

    top = PAGE_HEIGHT - MARGIN
    bottom = MARGIN + 18

    def start_page(first: bool) -> float:
        y = top

        pdf.setFont(header_font, HEADER_SIZE)
        pdf.drawString(MARGIN, y, _safe_text(f"BRIXIA - {title}", unicode_ok))
        y -= 14

        if first and subtitle:
            pdf.setFont(body_font, 8)
            pdf.drawString(MARGIN, y, _safe_text(subtitle, unicode_ok))
            y -= 12

        pdf.setLineWidth(0.6)
        pdf.line(MARGIN, y, PAGE_WIDTH - MARGIN, y)

        return y - 16

    y = start_page(first=True)
    pdf.setFont(body_font, BODY_SIZE)

    for raw_line in text.splitlines() or [""]:
        for line in _wrap(_safe_text(raw_line, unicode_ok).rstrip()):
            if y < bottom:
                pdf.setFont(body_font, 8)
                pdf.drawCentredString(PAGE_WIDTH / 2, MARGIN - 6, f"- {pdf.getPageNumber()} -")
                pdf.showPage()
                y = start_page(first=False)
                pdf.setFont(body_font, BODY_SIZE)

            pdf.drawString(MARGIN, y, line)
            y -= LINE_HEIGHT

    pdf.setFont(body_font, 8)
    pdf.drawCentredString(PAGE_WIDTH / 2, MARGIN - 6, f"- {pdf.getPageNumber()} -")
    pdf.save()

    return buffer.getvalue()


def file_to_pdf(source: str | Path, title: str | None = None) -> Path | None:
    """
    Retourne le chemin d'un PDF correspondant au fichier source.

    - un PDF est retourné tel quel ;
    - un .txt, .md ou .json est converti dans un PDF de même nom, rangé
      dans le sous-dossier « pdf » (régénéré si la source est plus récente) ;
    - tout autre format, ou une erreur, retourne None.
    """
    try:
        path = Path(source).expanduser().resolve()

        if not path.is_file():
            return None

        suffix = path.suffix.lower()

        if suffix == ".pdf":
            return path

        if suffix not in TEXT_SUFFIXES:
            return None

        # Les PDF générés sont rangés à part pour ne jamais écraser
        # un PDF produit par le moteur scientifique.
        target = path.parent / "pdf" / f"{path.stem}.pdf"

        if target.is_file() and target.stat().st_mtime >= path.stat().st_mtime:
            return target

        content = path.read_text(encoding="utf-8", errors="replace")

        if suffix == ".json":
            content = "\n".join(_json_to_lines(json.loads(content)))

        label = title or path.stem.replace("_", " ").replace("-", " ").title()
        stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text_to_pdf_bytes(content, label, stamp))

        return target

    except Exception:
        return None