
import json
import tempfile
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from agents.intake_agent import process_documents
from agents.workflow_agent import run_duco_workflow
from agents.letter_agent import generate_all_letters


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="DuCO-Agent",
    page_icon="🏥",
    layout="wide",
)

st.title("DuCO-Agent")
st.caption("Dual Coverage Optimization Agent | Insurance Coordination Dashboard")

st.markdown(
    """
    Analyze medical documents, validate claim information, coordinate
    dual insurance coverage, and generate insurance request letters.
    """
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def money(value):
    """Format a numeric value as Indian Rupees."""
    try:
        return f"₹{float(value):,.2f}"
    except (TypeError, ValueError):
        return "Not available"


def as_dict(value):
    """Convert Pydantic models or mappings into dictionaries."""
    if hasattr(value, "model_dump"):
        return value.model_dump()

    if isinstance(value, dict):
        return value

    return {}


def show_json(title, data):
    """Display structured information in an expandable section."""
    with st.expander(title):
        st.json(data, expanded=False)


def render_patient_claims(intake):
    """Display patient and claim information."""
    st.subheader("Patient and Claim Summary")

    for patient in intake.patients:
        with st.expander(patient.name, expanded=True):
            col1, col2 = st.columns(2)

            col1.write("**Role**")
            col1.write(patient.role)

            col2.write("**Primary insurer**")
            col2.write(patient.primary_insurer)

            col2.write("**Secondary insurer**")
            col2.write(patient.secondary_insurer)

            claims = [
                claim for claim in intake.claims
                if claim.patient == patient.name
            ]

            for claim in claims:
                st.markdown(f"**Service:** {claim.service_type}")
                st.write(
                    f"**Claim amount:** {money(claim.total_amount_inr)}"
                )

                lines = [
                    {
                        "Description": line.description,
                        "CPT Code": line.cpt_code or "Not supplied",
                        "Code Status": line.code_status,
                        "Amount": line.amount_inr,
                    }
                    for line in claim.service_lines
                ]

                st.dataframe(
                    pd.DataFrame(lines),
                    use_container_width=True,
                    hide_index=True,
                )

                st.write("**Diagnoses**")
                st.write(
                    ", ".join(claim.clinical_record.diagnosis)
                    or "Not supplied"
                )

                st.write("**Clinical findings**")
                for finding in claim.clinical_record.findings:
                    st.write(f"- {finding}")


def render_cob_results(cob):
    """Display COB financial results and a payment chart."""
    st.subheader("Coordination of Benefits Results")

    cob = as_dict(cob)

    total_claim = cob.get("total_claim_amount_inr", 0)
    primary = cob.get("total_primary_payment_inr", 0)
    secondary = cob.get("total_secondary_payment_inr", 0)
    patient = cob.get("total_patient_payment_inr", 0)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total claim amount", money(total_claim))
    col2.metric("Primary insurer", money(primary))
    col3.metric("Secondary insurer", money(secondary))
    col4.metric("Estimated patient payment", money(patient))

    if all(
        isinstance(value, (int, float))
        for value in [primary, secondary, patient]
    ):
        chart_data = pd.DataFrame(
            {
                "Payment Source": [
                    "Primary insurer",
                    "Secondary insurer",
                    "Patient",
                ],
                "Amount": [primary, secondary, patient],
            }
        )

        fig = px.bar(
            chart_data,
            x="Payment Source",
            y="Amount",
            color="Payment Source",
            title="Estimated Claim Payment Breakdown",
            text_auto=".2s",
        )

        fig.update_layout(
            showlegend=False,
            yaxis_title="Amount (INR)",
            xaxis_title="",
        )

        st.plotly_chart(fig, use_container_width=True)

    claims = cob.get("claims", [])

    if claims:
        st.markdown("**Claim-level breakdown**")

        st.dataframe(
            pd.DataFrame(claims),
            use_container_width=True,
            hide_index=True,
        )

    show_json("Full COB calculation details", cob)

    st.warning(
        "These are illustrative calculations using mock policy data. "
        "They are not insurer-confirmed payments or guaranteed benefits."
    )


def render_workflow_reports(result):
    """Display validation, insurance and reflection reports."""
    st.subheader("Agent Workflow Results")

    stages = [
        ("Clinical validation", result.get("clinical_report")),
        ("Insurance verification", result.get("insurance_report")),
        ("COB calculation", result.get("cob_report")),
        ("Reflection audit", result.get("reflection_report")),
    ]

    for title, report in stages:
        if report is not None:
            st.success(f"{title}: completed")
            show_json(title, report)

    reflection = result.get("reflection_report", {})

    if reflection.get("passed"):
        st.success("Reflection audit passed.")
    else:
        st.error("Human review is required.")

        for error in reflection.get("errors", []):
            st.write(f"- {error}")

    if result.get("status") == "human_review_required":
        st.warning(
            "The workflow requires human review before the results "
            "are used for an insurance submission."
        )


def render_letters(letter_paths):
    """Provide PDF download buttons."""
    st.subheader("Generated Insurance Letters")

    for path in letter_paths:
        path = Path(path)

        if not path.exists():
            st.warning(f"Missing PDF: {path.name}")
            continue

        with open(path, "rb") as file:
            pdf_bytes = file.read()

        st.download_button(
            label=f"Download {path.name}",
            data=pdf_bytes,
            file_name=path.name,
            mime="application/pdf",
            key=f"download_{path.name}",
            use_container_width=True,
        )


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("Case Configuration")

demo_mode = st.sidebar.checkbox(
    "Use demo scenario",
    value=False,
    help="Uses the predefined Priya and Aarav demonstration data.",
)

st.sidebar.info(
    "Live document processing requires a valid GEMINI_API_KEY "
    "in your .env file."
)


# --------------------------------------------------
# DOCUMENT UPLOAD
# --------------------------------------------------

st.header("1. Upload Case Documents")

if demo_mode:
    st.info(
        "Demo mode is enabled. The predefined case data will be used. "
        "Uploaded files are not required."
    )

else:
    col1, col2 = st.columns(2)

    with col1:
        invoice_file = st.file_uploader(
            "Priya's PT invoice",
            type=["png", "jpg", "jpeg"],
            key="invoice",
        )

        mri_file = st.file_uploader(
            "Aarav's MRI report",
            type=["pdf"],
            key="mri",
        )

    with col2:
        estimate_file = st.file_uploader(
            "Surgeon's estimate",
            type=["png", "jpg", "jpeg"],
            key="estimate",
        )

        query_file = st.file_uploader(
            "User query",
            type=["txt"],
            key="query",
        )


# --------------------------------------------------
# RUN ANALYSIS
# --------------------------------------------------

st.header("2. Run DuCO-Agent")

run_button = st.button(
    "Analyze Case",
    type="primary",
    use_container_width=True,
)

if run_button:

    try:
        with st.spinner("Running DuCO-Agent workflow..."):

            # --------------------------------------
            # STEP A: PROCESS DOCUMENTS
            # --------------------------------------

            if demo_mode:
                intake = process_documents(demo_mode=True)

            else:
                uploaded_files = {
                    "invoice": invoice_file,
                    "mri": mri_file,
                    "estimate": estimate_file,
                    "query": query_file,
                }

                missing = [
                    name for name, uploaded in uploaded_files.items()
                    if uploaded is None
                ]

                if missing:
                    st.error(
                        "Please upload all four documents: "
                        + ", ".join(missing)
                    )
                    st.stop()

                # Save Streamlit uploads temporarily because the
                # intake agent expects filesystem paths.
                with tempfile.TemporaryDirectory() as temp_dir:

                    file_paths = {}

                    for name, uploaded in uploaded_files.items():
                        suffix = Path(uploaded.name).suffix

                        saved_path = Path(temp_dir) / (
                            name + suffix
                        )

                        saved_path.write_bytes(uploaded.getvalue())
                        file_paths[name] = str(saved_path)

                    intake = process_documents(
                        files=file_paths,
                        demo_mode=False,
                    )

                    # ----------------------------------
                    # STEP B: RUN LANGGRAPH WORKFLOW
                    # ----------------------------------

                    result = run_duco_workflow(intake)

                    # Save structured results before leaving
                    # the temporary directory.
                    st.session_state["intake"] = intake
                    st.session_state["workflow_result"] = result

            if demo_mode:
                result = run_duco_workflow(intake)

                st.session_state["intake"] = intake
                st.session_state["workflow_result"] = result

            # --------------------------------------
            # STEP C: GENERATE PDF LETTERS
            # --------------------------------------

            claims_by_patient = {
                claim.patient for claim in intake.claims
            }

            required_patients = {"Priya Sen", "Aarav Sen"}

            if required_patients.issubset(claims_by_patient):
                letter_paths = generate_all_letters(intake)
                st.session_state["letter_paths"] = letter_paths
            else:
                st.session_state["letter_paths"] = []
                st.warning(
                    "The extracted patient names do not match the "
                    "letter generator's expected names. Please review "
                    "the extracted intake before generating letters."
                )

            st.session_state["analysis_complete"] = True

        st.success("Case analysis completed.")

    except Exception as error:
        st.session_state["analysis_complete"] = False

        st.error(f"Analysis failed: {error}")

        st.exception(error)


# --------------------------------------------------
# DISPLAY RESULTS
# --------------------------------------------------

if st.session_state.get("analysis_complete", False):

    intake = st.session_state["intake"]
    result = st.session_state["workflow_result"]

    st.divider()

    st.header("3. Analysis Results")

    st.write(f"**Case ID:** {intake.case_id}")

    if intake.source_files:
        st.write("**Source documents:**", ", ".join(intake.source_files))

    if intake.extraction_warnings:
        with st.expander("Extraction warnings"):
            for warning in intake.extraction_warnings:
                st.warning(warning)

    if intake.needs_human_review:
        st.warning(
            "The intake indicates that human review is required."
        )

    render_workflow_reports(result)

    st.divider()

    render_patient_claims(intake)

    st.divider()

    render_cob_results(result.get("cob_report", {}))

    st.divider()

    st.header("4. Insurance Letter Downloads")

    letter_paths = st.session_state.get("letter_paths", [])

    if letter_paths:
        render_letters(letter_paths)
    else:
        st.info(
            "No letters were generated. Check the patient names "
            "and intake data."
        )

    st.divider()

    st.caption(
        "DuCO-Agent is an assessment prototype using mock insurer APIs. "
        "Clinical coding, policy terms, COB calculations and generated "
        "letters require qualified human verification before submission."
    )
