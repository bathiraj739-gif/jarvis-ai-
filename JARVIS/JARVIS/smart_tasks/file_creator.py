"""Create PDF, Word, and Excel files for JARVIS."""

from __future__ import annotations

from pathlib import Path
from typing import List, Sequence


class FileCreatorError(RuntimeError):
    """Raised when document creation fails."""


def create_pdf(path: Path, lines: Sequence[str]) -> None:
    """Create a simple PDF with each string on its own line."""
    try:
        from reportlab.lib.pagesizes import A4  # type: ignore
        from reportlab.pdfgen import canvas  # type: ignore
    except Exception as exc:  # noqa: BLE001
        raise FileCreatorError(
            "reportlab is required for PDF generation. Install with `pip install reportlab`."
        ) from exc

    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    y = height - 72  # 1 inch margin from top

    for line in lines:
        c.drawString(72, y, str(line))
        y -= 18  # line spacing
        if y < 72:
            c.showPage()
            y = height - 72

    c.save()


def create_word_doc(path: Path, paragraphs: Sequence[str]) -> None:
    """Create a Word document (.docx) with one paragraph per string."""
    try:
        from docx import Document  # type: ignore
    except Exception as exc:  # noqa: BLE001
        raise FileCreatorError(
            "python-docx is required for Word document generation. Install with `pip install python-docx`."
        ) from exc

    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)

    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(str(p))
    doc.save(str(path))


def create_excel_sheet(path: Path, headers: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    """Create an Excel workbook with a single sheet of tabular data."""
    try:
        from openpyxl import Workbook  # type: ignore
    except Exception as exc:  # noqa: BLE001
        raise FileCreatorError(
            "openpyxl is required for Excel generation. Install with `pip install openpyxl`."
        ) from exc

    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.append(list(headers))
    for row in rows:
        ws.append(list(row))
    wb.save(str(path))


__all__ = ["FileCreatorError", "create_pdf", "create_word_doc", "create_excel_sheet"]
