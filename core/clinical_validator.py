
import re

# Reference descriptions for the supplied assessment scenario.
CPT_REFERENCE = {
    "97161": "Physical Therapy Evaluation",
    "97110": "Therapeutic Exercise",
    "29888": "Arthroscopically aided ACL reconstruction",
    "29881": "Knee arthroscopy with meniscectomy",
}


def validate_claim(claim):
    """Validate clinical and billing information for one claim."""

    errors = []
    warnings = []
    validated_codes = []

    for line in claim.service_lines:
        code = line.cpt_code

        if not code:
            warnings.append(
                f"Missing CPT code for: {line.description}"
            )
            continue

        if not re.fullmatch(r"\d{5}", code):
            errors.append(f"Invalid CPT format: {code}")
            continue

        if code not in CPT_REFERENCE:
            warnings.append(f"CPT code needs verification: {code}")
            continue

        validated_codes.append({
            "code": code,
            "description": line.description,
            "reference_description": CPT_REFERENCE[code],
            "status": line.code_status,
            "confidence": line.confidence,
        })

        if line.code_status == "suggested":
            warnings.append(
                f"CPT {code} is suggested, not verified."
            )

        if line.amount_inr < 0:
            errors.append(f"Negative amount for CPT {code}")

    if claim.total_amount_inr <= 0:
        errors.append("Claim amount must be positive.")

    line_total = sum(
        line.amount_inr for line in claim.service_lines
    )

    # Compare only when all line amounts are supplied.
    if claim.service_lines and all(
        line.amount_inr > 0 for line in claim.service_lines
    ):
        if abs(line_total - claim.total_amount_inr) > 0.01:
            errors.append(
                "Service line total does not match claim total."
            )
    elif claim.service_lines:
        warnings.append(
            "Some service line amounts are missing."
        )

    if not claim.clinical_record.diagnosis:
        warnings.append("No clinical diagnosis available.")

    if not claim.clinical_record.findings:
        warnings.append("No clinical findings available.")

    if claim.clinical_record.requires_clinical_review:
        warnings.append("Clinical review is required.")

    return {
        "patient": claim.patient,
        "service_type": claim.service_type,
        "claim_amount_inr": claim.total_amount_inr,
        "validated_codes": validated_codes,
        "errors": errors,
        "warnings": warnings,
        "passed": len(errors) == 0,
        "requires_human_review": (
            len(errors) > 0 or len(warnings) > 0
        ),
    }


def validate_intake(intake):
    """Validate every claim in the intake."""

    results = [
        validate_claim(claim)
        for claim in intake.claims
    ]

    return {
        "case_id": intake.case_id,
        "claims": results,
        "all_passed": all(r["passed"] for r in results),
        "human_review_required": any(
            r["requires_human_review"] for r in results
        ),
    }
