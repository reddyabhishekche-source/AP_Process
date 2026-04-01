"""
AI client for invoice field extraction and GL code suggestion.
Wraps Anthropic Claude (default) or OpenAI.
"""

import json
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

EXTRACTION_PROMPT = """You are an expert AP invoice parser. Extract structured data from the following invoice text.

Return ONLY a valid JSON object with this exact structure:
{
  "invoice_number": "string or null",
  "invoice_date": "YYYY-MM-DD or null",
  "due_date": "YYYY-MM-DD or null",
  "vendor_name": "string or null",
  "vendor_tax_id": "string or null",
  "currency": "3-letter code or USD",
  "subtotal": number or null,
  "tax_amount": number or null,
  "total_amount": number or null,
  "po_reference": "string or null",
  "confidence": 0.0-1.0,
  "line_items": [
    {
      "line_number": integer or null,
      "description": "string or null",
      "quantity": number or null,
      "unit_price": number or null,
      "amount": number or null,
      "tax_code": "string or null"
    }
  ]
}

Invoice text:
{text}"""

GL_SUGGESTION_PROMPT = """You are an AP accounting expert. Suggest GL codes for the following invoice line items.

Available GL codes:
{gl_codes}

Line items:
{line_items}

Return ONLY a valid JSON array with one object per line item:
[
  {{"line_index": 0, "suggested_gl_code": "code", "confidence": 0.0-1.0, "reasoning": "brief"}}
]"""


def extract_invoice_fields(raw_text: str) -> dict:
    """Call AI to extract structured invoice data from OCR text."""
    if not raw_text.strip():
        return {"confidence": 0.0}

    prompt = EXTRACTION_PROMPT.format(text=raw_text[:8000])  # truncate to avoid token limits

    try:
        if settings.ai_provider == "anthropic":
            return _call_anthropic(prompt)
        return _call_openai(prompt)
    except Exception as exc:
        logger.error("AI extraction failed: %s", exc)
        return {"confidence": 0.0, "error": str(exc)}


def suggest_gl_codes(line_items: list[dict], gl_codes: list[dict]) -> list[dict]:
    """Suggest GL codes for invoice line items."""
    if not line_items or not gl_codes:
        return []

    gl_summary = "\n".join(f"{g['code']}: {g['description']}" for g in gl_codes[:50])
    items_text = "\n".join(
        f"{i}: {item.get('description', 'N/A')} — amount: {item.get('amount')}"
        for i, item in enumerate(line_items)
    )
    prompt = GL_SUGGESTION_PROMPT.format(gl_codes=gl_summary, line_items=items_text)

    try:
        if settings.ai_provider == "anthropic":
            result = _call_anthropic(prompt)
        else:
            result = _call_openai(prompt)
        return result if isinstance(result, list) else []
    except Exception as exc:
        logger.error("GL suggestion failed: %s", exc)
        return []


def _call_anthropic(prompt: str) -> dict | list:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )
    text = message.content[0].text.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text)


def _call_openai(prompt: str) -> dict | list:
    import openai

    client = openai.OpenAI(api_key=settings.openai_api_key)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)
