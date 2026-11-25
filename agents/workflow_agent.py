
from typing import TypedDict, Optional

from langgraph.graph import StateGraph, START, END

from agents.intake_agent import build_demo_intake
from core.schemas import IntakeResult
from core.clinical_validator import validate_intake
from core.cob_engine import (
    determine_payer_order,
    process_all_claims,
)
from integrations.mock_insurance_api import (
    get_member_benefits,
    check_service_coverage,
    check_preauthorization,
)


# --------------------------------------------------
# SHARED AGENT STATE
# --------------------------------------------------

class DuCOState(TypedDict, total=False):
    intake: IntakeResult
    clinical_report: dict
    insurance_report: dict
    cob_report: dict
    reflection_report: dict
    retry_count: int
    max_retries: int
    errors: list
    status: str


# --------------------------------------------------
# AGENT 1: INTAKE
# --------------------------------------------------

def intake_node(state: DuCOState):
    """Load the structured patient information."""

    intake = state.get("intake")

    if intake is None:
        intake = build_demo_intake()

    print("\n[INTAKE AGENT] Patient information loaded.")

    return {
        "intake": intake,
        "errors": [],
    }


# --------------------------------------------------
# AGENT 2: CLINICAL VALIDATION
# --------------------------------------------------

def clinical_node(state: DuCOState):
    """Validate medical and billing information."""

    print("\n[CLINICAL AGENT] Validating claims...")

    report = validate_intake(state["intake"])

    return {
        "clinical_report": report,
    }


# --------------------------------------------------
# AGENT 3: INSURANCE TOOL AGENT
# --------------------------------------------------

def insurance_node(state: DuCOState):
    """Call insurance tools for both plans."""

    print("\n[INSURANCE AGENT] Calling insurer APIs...")

    report = []

    for claim in state["intake"].claims:

        patient = claim.patient

        payer_order = determine_payer_order(patient)

        primary = payer_order["primary"]
        secondary = payer_order["secondary"]

        primary_member = get_member_benefits(
            patient, primary
        )

        secondary_member = get_member_benefits(
            patient, secondary
        )

        primary_coverage = check_service_coverage(
            primary, claim.service_type
        )

        secondary_coverage = check_service_coverage(
            secondary, claim.service_type
        )

        codes = [
            line.cpt_code
            for line in claim.service_lines
            if line.cpt_code
        ]

        primary_auth = check_preauthorization(
            primary, codes
        )

        secondary_auth = check_preauthorization(
            secondary, codes
        )

        report.append({
            "patient": patient,
            "payer_order": payer_order,
            "primary_member": primary_member,
            "secondary_member": secondary_member,
            "primary_coverage": primary_coverage,
            "secondary_coverage": secondary_coverage,
            "primary_preauthorization": primary_auth,
            "secondary_preauthorization": secondary_auth,
        })

    return {
        "insurance_report": report,
    }


# --------------------------------------------------
# AGENT 4: COB REASONING AGENT
# --------------------------------------------------

def cob_node(state: DuCOState):
    """Calculate primary and secondary payments."""

    print("\n[COB AGENT] Calculating insurance payments...")

    report = process_all_claims(state["intake"])

    return {
        "cob_report": report,
    }


# --------------------------------------------------
# AGENT 5: REFLECTION AGENT
# --------------------------------------------------

def reflection_node(state: DuCOState):
    """
    Audit the calculated financial results.
    Identify inconsistencies and decide whether retry is needed.
    """

    print("\n[REFLECTION AGENT] Auditing results...")

    cob = state.get("cob_report", {})
    clinical = state.get("clinical_report", {})

    errors = []

    if not cob:
        errors.append("COB report is missing.")

    elif not cob.get("all_calculations_valid", False):
        errors.append("COB calculation validation failed.")

    if not clinical:
        errors.append("Clinical validation report is missing.")

    elif not clinical.get("all_passed", False):
        errors.append("Clinical validation found errors.")

    if cob:
        total = cob["total_claim_amount_inr"]

        payments = (
            cob["total_primary_payment_inr"]
            + cob["total_secondary_payment_inr"]
            + cob["total_patient_payment_inr"]
        )

        if round(total, 2) != round(payments, 2):
            errors.append(
                "Financial reconciliation mismatch."
            )

        for claim in cob.get("claims", []):
            if (
                claim["primary_payment_inr"]
                + claim["secondary_payment_inr"]
                > claim["claim_amount_inr"]
            ):
                errors.append(
                    f"Overpayment detected for {claim['patient']}."
                )

    passed = len(errors) == 0

    print(
        "[REFLECTION AGENT]",
        "Validation successful." if passed
        else "Validation failed."
    )

    return {
        "reflection_report": {
            "passed": passed,
            "errors": errors,
            "attempt": state.get("retry_count", 0) + 1,
        },
        "errors": errors,
    }


# --------------------------------------------------
# AGENT 6: OUTPUT / DECISION AGENT
# --------------------------------------------------

def output_node(state: DuCOState):
    """Finalize the workflow after successful validation."""

    print("\n[OUTPUT AGENT] Results approved for demo output.")

    return {
        "status": "completed",
    }


def human_review_node(state: DuCOState):
    """Stop automated processing and request human review."""

    print("\n[HUMAN REVIEW] Manual review required.")

    return {
        "status": "human_review_required",
    }


# --------------------------------------------------
# RETRY NODE
# --------------------------------------------------

def retry_node(state: DuCOState):
    """Increment retry counter before recalculation."""

    print("\n[WORKFLOW] Retrying COB calculation...")

    return {
        "retry_count": state.get("retry_count", 0) + 1,
    }


# --------------------------------------------------
# CONDITIONAL ROUTING
# --------------------------------------------------

def route_after_reflection(state: DuCOState):
    """Choose the next state based on reflection results."""

    reflection = state["reflection_report"]

    if reflection["passed"]:
        return "approved"

    if state.get("retry_count", 0) < state.get("max_retries", 1):
        return "retry"

    return "human_review"


# --------------------------------------------------
# BUILD LANGGRAPH
# --------------------------------------------------

def build_duco_graph():

    graph = StateGraph(DuCOState)

    graph.add_node("intake", intake_node)
    graph.add_node("clinical", clinical_node)
    graph.add_node("insurance", insurance_node)
    graph.add_node("cob", cob_node)
    graph.add_node("reflection", reflection_node)
    graph.add_node("retry", retry_node)
    graph.add_node("output", output_node)
    graph.add_node("human_review", human_review_node)

    graph.add_edge(START, "intake")
    graph.add_edge("intake", "clinical")
    graph.add_edge("clinical", "insurance")
    graph.add_edge("insurance", "cob")
    graph.add_edge("cob", "reflection")

    graph.add_conditional_edges(
        "reflection",
        route_after_reflection,
        {
            "approved": "output",
            "retry": "retry",
            "human_review": "human_review",
        },
    )

    graph.add_edge("retry", "cob")
    graph.add_edge("output", END)
    graph.add_edge("human_review", END)

    return graph.compile()


# --------------------------------------------------
# RUN WORKFLOW
# --------------------------------------------------

def run_duco_workflow(intake: Optional[IntakeResult] = None):

    app = build_duco_graph()

    initial_state = {
        "intake": intake,
        "retry_count": 0,
        "max_retries": 1,
        "errors": [],
        "status": "processing",
    }

    result = app.invoke(initial_state)

    return result
