"""
OCR client abstraction — supports Tesseract (local) and AWS Textract.
Returns a normalized OcrResult regardless of backend.
"""

import io
import logging
from dataclasses import dataclass, field

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class OcrResult:
    raw_text: str
    pages: int = 1
    confidence: float = 0.0
    # Page-level text blocks for layout-aware processing
    blocks: list[dict] = field(default_factory=list)


def extract_text(file_bytes: bytes, content_type: str) -> OcrResult:
    """Dispatch to configured OCR backend."""
    if settings.ocr_provider == "textract":
        return _textract_extract(file_bytes, content_type)
    return _tesseract_extract(file_bytes, content_type)


def _tesseract_extract(file_bytes: bytes, content_type: str) -> OcrResult:
    try:
        import pytesseract
        from PIL import Image
        from pdf2image import convert_from_bytes

        if content_type == "application/pdf":
            images = convert_from_bytes(file_bytes, dpi=200)
        else:
            images = [Image.open(io.BytesIO(file_bytes))]

        pages_text = []
        for img in images:
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            page_text = " ".join(w for w in data["text"] if w.strip())
            pages_text.append(page_text)

        raw_text = "\n\n".join(pages_text)
        # Rough confidence: average non-empty word confidence
        confidences = [int(c) for c in data["conf"] if str(c).lstrip("-").isdigit() and int(c) >= 0]
        avg_conf = sum(confidences) / len(confidences) / 100 if confidences else 0.5

        return OcrResult(raw_text=raw_text, pages=len(images), confidence=avg_conf)

    except Exception as exc:
        logger.error("Tesseract OCR failed: %s", exc)
        return OcrResult(raw_text="", confidence=0.0)


def _textract_extract(file_bytes: bytes, content_type: str) -> OcrResult:
    try:
        import boto3

        client = boto3.client(
            "textract",
            region_name=settings.s3_region,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
        )
        response = client.detect_document_text(Document={"Bytes": file_bytes})
        blocks = response.get("Blocks", [])
        lines = [b["Text"] for b in blocks if b["BlockType"] == "LINE"]
        raw_text = "\n".join(lines)
        confidences = [b.get("Confidence", 0) for b in blocks if "Confidence" in b]
        avg_conf = sum(confidences) / len(confidences) / 100 if confidences else 0.5
        return OcrResult(raw_text=raw_text, confidence=avg_conf, blocks=blocks)

    except Exception as exc:
        logger.error("Textract OCR failed: %s", exc)
        return OcrResult(raw_text="", confidence=0.0)
