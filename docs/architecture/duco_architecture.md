
# DuCO-Agent — System Architecture

```mermaid
flowchart TD
    A[Medical Reference Documents] --> B[Multimodal Intake Agent]

    B --> C[Structured Patient and Claim Data]

    C --> D[Clinical Validation Agent]

    D --> E[Insurance Verification Agent]

    E --> F[Mock Insurance API]

    F --> G[Coordination of Benefits Engine]

    G --> H[Reflection and Validation Agent]

    H -->|Valid| I[COB Results]
    H -->|Correction Required| G
    H -->|Human Review| J[Human Review Required]

    I --> K[Insurance Letter Generator]
    I --> L[Cost Visualisation]
    I --> M[Audio Briefing]

    K --> N[Streamlit Dashboard]
    L --> N
    M --> N
    J --> N
```

## Main Components

| Component | Responsibility |
|---|---|
| Intake Agent | Reads uploaded PDFs, images, and text using Gemini |
| Clinical Validator | Checks extracted clinical and claim information |
| Insurance API | Simulates enrollment, coverage, and preauthorization |
| COB Engine | Determines payer order and calculates illustrative payments |
| Workflow Agent | Coordinates the agents using LangGraph |
| Letter Agent | Generates insurance request PDFs |
| Reporting Module | Produces the audio case briefing |
| Streamlit App | Displays uploads, results, charts, and generated outputs |

## Data Flow

1. User uploads medical reference documents.
2. Intake Agent extracts structured patient and claim information.
3. Clinical Validator checks the extracted information.
4. Insurance verification retrieves mock policy and enrollment details.
5. COB Engine calculates illustrative payment allocation.
6. Reflection Agent checks workflow results and flags issues.
7. Letter Agent generates insurance request letters.
8. Streamlit displays the results, visualisation, and audio briefing.
