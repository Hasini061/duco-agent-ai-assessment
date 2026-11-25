
from agents.intake_agent import build_demo_intake
from core.clinical_validator import validate_intake


def test_clinical_validation():
    intake = build_demo_intake()

    result = validate_intake(intake)

    assert result["case_id"] == "DUCO-MUM-001"
    assert len(result["claims"]) == 2

    for claim in result["claims"]:
        assert claim["passed"] is True

    assert result["human_review_required"] is True

    print("Clinical validation passed!")
    print("Human review required:",
          result["human_review_required"])


if __name__ == "__main__":
    test_clinical_validation()

