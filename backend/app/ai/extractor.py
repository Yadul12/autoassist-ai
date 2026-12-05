"""Document OCR & Structured Field Extraction Pipeline + Synthetic Vehicle PDF Generator.

Supports:
- Real text extraction from PDFs via `pypdf`
- Plain-text files
- Image uploads (PNG/JPG/WEBP) via Gemini Vision (if GEMINI_API_KEY configured) or
  embedded OCR metadata / structured fallback parsing
- Regex & structured field parser extracting policy/cert numbers, registration numbers,
  insurers/testing centers, issue & expiry dates, IDV/coverage, and emission metrics
- Realistic synthetic vehicle PDF generator (clearly watermarked as SYNTHETIC DEMO DOCUMENT)
"""

from datetime import date, datetime, timedelta
import io
import json
from pathlib import Path
import re
from typing import Any

from PIL import Image, ImageDraw
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.config import get_settings


DATE_PATTERNS = [
    (r"\b(\d{4}-\d{2}-\d{2})\b", "%Y-%m-%d"),
    (r"\b(\d{2}/\d{2}/\d{4})\b", "%d/%m/%Y"),
    (r"\b(\d{2}-\d{2}-\d{4})\b", "%d-%m-%Y"),
    (r"\b(\d{2}\s+[A-Za-z]{3}\s+\d{4})\b", "%d %b %Y"),
]


def _parse_date_str(text: str) -> date | None:
    cleaned = text.strip()
    for _, fmt in DATE_PATTERNS:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def _extract_labeled_date(raw_text: str, labels: tuple[str, ...]) -> date | None:
    for label in labels:
        pattern = rf"{label}\s*[:\-]?\s*([0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}|[0-9]{{2}}[/\-][0-9]{{2}}[/\-][0-9]{{4}}|[0-9]{{2}}\s+[A-Za-z]{{3}}\s+[0-9]{{4}})"
        m = re.search(pattern, raw_text, flags=re.IGNORECASE)
        if m:
            parsed = _parse_date_str(m.group(1))
            if parsed:
                return parsed
    return None


def _detect_doc_type(text: str, filename: str, hint: str | None = None) -> str:
    if hint and hint in {"insurance", "puc", "rc", "service_invoice", "warranty", "driving_license"}:
        return hint
    combined = f"{filename} {text}".lower()
    if any(k in combined for k in ("puc", "pollution under control", "emission", "co %", "hydrocarbon")):
        return "puc"
    if any(k in combined for k in ("insurance", "policy no", "idv", "comprehensive", "third party", "zero dep")):
        return "insurance"
    if any(k in combined for k in ("registration certificate", "chassis", "hypothecation", "rto", "rc book")):
        return "rc"
    if any(k in combined for k in ("service invoice", "tax invoice", "workshop", "odometer", "oil filter")):
        return "service_invoice"
    if "warranty" in combined:
        return "warranty"
    if "driving" in combined or "licence" in combined or "license" in combined:
        return "driving_license"
    return "insurance"


def _extract_text_from_pdf(content: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(content))
        parts = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
        return "\n".join(parts).strip()
    except Exception:
        return ""


def _extract_text_from_image(content: bytes, mime_type: str, filename: str) -> tuple[str, str]:
    settings = get_settings()
    # 1. Try Gemini multimodal OCR if live API key is set
    if settings.gemini_api_key.strip():
        try:
            import base64
            from google import genai

            client = genai.Client(api_key=settings.gemini_api_key.strip())
            b64 = base64.b64encode(content).decode("ascii")
            interaction = client.interactions.create(
                model=settings.gemini_model,
                input=[
                    {
                        "type": "text",
                        "text": (
                            "Perform exact OCR transcription of this automotive document image. "
                            "Preserve labels like Policy Number, Registration Number, Provider, Issue Date, "
                            "Expiry Date, IDV/Coverage, and Emission readings."
                        ),
                    },
                    {"type": "image", "data": b64, "mime_type": mime_type},
                ],
            )
            if interaction.output_text:
                return interaction.output_text.strip(), f"gemini_vision_ocr:{settings.gemini_model}"
        except Exception:
            pass

    # 2. Check PNG embedded text metadata (e.g. AutoAssist generated sample images)
    try:
        with Image.open(io.BytesIO(content)) as img:
            w, h = img.size
            meta_text = img.info.get("ocr_text") or img.info.get("Description") or ""
            if meta_text:
                return str(meta_text).strip(), "pillow_embedded_ocr_demo"
            # Graceful fallback for arbitrary user photos without Tesseract/API key
            return (
                f"[Image OCR Fallback — {filename} ({w}x{h}px)]\n"
                "No live Vision API key or local Tesseract binary detected. "
                "Please review and complete extracted fields below or configure GEMINI_API_KEY for Vision OCR."
            ), "image_fallback_needs_review"
    except Exception:
        return f"[Unreadable image: {filename}]", "image_fallback_needs_review"


