# DuCO-Agent
## Dual Coverage Optimization Agent | Insurance Coordination Dashboard

DuCO-Agent is an AI-assisted insurance coordination application that analyses medical documents, extracts patient and claim information, validates clinical details, coordinates dual insurance coverage, and generates insurance request letters.

The application provides a Streamlit dashboard for reviewing document extraction, insurance eligibility, coordination of benefits (COB), estimated payment allocation, and generated outputs.

> **Disclaimer:** This is an academic MVP. Insurance policies and insurer APIs are simulated, and COB calculations use simplified illustrative assumptions. Results are not actual insurer decisions, payment guarantees, or medical advice. Human verification is required before any real insurance submission.

---

## 1. Problem Statement

Patients covered by two employer-sponsored health insurance policies may need to coordinate benefits between a primary and secondary insurer.

Manually reviewing medical documents, identifying claim details, determining payer order, checking coverage, and preparing insurance letters can be time-consuming.

DuCO-Agent demonstrates an AI-assisted workflow to organise these tasks in one application.

## 2. Case Scenario

The demonstration uses a synthetic case involving a married couple in Mumbai:

- **Priya Sen:** Employee under Insurer1 and dependent under Insurer2. She has a completed physical therapy claim of ₹30,000.
- **Aarav Sen:** Employee under Insurer2 and dependent under Insurer1. He has a proposed ACL reconstruction and meniscectomy claim of ₹4,50,000.

The application uses four synthetic reference documents:

| Input document | Purpose |
|---|---|
| `priya_pt_invoice.png` | Physical therapy invoice |
| `aarav_mri_report.pdf` | MRI findings |
| `surgeon_estimate.jpg` | Proposed surgery and cost estimate |
| `user_query.txt` | User's case-related request |

These are synthetic demonstration inputs, not real patient records.

## 3. Key Features

### Multimodal document intake
- Accepts image, PDF, and text reference documents.
- Uses Gemini for document analysis and structured information extraction.
- Consolidates extracted information into Pydantic data models.
- Supports a predefined demo scenario when live processing is not selected.

### Clinical validation
- Checks extracted patient and claim information.
- Identifies missing or inconsistent clinical information.
- Distinguishes suggested or unverified codes from provided codes.
- Flags cases requiring human review.

### Mock insurance API
- Simulates member enrollment verification.
- Retrieves configured policy benefits.
- Checks service and CPT-code coverage.
- Checks configured preauthorization requirements.

### Coordination of Benefits
- Determines primary and secondary payer order from employee enrollment.
- Calculates illustrative primary and secondary payments.
- Estimates the patient's remaining payment.
- Checks whether allocated payments reconcile with the claim amount.

### Insurance letter generation
Generates four PDF letters:
- Aarav — Insurer2 preauthorization request.
- Aarav — Insurer1 COB request.
- Priya — Insurer1 physical therapy claim.
- Priya — Insurer2 COB request.

### Dashboard and reporting
- Streamlit-based application.
- Patient and claim summaries.
- Clinical validation, insurance verification, and COB reports.
- Insurance cost-flow visualisation.
- Audio case briefing and transcript.
- Generated PDF letter downloads.

## 4. System Architecture

The application follows a multi-agent workflow:

1. Document intake and extraction.
2. Clinical validation.
3. Insurance verification.
4. COB calculation.
5. Reflection and validation.
6. Human review when required.
7. Letter generation and dashboard reporting.

See [`docs/architecture/duco_architecture.md`](docs/architecture/duco_architecture.md) for the architecture diagram.

## 5. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| User interface | Streamlit |
| AI document processing | Google Gemini API |
| Structured data validation | Pydantic |
| Agent workflow | LangGraph |
| PDF extraction | PyMuPDF |
| PDF generation | ReportLab |
| Data visualisation | Plotly |
| Audio briefing | gTTS |
| Testing | pytest |
| Environment configuration | python-dotenv |

## 6. Project Structure

