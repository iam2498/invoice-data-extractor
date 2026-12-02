from dataclasses import field
from pathlib import Path
import fitz

IMAGE_SUFFIXES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}

class UnsupportedFileError(Exception):
    pass

class ParsedDocument:
    text: str | None = None
    images: list[tuple[bytes, str]] = field(default_factory=list)
    source: str = ""  # "pdf_text", "pdf_scanned" or "image"

def parse_document(filename: str, data: bytes) -> ParsedDocument:
    suffix = Path(filename).suffix.lower()

    if suffix in IMAGE_SUFFIXES:
        return ParsedDocument(images=[(data, IMAGE_SUFFIXES[suffix])], source="image")
    if suffix == ".pdf":
        return _parse_pdf(data)
    raise UnsupportedFileError(f"Unsupported file type: {suffix or 'unknown'}")

def _parse_pdf(pdf_path) -> ParsedDocument:
    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        raise UnsupportedFileError(f"Could not open PDF: {e}")

    text = ""
    for page in doc:
        text += page.get_text().strip()
    doc.close()

    if len(text) >= 50:  # below this, treat the PDF as scanned
        return ParsedDocument(text=text, source="pdf_text")

    images = []
    for page in doc:
        pix = page.get_pixmap(dpi=150)
        images.append((pix.tobytes("png"), "image/png"))
    return ParsedDocument(images=images, source="pdf_scanned")