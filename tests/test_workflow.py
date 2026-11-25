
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

    assert route_after_reflection(state) == "approved"

    # Failed reflection should retry once
    state["reflection_report"] = {"passed": False}

    assert route_after_reflection(state) == "retry"

    # Failed reflection after retry should request human review
    state["retry_count"] = 1

    assert route_after_reflection(state) == "human_review"

    print("Conditional routing test passed!")


if __name__ == "__main__":

    test_complete_workflow()
    test_conditional_routing()

    print("\nAll LangGraph tests passed!")
