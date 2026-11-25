
from integrations.mock_insurance_api import (
    verify_enrollment,
    get_policy_benefits,
    check_service_coverage,
    check_preauthorization,
    get_member_benefits,
)


def test_enrollment():
    # Employee and spouse dependent checks
    assert verify_enrollment(
        "Priya Sen", "Insurer1"
    )["relationship"] == "employee"

    assert verify_enrollment(
        "Priya Sen", "Insurer2"
    )["relationship"] == "spouse_dependent"

    assert verify_enrollment(
        "Aarav Sen", "Insurer2"
    )["relationship"] == "employee"


def test_policy_benefits():
    result = get_policy_benefits("Insurer1")

    assert result["success"]
    assert result["benefits"]["deductible_inr"] == 20000


def test_coverage():
    result = check_service_coverage(
        "Insurer2", "ACL Reconstruction Surgery"
    )

    assert result["covered"] is True


def test_preauthorization():
    result = check_preauthorization(
        "Insurer1", ["29888", "29881"]
    )

    assert all(
        item["preauthorization_required"]
        for item in result["results"]
    )


def test_member_benefits():
    result = get_member_benefits(
        "Aarav Sen", "Insurer2"
    )

    assert result["success"]
    assert result["enrollment"]["relationship"] == "employee"


if __name__ == "__main__":
    test_enrollment()
    test_policy_benefits()
    test_coverage()
    test_preauthorization()
    test_member_benefits()

    print("All insurance API tests passed!")
