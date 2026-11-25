
from pathlib import Path

from agents.intake_agent import build_demo_intake
from agents.workflow_agent import run_duco_workflow


def test_demo_intake():
    intake = build_demo_intake()

    assert intake.case_id == "DUCO-MUM-001"
    assert len(intake.patients) == 2
    assert len(intake.claims) == 2


def test_demo_claim_amounts():
    intake = build_demo_intake()

    amounts = {
        claim.patient: claim.total_amount_inr
        for claim in intake.claims
    }

    assert amounts["Priya Sen"] == 30000
    assert amounts["Aarav Sen"] == 450000


def test_workflow_completes():
    intake = build_demo_intake()

    result = run_duco_workflow(intake)

    assert result["intake"] is not None
    assert result["clinical_report"] is not None
    assert result["insurance_report"] is not None
    assert result["cob_report"] is not None
    assert result["reflection_report"] is not None


def test_cob_amounts_reconcile():
    intake = build_demo_intake()

    result = run_duco_workflow(intake)
    cob = result["cob_report"]

    total_claim = cob["total_claim_amount_inr"]
    primary = cob["total_primary_payment_inr"]
    secondary = cob["total_secondary_payment_inr"]
    patient = cob["total_patient_payment_inr"]

    allocated = primary + secondary + patient

    assert abs(total_claim - allocated) < 0.01
    assert cob["all_calculations_valid"] is True


def test_insurance_letters():
    from agents.letter_agent import generate_all_letters

    intake = build_demo_intake()
    paths = generate_all_letters(intake)

    assert len(paths) == 4

    for path in paths:
        file_path = Path(path)

        assert file_path.exists()
        assert file_path.stat().st_size > 0
