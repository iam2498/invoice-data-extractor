from dataclasses import dataclass, field
from pathlib import Path
import fitz

IMAGE_SUFFIXES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}

MIN_PAGE_TEXT_LENGTH = 50

class UnsupportedFileError(Exception):
    pass

@dataclass
class ParsedDocument:
    text: str | None = None
    images: list[tuple[bytes, str]] = field(default_factory=list)
    source: str = ""

def parse_document(filename: str, data: bytes) -> ParsedDocument:
    suffix = Path(filename).suffix.lower()

    if not data:
        raise UnsupportedFileError("File is empty")

    if suffix in IMAGE_SUFFIXES:
        return ParsedDocument(
            images=[(data, IMAGE_SUFFIXES[suffix])],
            source="image"
        )

    if suffix == ".pdf":
        return _parse_pdf(data)

    raise UnsupportedFileError(
        f"Unsupported file type: {suffix or 'unknown'}"
    )

def _parse_pdf(pdf_bytes: bytes) -> ParsedDocument:
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:

            if doc.is_encrypted:
                raise UnsupportedFileError("Password-protected PDF")

            text_parts = []
            images = []

            for page in doc:
                page_text = page.get_text("text").strip()

                if len(page_text) >= MIN_PAGE_TEXT_LENGTH:
                    text_parts.append(page_text)

                else:
                    # Render scanned or low-text pages
                    pix = page.get_pixmap(dpi=150)
                    images.append(
                        (pix.tobytes("png"), "image/png")
                    )

            text = "\n\n".join(text_parts) or None

            if text and images:
                source = "pdf_mixed"
            elif images:
                source = "pdf_scanned"
            else:
                source = "pdf_text"

            return ParsedDocument(
                text=text,
                images=images,
                source=source
            )

    except UnsupportedFileError:
        raise

    except Exception as e:
        raise UnsupportedFileError(
            "Could not open or process PDF"
        ) from e
