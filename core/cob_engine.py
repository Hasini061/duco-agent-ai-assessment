
from integrations.mock_insurance_api import (
    verify_enrollment,
    get_policy_benefits,
    check_service_coverage,
    check_preauthorization,
)


def calculate_plan_benefit(amount, policy):
    """
    Calculate what one insurer would pay if it were primary.

    Simplified demo formula:
    1. Apply deductible.
    2. Apply coinsurance to the remaining amount.
    3. Apply the remaining out-of-pocket maximum.
    4. Apply the annual benefit limit.
    """

    deductible = policy["deductible_inr"]
    coinsurance = policy["coinsurance_percent"] / 100

    deductible_applied = min(amount, deductible)

    after_deductible = amount - deductible_applied

    member_coinsurance = after_deductible * coinsurance

    member_share_before_limits = (
        deductible_applied + member_coinsurance
    )

    # Demo assumes the full OOP maximum is still available.
    member_share = min(
        member_share_before_limits,
        policy["out_of_pocket_max_inr"],
    )

    insurer_payment = amount - member_share

    insurer_payment = min(
        insurer_payment,
        policy["annual_limit_inr"],
    )

    return {
        "deductible_applied_inr": round(deductible_applied, 2),
        "coinsurance_inr": round(member_coinsurance, 2),
        "member_share_inr": round(member_share, 2),
        "insurer_payment_inr": round(insurer_payment, 2),
    }


def determine_payer_order(patient):
    """Determine payer order using employee enrollment."""

    insurer1 = verify_enrollment(patient, "Insurer1")
    insurer2 = verify_enrollment(patient, "Insurer2")

    if not insurer1.get("eligible") or not insurer2.get("eligible"):
        raise ValueError(
            f"Dual enrollment could not be verified for {patient}"
        )

    role1 = insurer1["relationship"]
    role2 = insurer2["relationship"]

    if role1 == "employee" and role2 == "spouse_dependent":
        return {
            "primary": "Insurer1",
            "secondary": "Insurer2",
            "reason": "Employee coverage under Insurer1",
        }

    if role2 == "employee" and role1 == "spouse_dependent":
        return {
            "primary": "Insurer2",
            "secondary": "Insurer1",
            "reason": "Employee coverage under Insurer2",
        }

    raise ValueError(
        "Payer order is ambiguous. Manual COB review required."
    )


def process_cob_claim(claim):
    """
    Coordinate primary and secondary benefits
    for one claim.
    """

    patient = claim.patient
    amount = float(claim.total_amount_inr)

    if amount <= 0:
        raise ValueError("Claim amount must be positive.")

    order = determine_payer_order(patient)

    primary = order["primary"]
    secondary = order["secondary"]

    primary_policy = get_policy_benefits(primary)["benefits"]
    secondary_policy = get_policy_benefits(secondary)["benefits"]

    # Check service eligibility under both plans.
    primary_coverage = check_service_coverage(
        primary, claim.service_type
    )

    secondary_coverage = check_service_coverage(
        secondary, claim.service_type
    )

    if not primary_coverage["covered"]:
        raise ValueError(
            f"Primary plan does not cover {claim.service_type}"
        )

    # Calculate primary payment.
    primary_result = calculate_plan_benefit(
        amount, primary_policy
    )

    primary_payment = primary_result["insurer_payment_inr"]

    remaining_amount = max(0, amount - primary_payment)

    # Calculate hypothetical secondary payment.
    if secondary_coverage["covered"]:
        secondary_hypothetical = calculate_plan_benefit(
            amount, secondary_policy
        )

        secondary_maximum = (
            secondary_hypothetical["insurer_payment_inr"]
        )
    else:
        secondary_maximum = 0

    # COB lesser-of rule for this illustrative model.
    secondary_payment = min(
        remaining_amount,
        secondary_maximum,
    )

    secondary_payment = round(secondary_payment, 2)

    # Prevent combined payments from exceeding eligible charges.
    total_insurer_payment = round(
        primary_payment + secondary_payment, 2
    )

    patient_payment = round(
        amount - total_insurer_payment, 2
    )

    # Check preauthorization requirements.
    codes = [
        line.cpt_code
        for line in claim.service_lines
        if line.cpt_code
    ]

    primary_auth = check_preauthorization(primary, codes)
    secondary_auth = check_preauthorization(secondary, codes)

    auth_required = any(
        item["preauthorization_required"]
        for result in [primary_auth, secondary_auth]
        for item in result["results"]
    )

    return {
        "patient": patient,
        "service_type": claim.service_type,
        "claim_amount_inr": round(amount, 2),

        "payer_order": order,

        "primary_insurer": primary,
        "primary_payment_inr": primary_payment,
        "primary_breakdown": primary_result,

        "secondary_insurer": secondary,
        "secondary_hypothetical_maximum_inr": secondary_maximum,
        "secondary_payment_inr": secondary_payment,

        "patient_out_of_pocket_inr": patient_payment,

        "total_insurer_payment_inr": total_insurer_payment,

        "preauthorization": {
            "required": auth_required,
            "primary": primary_auth["results"],
            "secondary": secondary_auth["results"],
            "status": "Pending verification" if auth_required
                      else "Not required by demo rules",
        },

        "assumptions": [
            "Illustrative mock insurance policy values.",
            "Both policies are assumed active.",
            "No previous deductible or OOP accumulation is included.",
            "Primary payments are not credited to the secondary deductible.",
            "Secondary payment follows the configured lesser-of rule.",
            "Actual insurer approval and policy terms must be verified.",
        ],

        "calculation_valid": (
            total_insurer_payment <= amount
            and patient_payment >= 0
        ),
    }


def process_all_claims(intake):
    """Run COB calculations for all claims."""

    results = [
        process_cob_claim(claim)
        for claim in intake.claims
    ]

    return {
        "case_id": intake.case_id,
        "claims": results,
        "total_claim_amount_inr": round(
            sum(r["claim_amount_inr"] for r in results), 2
        ),
        "total_primary_payment_inr": round(
            sum(r["primary_payment_inr"] for r in results), 2
        ),
        "total_secondary_payment_inr": round(
            sum(r["secondary_payment_inr"] for r in results), 2
        ),
        "total_patient_payment_inr": round(
            sum(r["patient_out_of_pocket_inr"] for r in results), 2
        ),
        "all_calculations_valid": all(
            r["calculation_valid"] for r in results
        ),
    }