def parse_structured_fields(
    raw_text: str,
    filename: str,
    doc_type_hint: str | None = None,
) -> dict[str, Any]:
    doc_type = _detect_doc_type(raw_text, filename, doc_type_hint)

    # Policy / Certificate / Invoice / RC number
    num_match = re.search(
        r"(?:Policy\s*(?:No|Number)|Certificate\s*(?:No|Number)|PUC\s*(?:No|Code)|Invoice\s*(?:No|Number)|RC\s*Number|Document\s*ID)\s*[:#\-]?\s*([A-Z0-9][A-Z0-9/\-]{4,30})",
        raw_text,
        flags=re.IGNORECASE,
    )
    policy_or_cert_number = num_match.group(1).strip() if num_match else ""

    # Registration Number (e.g., KA 01 MJ 4821 or MH02AB1234)
    reg_match = re.search(
        r"(?:Reg(?:istration)?\s*(?:No|Number)|Vehicle\s*No)\s*[:\-]?\s*([A-Z]{2}\s*[0-9]{1,2}\s*[A-Z]{1,3}\s*[0-9]{3,4})",
        raw_text,
        flags=re.IGNORECASE,
    )
    if not reg_match:
        reg_match = re.search(r"\b([A-Z]{2}\s?[0-9]{2}\s?[A-Z]{1,2}\s?[0-9]{4})\b", raw_text)
    registration_number = reg_match.group(1).strip() if reg_match else ""

    # Provider / Insurer / Center / Workshop
    prov_match = re.search(
        r"(?:Insurer|Provider|Issued\s*By|Testing\s*Center|Workshop|Authority)\s*[:\-]\s*([^\n\r]{3,90})",
        raw_text,
        flags=re.IGNORECASE,
    )
    provider_name = prov_match.group(1).strip() if prov_match else ""

    # Dates
    issue_date = _extract_labeled_date(
        raw_text,
        ("Issue Date", "Issued On", "Valid From", "Policy Start", "Test Date", "Service Date", "Registration Date"),
    )
    expiry_date = _extract_labeled_date(
        raw_text,
        ("Expiry Date", "Valid Upto", "Valid Until", "Valid Till", "Policy End", "Expires On", "Next Due Date"),
    )

    # Coverage / IDV / Amount
    cov_match = re.search(
        r"(?:IDV|Insured\s*Declared\s*Value|Coverage|Total\s*Amount|Sum\s*Insured)\s*[:\-]?\s*((?:INR|Rs\.?|₹)?\s*[0-9,]+(?:\.[0-9]{1,2})?)",
        raw_text,
        flags=re.IGNORECASE,
    )
    coverage_amount = cov_match.group(1).strip() if cov_match else ""

    # Extra domain fields
    extra: dict[str, Any] = {}
    if registration_number:
        extra["registration_number"] = registration_number

    ncb_match = re.search(r"(?:NCB|No\s*Claim\s*Bonus)\s*[:\-]?\s*([0-9]{1,2}%)", raw_text, flags=re.IGNORECASE)
    if ncb_match:
        extra["ncb_discount"] = ncb_match.group(1)

    addon_match = re.search(r"(?:Add[\-\s]?ons|Riders)\s*[:\-]\s*([^\n\r]{3,140})", raw_text, flags=re.IGNORECASE)
    if addon_match:
        extra["add_ons"] = addon_match.group(1).strip()

    co_match = re.search(r"CO\s*(?:Level|Reading)?\s*[:\-]?\s*([0-9.]+\s*%)", raw_text, flags=re.IGNORECASE)
    if co_match:
        extra["co_emission_pct"] = co_match.group(1)

    hc_match = re.search(r"HC\s*(?:Level|Reading)?\s*[:\-]?\s*([0-9.]+\s*ppm)", raw_text, flags=re.IGNORECASE)
    if hc_match:
        extra["hc_emission_ppm"] = hc_match.group(1)

    odo_match = re.search(r"Odometer\s*[:\-]?\s*([0-9,]+\s*km)", raw_text, flags=re.IGNORECASE)
    if odo_match:
        extra["odometer_reading"] = odo_match.group(1)

    # Confidence estimation based on extracted field richness
    hits = sum(
        1
        for v in (policy_or_cert_number, registration_number, provider_name, issue_date, expiry_date, coverage_amount)
        if v
    )
    if "[Image OCR Fallback" in raw_text or not raw_text.strip():
        confidence = 0.42
    else:
        confidence = round(min(0.98, 0.58 + hits * 0.07), 2)

    title_map = {
        "insurance": "Motor Insurance Policy",
        "puc": "PUC Emission Certificate",
        "rc": "Registration Certificate (RC)",
        "service_invoice": "Periodic Service Invoice",
        "warranty": "Extended Warranty Certificate",
        "driving_license": "Driving License Copy",
    }
    title = title_map.get(doc_type, "Vehicle Document")
    if provider_name:
        clean_prov = re.sub(r"\s*\(Synthetic Demo\)\s*", "", provider_name, flags=re.IGNORECASE).strip()
        title = f"{title} — {clean_prov[:60]}"

    return {
        "doc_type": doc_type,
        "title": title,
        "policy_or_cert_number": policy_or_cert_number,
        "provider_name": provider_name,
        "issue_date": issue_date,
        "expiry_date": expiry_date,
        "coverage_amount": coverage_amount,
        "extracted_fields": extra,
        "ocr_confidence": confidence,
    }


