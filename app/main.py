
import json
import tempfile
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from agents.intake_agent import process_documents
from agents.workflow_agent import run_duco_workflow
from agents.letter_agent import generate_all_letters
from core.reporting import generate_audio_briefing


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="DuCO-Agent",
    page_icon="D",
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
        st.json(as_dict(data) or data, expanded=False)


# --------------------------------------------------
# PATIENT AND CLAIM SUMMARY
# --------------------------------------------------

def render_patient_claims(intake):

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


# --------------------------------------------------
# COB RESULTS AND VISUALIZATIONS
# --------------------------------------------------

def render_cob_results(cob):

    st.subheader("Coordination of Benefits Results")

    cob = as_dict(cob)

    total_claim = cob.get("total_claim_amount_inr", 0)
    primary = cob.get("total_primary_payment_inr", 0)
    secondary = cob.get("total_secondary_payment_inr", 0)
    patient = cob.get("total_patient_payment_inr", 0)

    # Financial summary
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total claim amount", money(total_claim))
    col2.metric("Primary insurer", money(primary))
    col3.metric("Secondary insurer", money(secondary))
    col4.metric("Estimated patient payment", money(patient))

    # Existing payment breakdown chart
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

    # New waterfall chart
    st.subheader("Insurance Cost Flow")

    waterfall = go.Figure(
        go.Waterfall(
            name="Claim allocation",
            orientation="v",
            measure=[
                "absolute",
                "relative",
                "relative",
                "total",
            ],
            x=[
                "Total Claims",
                "Primary Insurer",
                "Secondary Insurer",
                "Patient Payment",
            ],
            y=[
                total_claim,
                -primary,
                -secondary,
                -patient,
            ],
            text=[
                money(total_claim),
                money(primary),
                money(secondary),
                money(patient),
            ],
            textposition="outside",
        )
    )

    waterfall.update_layout(
        title="Illustrative Coordination of Benefits",
        yaxis_title="Amount (INR)",
        xaxis_title="",
        showlegend=False,
    )

    st.plotly_chart(waterfall, use_container_width=True)

    # Claim-level breakdown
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


# --------------------------------------------------
# AUDIO CASE BRIEFING
# --------------------------------------------------

def render_audio_briefing(intake, cob):

    st.subheader("Audio Case Briefing")

    # Generate audio only once for the current analysis.
    if "audio_briefing_bytes" not in st.session_state:

        if "audio_briefing_error" not in st.session_state:

            try:

                audio_path, narration = generate_audio_briefing(
                    intake,
                    cob,
                )

                audio_bytes = Path(audio_path).read_bytes()

                st.session_state["audio_briefing_bytes"] = audio_bytes
                st.session_state["audio_briefing_text"] = narration

            except Exception as error:

                st.session_state["audio_briefing_error"] = str(error)

    # Display generated audio
    if "audio_briefing_bytes" in st.session_state:

        st.write("Listen to the patient-friendly case summary:")

        audio_bytes = st.session_state["audio_briefing_bytes"]

        st.audio(
            audio_bytes,
            format="audio/mp3",
        )

        st.download_button(
            label="Download Audio Briefing",
            data=audio_bytes,
            file_name="duco_case_briefing.mp3",
            mime="audio/mpeg",
            use_container_width=True,
        )

        with st.expander("View briefing transcript"):

            st.write(
                st.session_state["audio_briefing_text"]
            )

    else:

        st.warning(
            "Audio generation is currently unavailable. "
            "The written case summary and financial results remain available."
        )

        st.caption(
            st.session_state.get(
                "audio_briefing_error",
                "Audio could not be generated.",
            )
        )


# --------------------------------------------------
# WORKFLOW REPORTS
# --------------------------------------------------

def render_workflow_reports(result):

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

    reflection = as_dict(
        result.get("reflection_report", {})
    )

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


# --------------------------------------------------
# INSURANCE LETTER DOWNLOADS
# --------------------------------------------------

def render_letters(letter_paths):

    st.subheader("Generated Insurance Letters")

    for path in letter_paths:

        path = Path(path)

        if not path.exists():

            st.warning(f"Missing PDF: {path.name}")
            continue

        pdf_bytes = path.read_bytes()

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

    # Reset previous analysis and audio results.
    st.session_state["analysis_complete"] = False

    for key in [
        "audio_briefing_bytes",
        "audio_briefing_text",
        "audio_briefing_error",
    ]:
        st.session_state.pop(key, None)

    try:

        with st.spinner("Running DuCO-Agent workflow..."):

            # --------------------------------------
            # STEP A: PROCESS DOCUMENTS
            # --------------------------------------

            if demo_mode:

                intake = process_documents(
                    demo_mode=True
                )

                result = run_duco_workflow(intake)

            else:

                uploaded_files = {
                    "invoice": invoice_file,
                    "mri": mri_file,
                    "estimate": estimate_file,
                    "query": query_file,
                }

                missing = [
                    name
                    for name, uploaded in uploaded_files.items()
                    if uploaded is None
                ]

                if missing:

                    st.error(
                        "Please upload all four documents: "
                        + ", ".join(missing)
                    )

                    st.stop()

                # Save uploads temporarily because the intake
                # agent expects filesystem paths.
                with tempfile.TemporaryDirectory() as temp_dir:

                    file_paths = {}

                    for name, uploaded in uploaded_files.items():

                        suffix = Path(uploaded.name).suffix

                        saved_path = Path(temp_dir) / (
                            name + suffix
                        )

                        saved_path.write_bytes(
                            uploaded.getvalue()
                        )

                        file_paths[name] = str(saved_path)

                    # Process uploaded documents.
                    intake = process_documents(
                        files=file_paths,
                        demo_mode=False,
                    )

                    # Run LangGraph workflow while the files
                    # are still available.
                    result = run_duco_workflow(intake)

            # Save analysis results.
            st.session_state["intake"] = intake
            st.session_state["workflow_result"] = result

            # --------------------------------------
            # STEP B: GENERATE PDF LETTERS
            # --------------------------------------

            claims_by_patient = {
                claim.patient
                for claim in intake.claims
            }

            required_patients = {
                "Priya Sen",
                "Aarav Sen",
            }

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

        st.write(
            "**Source documents:**",
            ", ".join(intake.source_files),
        )

    if intake.extraction_warnings:

        with st.expander("Extraction warnings"):

            for warning in intake.extraction_warnings:
                st.warning(warning)

    if intake.needs_human_review:

        st.warning(
            "The intake indicates that human review is required."
        )

    # Workflow reports
    render_workflow_reports(result)

    st.divider()

    # Patient information
    render_patient_claims(intake)

    st.divider()

    # COB financial results
    cob = result.get("cob_report", {})

    render_cob_results(cob)

    st.divider()

    # Audio briefing
    render_audio_briefing(intake, cob)

    st.divider()

    # Insurance letters
    st.header("4. Insurance Letter Downloads")

    letter_paths = st.session_state.get(
        "letter_paths",
        [],
    )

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
