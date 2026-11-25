
from agents.workflow_agent import (
    run_duco_workflow,
    route_after_reflection,
)


def test_complete_workflow():

    result = run_duco_workflow()

    # Check workflow completion
    assert result["status"] == "completed"

    # Check all agents executed
    assert result["intake"] is not None
    assert result["clinical_report"] is not None
    assert result["insurance_report"] is not None
    assert result["cob_report"] is not None
    assert result["reflection_report"]["passed"] is True

    # Check both claims were processed
    assert len(result["cob_report"]["claims"]) == 2

    # Check financial reconciliation
    cob = result["cob_report"]

    assert (
        cob["total_claim_amount_inr"]
        == cob["total_primary_payment_inr"]
        + cob["total_secondary_payment_inr"]
        + cob["total_patient_payment_inr"]
    )

    print("\nWorkflow test passed!")
    print("Status:", result["status"])
    print("Claims processed:", len(cob["claims"]))


def test_conditional_routing():

    # Successful reflection should approve output
    state = {
        "reflection_report": {"passed": True},
        "retry_count": 0,
        "max_retries": 1,
    }

    
def route_after_reflection(state: DuCOState):
    """Route based on clinical and financial validation."""

    # Clinical errors need human review, not a financial retry.
    clinical = state.get("clinical_report", {})

    if not clinical.get("all_passed", False):
        return "human_review"

    reflection = state["reflection_report"]

    if reflection["passed"]:
        return "approved"

    # Retry financial calculation only once.
    if state.get("retry_count", 0) < state.get("max_retries", 1):
        return "retry"

    return "human_review"

print("\n[OUTPUT AGENT] Validated results ready for reporting.")

if __name__ == "__main__":

    test_complete_workflow()
    test_conditional_routing()

    print("\nAll LangGraph tests passed!")

def save_workflow_diagram(output_path="docs/duco_workflow.png"):
    """Export the LangGraph architecture as a PNG."""

    from pathlib import Path

    app = build_duco_graph()

    Path(output_path).parent.mkdir(
        parents=True, exist_ok=True
    )

    image = app.get_graph().draw_mermaid_png()

    Path(output_path).write_bytes(image)

    print(f"Workflow diagram saved to {output_path}")
