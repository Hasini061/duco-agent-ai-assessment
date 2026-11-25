
from copy import deepcopy


# All amounts and benefits below are illustrative demo assumptions.
# They are NOT actual insurer contracts.

POLICIES = {
    "Insurer1": {
        "plan_id": "PLAN-A",
        "name": "Corporate Health Plan A",
        "deductible_inr": 20000,
        "coinsurance_percent": 20,
        "out_of_pocket_max_inr": 100000,
        "annual_limit_inr": 1000000,
        "network": "Configured demo network",
        "covered_services": [
            "Physical Therapy",
            "ACL Reconstruction Surgery",
        ],
        "preauth_codes": ["29888", "29881"],
    },

    "Insurer2": {
        "plan_id": "PLAN-B",
        "name": "Corporate Health Plan B",
        "deductible_inr": 15000,
        "coinsurance_percent": 10,
        "out_of_pocket_max_inr": 75000,
        "annual_limit_inr": 1500000,
        "network": "Configured demo network",
        "covered_services": [
            "Physical Therapy",
            "ACL Reconstruction Surgery",
        ],
        "preauth_codes": ["29888", "29881"],
    },
}


# Enrollment relationship for each person under each plan.
ENROLLMENTS = {
    "Insurer1": {
        "Priya Sen": "employee",
        "Aarav Sen": "spouse_dependent",
    },
    "Insurer2": {
        "Aarav Sen": "employee",
        "Priya Sen": "spouse_dependent",
    },
}


def verify_enrollment(patient, insurer):
    """Check whether the patient is enrolled under the insurer."""

    if insurer not in ENROLLMENTS:
        return {
            "success": False,
            "error": "Unknown insurer",
        }

    relationship = ENROLLMENTS[insurer].get(patient)

    if relationship is None:
        return {
            "success": True,
            "eligible": False,
            "patient": patient,
            "insurer": insurer,
        }

    return {
        "success": True,
        "eligible": True,
        "patient": patient,
        "insurer": insurer,
        "relationship": relationship,
        "plan_id": POLICIES[insurer]["plan_id"],
    }


def get_policy_benefits(insurer):
    """Retrieve configured benefits for a policy."""

    if insurer not in POLICIES:
        return {
            "success": False,
            "error": "Unknown insurer",
        }

    return {
        "success": True,
        "insurer": insurer,
        "benefits": deepcopy(POLICIES[insurer]),
        "data_source": "Mock insurance API",
        "is_demo_data": True,
    }


def check_service_coverage(insurer, service_type):
    """Check whether a service is covered in demo policy data."""

    policy_response = get_policy_benefits(insurer)

    if not policy_response["success"]:
        return policy_response

    policy = policy_response["benefits"]

    covered = service_type in policy["covered_services"]

    return {
        "success": True,
        "insurer": insurer,
        "service_type": service_type,
        "covered": covered,
        "is_demo_data": True,
    }


def check_preauthorization(insurer, cpt_codes):
    """Check preauthorization requirements by CPT code."""

    policy_response = get_policy_benefits(insurer)

    if not policy_response["success"]:
        return policy_response

    required_codes = policy_response["benefits"]["preauth_codes"]

    results = []

    for code in cpt_codes:
        results.append({
            "cpt_code": code,
            "preauthorization_required": code in required_codes,
            "status": "required" if code in required_codes else "not_required",
        })

    return {
        "success": True,
        "insurer": insurer,
        "results": results,
        "is_demo_data": True,
    }


def get_member_benefits(patient, insurer):
    """Combined member eligibility and benefits lookup."""

    enrollment = verify_enrollment(patient, insurer)

    if not enrollment["success"] or not enrollment.get("eligible"):
        return {
            "success": False,
            "enrollment": enrollment,
        }

    benefits = get_policy_benefits(insurer)

    return {
        "success": True,
        "patient": patient,
        "enrollment": enrollment,
        "benefits": benefits["benefits"],
        "is_demo_data": True,
    }
