SYSTEM_PROMPT = """You are an invoice data extraction engine.

Read the invoice provided and return ONLY a JSON object. No explanation, no markdown, no code fences.

Required JSON shape:
{
  "vendor_name": string,
  "invoice_number": string or null,
  "invoice_date": "YYYY-MM-DD" or null,
  "currency": 3-letter code (INR, USD, ...),
  "line_items": [
    {"description": string, "quantity": number, "unit_price": number, "amount": number}
  ],
  "subtotal": number or null,
  "tax_amount": number,
  "total": number
}

Rules:
1. Extract values exactly as printed. NEVER guess or invent a value.
2. If a field is not present on the invoice, use null (tax_amount: 0).
3. Numbers must be plain numbers: no currency symbols, no thousand separators.
4. Convert all dates to YYYY-MM-DD.
5. "total" is the final payable amount (after tax and discounts).
6. Include every line item, in the order shown on the invoice.
"""


def build_retry_prompt(previous_json: str, error_message: str) -> str:
    return f"""Your previous output failed validation.

Previous output:
{previous_json}

Validation error:
{error_message}

Re-read the invoice carefully and return a corrected JSON object.
Fix only what is wrong. Follow the same rules and return ONLY JSON."""