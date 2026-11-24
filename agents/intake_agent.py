
import os
import json
from pathlib import Path

import fitz
from dotenv import load_dotenv
from google import genai
from google.genai import types

from core.schemas import (
    IntakeResult,
    PatientRecord,
    ClaimRecord,
    ClinicalRecord,
    ServiceLine,
)

load_dotenv()


def read_pdf(path):
    """Extract text from a PDF document."""
    text = ""

    with fitz.open(path) as pdf:
        for page in pdf:
            text += page.get_text() + "\n"

    return text


def read_text(path):
    """Read a text file."""
    return Path(path).read_text(encoding="utf-8")


def analyze_image(path, client):
    """Use Gemini Vision to interpret scanned documents."""

    prompt = """
    Analyze this medical insurance billing document.

    Extract:
    - Patient name
    - Dates of service
    - Medical service descriptions
    - CPT codes, if explicitly present
    - Total amount in INR
    - Handwritten notes

    Do not invent missing codes.
    Mark inferred codes as suggestions.
    Return structured JSON.
    """

    image_bytes = Path(path).read_bytes()

    response = client.models.generate_content(
        model=os.getenv("MODEL_NAME", "gemini-2.5-flash"),
        contents=[
            prompt,
            types.Part.from_bytes(
                data=image_bytes,
                mime_type="image/jpeg"
                if path.lower().endswith((".jpg", ".jpeg"))
                else "image/png"
            ),
        ],
    )

    return response.text


def analyze_text(text, client, document_type):
    """Convert extracted document text into structured information."""

    prompt = f"""
    Analyze the following {document_type} for a medical insurance
    coordination system.

    Extract relevant facts accurately.
    Do not invent missing information.
    Distinguish confirmed findings from suggestions.

    Return valid JSON only.

    DOCUMENT:
    {text}
    """

    response = client.models.generate_content(
        model=os.getenv("MODEL_NAME", "gemini-2.5-flash"),
        contents=prompt,
    )

    return response.text


def build_demo_intake():
    """Fallback scenario for demonstration and testing."""

    return IntakeResult(
        case_id="DUCO-MUM-001",
        patients=[
            PatientRecord(
                name="Priya Sen",
                role="Primary policyholder under Plan A",
                primary_insurer="Insurer1",
                secondary_insurer="Insurer2",
            ),
            PatientRecord(
                name="Aarav Sen",
                role="Primary policyholder under Plan B",
                primary_insurer="Insurer2",
                secondary_insurer="Insurer1",
            ),
        ],
        claims=[
            ClaimRecord(
                patient="Priya Sen",
                service_type="Physical Therapy",
                total_amount_inr=30000,
                service_lines=[
                    ServiceLine(
                        description="Physical Therapy Evaluation",
                        cpt_code="97161",
                        amount_inr=0,
                        code_status="suggested",
                        confidence=0.85,
                    ),
                    ServiceLine(
                        description="Therapeutic Exercise",
                        cpt_code="97110",
                        amount_inr=0,
                        code_status="suggested",
                        confidence=0.85,
                    ),
                ],
                clinical_record=ClinicalRecord(
                    diagnosis=["Chronic back pain"],
                    findings=["Completed physical therapy sessions"],
                    icd10_suggestions=["M54.9"],
                ),
            ),
            ClaimRecord(
                patient="Aarav Sen",
                service_type="ACL Reconstruction Surgery",
                total_amount_inr=450000,
                service_lines=[
                    ServiceLine(
                        description="Arthroscopically aided ACL reconstruction",
                        cpt_code="29888",
                        amount_inr=350000,
                        code_status="provided",
                        confidence=1.0,
                    ),
                    ServiceLine(
                        description="Arthroscopy with meniscectomy",
                        cpt_code="29881",
                        amount_inr=100000,
                        code_status="provided",
                        confidence=1.0,
                    ),
                ],
                clinical_record=ClinicalRecord(
                    diagnosis=[
                        "Complete anterior cruciate ligament tear",
                        "Medial meniscus tear",
                    ],
                    findings=[
                        "MRI confirms complete ACL tear",
                        "MRI confirms medial meniscus tear",
                    ],
                    icd10_suggestions=["S83.512A", "S83.242A"],
                ),
            ),
        ],
        source_files=[
            "priya_pt_invoice.png",
            "aarav_mri_report.pdf",
            "surgeon_estimate.jpg",
            "user_query.txt",
        ],
        extraction_warnings=[
            "Demo scenario data used.",
            "PT CPT codes are suggestions, not verified billing codes.",
            "ICD-10 suggestions require clinical confirmation.",
            "Actual insurance benefits have not yet been verified.",
        ],
        needs_human_review=True,
    )


def process_documents(files=None, demo_mode=False):
    """
    Process uploaded files.
    Expected keys:
    invoice, mri, estimate, query
    """

    if demo_mode:
        return build_demo_intake()

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError(
            "Gemini API key missing. Configure .env or enable demo mode."
        )

    if not files:
        raise ValueError("No input documents provided.")

    client = genai.Client(api_key=api_key)

    extracted = {}

    for document_type, path in files.items():
        if not path:
            continue

        path = str(path)
        suffix = Path(path).suffix.lower()

        if suffix == ".pdf":
            raw_text = read_pdf(path)
            extracted[document_type] = analyze_text(
                raw_text, client, document_type
            )

        elif suffix in [".png", ".jpg", ".jpeg"]:
            extracted[document_type] = analyze_image(path, client)

        elif suffix == ".txt":
            raw_text = read_text(path)
            extracted[document_type] = analyze_text(
                raw_text, client, document_type
            )

        else:
            raise ValueError(f"Unsupported file: {path}")

    prompt = f"""
    You are the intake processor for DuCO-Agent.

    Consolidate these document extractions into one JSON object.

    Required schema:
    {{
      "case_id": "DUCO-MUM-001",
      "patients": [
        {{
          "name": "string",
          "role": "string",
          "primary_insurer": "string",
          "secondary_insurer": "string"
        }}
      ],
      "claims": [
        {{
          "patient": "string",
          "service_type": "string",
          "total_amount_inr": 0,
          "service_lines": [
            {{
              "description": "string",
              "cpt_code": "string or null",
              "amount_inr": 0,
              "code_status": "provided or suggested or unverified",
              "confidence": 0.0
            }}
          ],
          "clinical_record": {{
            "diagnosis": [],
            "findings": [],
            "icd10_suggestions": [],
            "requires_clinical_review": true
          }}
        }}
      ],
      "source_files": [],
      "extraction_warnings": [],
      "needs_human_review": true
    }}

    Never invent insurance benefits or missing financial information.
    Include only facts supported by the documents.
    Extraction results:
    {json.dumps(extracted, ensure_ascii=False)}
    """

    response = client.models.generate_content(
        model=os.getenv("MODEL_NAME", "gemini-2.5-flash"),
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        ),
    )

    data = json.loads(response.text)
    return IntakeResult.model_validate(data)