def extract_document_payload(
    content: bytes,
    filename: str,
    mime_type: str,
    doc_type_hint: str | None = None,
) -> dict[str, Any]:
    engine = "pypdf_ocr_extractor"
    if mime_type == "application/pdf":
        raw_text = _extract_text_from_pdf(content)
        engine = "pypdf_structured_ocr"
    elif mime_type == "text/plain":
        raw_text = content.decode("utf-8", errors="ignore").strip()
        engine = "plain_text_structured_parser"
    else:
        raw_text, engine = _extract_text_from_image(content, mime_type, filename)

    parsed = parse_structured_fields(raw_text, filename, doc_type_hint)
    parsed["raw_ocr_text"] = raw_text
    parsed["extraction_engine"] = engine
    return parsed


def generate_synthetic_vehicle_pdf(
    doc_type: str,
    vehicle_reg: str,
    vehicle_name: str,
    owner_name: str,
    issue_dt: date | None = None,
    expiry_dt: date | None = None,
) -> tuple[bytes, str]:
    """Generate a realistic, watermarked synthetic vehicle PDF for immediate OCR testing."""
    today = date.today()
    if doc_type == "insurance":
        issue_dt = issue_dt or (today - timedelta(days=345))
        expiry_dt = expiry_dt or (today + timedelta(days=20))
        lines = [
            ("SYNTHETIC MOTOR INSURANCE POLICY SCHEDULE", True),
            ("Document Type: Comprehensive Private Car Package Policy", False),
            (f"Policy Number: AA-INS-{today.year}-{abs(hash(vehicle_reg)) % 900000 + 100000}", False),
            ("Insurer: Horizon Shield General Insurance (Synthetic Demo)", False),
            (f"Policyholder: {owner_name}", False),
            (f"Vehicle: {vehicle_name}", False),
            (f"Registration Number: {vehicle_reg}", False),
            (f"Policy Start: {issue_dt.isoformat()}", False),
            (f"Expiry Date: {expiry_dt.isoformat()}", False),
            ("IDV: INR 9,45,000", False),
            ("NCB: 35%", False),
            ("Add-ons: Zero Depreciation, Engine Protect, Consumables, 24x7 RSA", False),
            ("Note: SYNTHETIC DEMO DOCUMENT — Not an official insurer policy.", False),
        ]
        fname = f"synthetic_insurance_{vehicle_reg.replace(' ', '_')}.pdf"
    elif doc_type == "puc":
        issue_dt = issue_dt or (today - timedelta(days=356))
        expiry_dt = expiry_dt or (today + timedelta(days=9))
        lines = [
            ("SYNTHETIC POLLUTION UNDER CONTROL (PUC) CERTIFICATE", True),
            (f"PUC Number: PUC-KA-{today.year}-{abs(hash(vehicle_reg)) % 89999 + 10000}", False),
            ("Testing Center: GreenDrive Authorized Emission Center (Synthetic Demo)", False),
            (f"Vehicle: {vehicle_name}", False),
            (f"Registration Number: {vehicle_reg}", False),
            ("Emission Norm: BS-VI Petrol / Pass", False),
            (f"Test Date: {issue_dt.isoformat()}", False),
            (f"Valid Upto: {expiry_dt.isoformat()}", False),
            ("CO Level: 0.04%", False),
            ("HC Level: 18 ppm", False),
            ("Note: SYNTHETIC DEMO DOCUMENT — Not issued by Vahan/Parivahan.", False),
        ]
        fname = f"synthetic_puc_{vehicle_reg.replace(' ', '_')}.pdf"
    elif doc_type == "rc":
        issue_dt = issue_dt or date(2022, 6, 15)
        expiry_dt = expiry_dt or date(2037, 6, 14)
        lines = [
            ("SYNTHETIC REGISTRATION CERTIFICATE (RC) EXTRACT", True),
            (f"RC Number: RC-{vehicle_reg.replace(' ', '')}", False),
            ("Authority: Bengaluru Central RTO (Synthetic Demo)", False),
            (f"Registered Owner: {owner_name}", False),
            (f"Vehicle: {vehicle_name}", False),
            (f"Registration Number: {vehicle_reg}", False),
            (f"Registration Date: {issue_dt.isoformat()}", False),
            (f"Valid Upto: {expiry_dt.isoformat()}", False),
            ("Hypothecation: None (Cleared)", False),
            ("Note: SYNTHETIC DEMO DOCUMENT — Not linked to government databases.", False),
        ]
        fname = f"synthetic_rc_{vehicle_reg.replace(' ', '_')}.pdf"
    else:
        issue_dt = issue_dt or (today - timedelta(days=45))
        expiry_dt = expiry_dt or (today + timedelta(days=140))
        lines = [
            ("SYNTHETIC AUTHORIZED SERVICE TAX INVOICE", True),
            (f"Invoice Number: SRV-{today.year}-{abs(hash(vehicle_reg)) % 8999 + 1000}", False),
            ("Workshop: PrimeTech Authorized Mobility Center (Synthetic Demo)", False),
            (f"Customer: {owner_name}", False),
            (f"Vehicle: {vehicle_name}", False),
            (f"Registration Number: {vehicle_reg}", False),
            (f"Service Date: {issue_dt.isoformat()}", False),
            (f"Next Due Date: {expiry_dt.isoformat()}", False),
            ("Odometer: 28,450 km", False),
            ("Total Amount: INR 8,640", False),
            ("Work Performed: Synthetic 5W-30 Engine Oil, Oil Filter, AC Cabin Filter, Wheel Alignment & Balancing", False),
            ("Note: SYNTHETIC DEMO DOCUMENT generated for AutoAssist OCR showcase.", False),
        ]
        fname = f"synthetic_service_invoice_{vehicle_reg.replace(' ', '_')}.pdf"

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # Clean header band
    c.setFillColor(colors.HexColor("#0F172A"))
    c.rect(0, height - 92, width, 92, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(48, height - 48, "AutoAssist AI — Synthetic Vehicle Document")
    c.setFont("Helvetica", 10)
    c.setFillColor(colors.HexColor("#94A3B8"))
    c.drawString(48, height - 68, "FOR DEMO & OCR EXTRACTION TESTING ONLY • NOT A GOVERNMENT OR INSURER RECORD")

    # Body fields
    y = height - 135
    for text, is_heading in lines:
        if is_heading:
            c.setFillColor(colors.HexColor("#0284C7"))
            c.setFont("Helvetica-Bold", 13)
            c.drawString(48, y, text)
            y -= 26
        else:
            c.setFillColor(colors.HexColor("#1E293B"))
            c.setFont("Helvetica", 11)
            c.drawString(48, y, text)
            y -= 22

    # Subtle diagonal watermark
    c.saveState()
    c.translate(width / 2, height / 2 - 40)
    c.rotate(32)
    c.setFillColor(colors.Color(0.85, 0.25, 0.25, alpha=0.12))
    c.setFont("Helvetica-Bold", 44)
    c.drawCentredString(0, 0, "SYNTHETIC DEMO")
    c.restoreState()

    c.showPage()
    c.save()
    return buf.getvalue(), fname
