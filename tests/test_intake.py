
from agents.intake_agent import build_demo_intake


def test_demo_intake():
    result = build_demo_intake()

    assert result.case_id == "DUCO-MUM-001"
    assert len(result.patients) == 2
    assert len(result.claims) == 2

    priya = next(
        c for c in result.claims if c.patient == "Priya Sen"
    )

    aarav = next(
        c for c in result.claims if c.patient == "Aarav Sen"
    )

    assert priya.total_amount_inr == 30000
    assert aarav.total_amount_inr == 450000

    print("Intake test passed!")
    print("Patients:", len(result.patients))
    print("Claims:", len(result.claims))


if __name__ == "__main__":
    test_demo_intake()