```text
duco-agent-ai-assessment/
│
├── agents/
│   ├── intake_agent.py
│   ├── workflow_agent.py
│   └── letter_agent.py
│
├── app/
│   └── main.py
│
├── core/
│   ├── schemas.py
│   ├── clinical_validator.py
│   └── cob_engine.py
│
├── integrations/
│   └── mock_insurance_api.py
│
├── data/
│   └── sample_inputs/
│
├── docs/
│   ├── architecture/
│   └── screenshots/
│
├── outputs/
│   ├── letters/
│   └── briefings/
│
├── tests/
│   └── test_workflow.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

Generated files and additional project modules may be present in the repository.

## 7. Setup and Installation

### Prerequisites

- Python 3.10 or later.
- Git.
- A Google Gemini API key for live document processing.

### Clone the repository

```bash
git clone <YOUR_PRIVATE_REPOSITORY_URL>
cd duco-agent-ai-assessment
```

### Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
pip install -r requirements.txt
```

## 8. Environment Configuration

Create a `.env` file in the project root.

```env
GEMINI_API_KEY=your_actual_api_key
MODEL_NAME=gemini-3.5-flash
```

Replace the placeholder with your own Gemini API key.

**Security:**
- Never commit `.env`.
- Never expose API keys in screenshots or documentation.
- Keep `.env` in `.gitignore`.
- Use `.env.example` as a template without real credentials.

## 9. Running the Application

Start the Streamlit application:

```powershell
python -m streamlit run app/main.py
```

Open the local URL displayed in the terminal, usually:

```text
http://localhost:8501
```

### Demo mode

Demo mode uses the predefined synthetic case data. It does not perform live extraction of the uploaded documents.

### Live document processing

Disable demo mode and upload the four reference documents.

The application uses the configured Gemini model to analyse the documents and construct structured patient and claim records.

Live processing requires:
- A valid Gemini API key.
- An available configured model.
- Network access and Gemini API availability.

## 10. Running Tests

Run the integration test suite:

```powershell
pytest -v
```

The tests cover:
- Demo intake construction.
- Expected claim amounts.
- Workflow execution.
- COB payment reconciliation.
- Insurance letter generation.

## 11. Illustrative Demonstration Results

The predefined demo scenario produces the following illustrative totals:

| Item | Amount |
|---|---:|
| Total claims | ₹4,80,000 |
| Primary insurer payment | ₹3,99,500 |
| Secondary insurer payment | ₹72,000 |
| Estimated patient payment | ₹8,500 |

The allocation reconciles:

**₹3,99,500 + ₹72,000 + ₹8,500 = ₹4,80,000**

These values are outputs of the configured mock policies and simplified COB formula. They must not be interpreted as real insurer-confirmed benefits.

## 12. Screenshots

Project screenshots are stored in `docs/screenshots/`.

| Screenshot | Description |
|---|---|
| `dashboard.png` | Main DuCO-Agent dashboard |
| `document_upload.png` | Uploaded reference documents |
| `workflow_results.png` | Agent workflow results |
| `cob_results.png` | COB payment allocation |
| `insurance_letters.png` | Generated insurance letters |

## 13. Limitations and Assumptions

- Insurance policies and insurer APIs are simulated.
- Coverage and preauthorization rules use configured demonstration data.
- COB calculations are simplified and do not reproduce every real-world insurer coordination rule.
- Previous deductible and out-of-pocket accumulation are not modelled.
- Secondary insurer payments are estimated using the configured illustrative lesser-of rule.
- AI-extracted diagnoses, procedure descriptions, and codes may be incomplete or inaccurate.
- Suggested and unverified codes require clinical verification.
- Gemini processing depends on external API availability.
- Generated letters are request drafts, not proof of approval or payment.

**Human review is required before using extracted information or generated letters for an actual insurance claim.**

## 14. Privacy and Security

The supplied reference documents are synthetic assessment data.

For any future real-world implementation:
- Apply appropriate access controls.
- Protect uploaded medical documents and generated reports.
- Avoid storing unnecessary patient information.
- Secure API credentials.
- Review applicable data protection and healthcare privacy requirements.

## 15. Project Status

DuCO-Agent is an academic MVP demonstrating multimodal document intake, structured extraction, clinical validation, simulated insurance coordination, COB calculations, PDF generation, audio briefing, and dashboard reporting.

It is intended as a demonstration and starting point for further development, not a production insurance adjudication system.
