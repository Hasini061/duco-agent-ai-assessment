
from agents.intake_agent import build_demo_intake
from core.cob_engine import (
    determine_payer_order,
    process_cob_claim,
    process_all_claims,
)


def test_payer_order():
    aarav = determine_payer_order("Aarav Sen")
    priya = determine_payer_order("Priya Sen")

    assert aarav["primary"] == "Insurer2"
    assert aarav["secondary"] == "Insurer1"

    assert priya["primary"] == "Insurer1"
    assert priya["secondary"] == "Insurer2"


def test_individual_claims():
    intake = build_demo_intake()

    for claim in intake.claims:
        result = process_cob_claim(claim)

        assert result["calculation_valid"]
        assert result["patient_out_of_pocket_inr"] >= 0

        assert (
            result["primary_payment_inr"]
            + result["secondary_payment_inr"]
            <= result["claim_amount_inr"]
        )

        print("\nPatient:", result["patient"])
        print("Primary:", result["primary_insurer"])
        print("Primary payment:", result["primary_payment_inr"])
        print("Secondary:", result["secondary_insurer"])
        print("Secondary payment:", result["secondary_payment_inr"])
        print("Patient pays:", result["patient_out_of_pocket_inr"])


def test_all_claims():
    result = process_all_claims(build_demo_intake())

    assert result["all_calculations_valid"]

    assert (
        result["total_claim_amount_inr"]
        == result["total_primary_payment_inr"]
        + result["total_secondary_payment_inr"]
        + result["total_patient_payment_inr"]
    )

    print("\nTotal claims:", result["total_claim_amount_inr"])
    print("Total insurer payment:",
          result["total_primary_payment_inr"]
          + result["total_secondary_payment_inr"])
    print("Total patient payment:",
          result["total_patient_payment_inr"])


if __name__ == "__main__":
    test_payer_order()
    test_individual_claims()
    test_all_claims()

    print("\nAll COB tests passed!")
