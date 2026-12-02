from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF

MIN_TEXT_CHARS = 50  # below this, treat the PDF as scanned
MAX_PAGES = 5  # invoices are short; protects cost and latency
IMAGE_SUFFIXES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


class UnsupportedFileError(Exception):
    pass


@dataclass
class ParsedDocument:
    text: str | None = None
    images: list[tuple[bytes, str]] = field(default_factory=list)  # (bytes, mime)
    source: str = ""  # "pdf_text", "pdf_scanned" or "image"


def parse_document(filename: str, data: bytes) -> ParsedDocument:
    suffix = Path(filename).suffix.lower()

    if suffix in IMAGE_SUFFIXES:
        return ParsedDocument(images=[(data, IMAGE_SUFFIXES[suffix])], source="image")

    if suffix == ".pdf":
        return _parse_pdf(data)

    raise UnsupportedFileError(f"Unsupported file type: {suffix or 'unknown'}")


def _parse_pdf(data: bytes) -> ParsedDocument:
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as e:
        raise UnsupportedFileError(f"Could not open PDF: {e}")

    pages = list(doc)[:MAX_PAGES]
    text = "\n".join(page.get_text() for page in pages).strip()

    if len(text) >= MIN_TEXT_CHARS:
        return ParsedDocument(text=text, source="pdf_text")

    # Scanned PDF: render each page to PNG for the vision model
    images = []
    for page in pages:
        pix = page.get_pixmap(dpi=150)
        images.append((pix.tobytes("png"), "image/png"))
    return ParsedDocument(images=images, source="pdf_scanned")