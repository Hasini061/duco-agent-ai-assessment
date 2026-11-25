
from pathlib import Path


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def money(value):
    """Format amounts in Indian Rupees."""
    return f"Rs. {float(value or 0):,.0f}"


def get_value(data, key, default=0):
    """Read values from dictionaries or Pydantic models."""

    if isinstance(data, dict):
        return data.get(key, default)

    return getattr(data, key, default)


# --------------------------------------------------
# BUILD AUDIO NARRATION
# --------------------------------------------------

def build_audio_briefing(intake, cob_report):

    case_id = get_value(
        intake,
        "case_id",
        "DuCO case",
    )

    total_claim = get_value(
        cob_report,
        "total_claim_amount_inr",
        0,
    )

    primary = get_value(
        cob_report,
        "total_primary_payment_inr",
        0,
    )

    secondary = get_value(
        cob_report,
        "total_secondary_payment_inr",
        0,
    )

    patient = get_value(
        cob_report,
        "total_patient_payment_inr",
        0,
    )

    patients = get_value(
        intake,
        "patients",
        [],
    )

    claims = get_value(
        intake,
        "claims",
        [],
    )

    patient_names = ", ".join(
        get_value(p, "name", "Unknown patient")
        for p in patients
    )

    claim_summary = []

    for claim in claims:

        name = get_value(
            claim,
            "patient",
            "Unknown patient",
        )

        service = get_value(
            claim,
            "service_type",
            "Medical service",
        )

        amount = get_value(
            claim,
            "total_amount_inr",
            0,
        )

        claim_summary.append(
            f"{name} has a {service} claim of {money(amount)}."
        )

    details = " ".join(claim_summary)

    narration = (
        f"This is the DuCO Agent insurance coordination briefing "
        f"for case {case_id}. "

        f"The patients in this case are {patient_names}. "

        f"{details} "

        f"The total submitted claim amount is {money(total_claim)}. "

        f"The illustrative primary insurer payment is {money(primary)}. "

        f"The illustrative secondary insurer payment is {money(secondary)}. "

        f"The estimated patient payment is {money(patient)}. "

        f"These figures use mock insurance policy data and simplified "
        f"coordination of benefits calculations. They are not guaranteed "
        f"insurance payments. Please have all clinical details, policy "
        f"terms, claim codes and payment calculations verified by qualified "
        f"insurance and medical professionals before submitting a claim."
    )

    return narration


# --------------------------------------------------
# GENERATE AUDIO FILE
# --------------------------------------------------

def generate_audio_briefing(intake, cob_report):

    from gtts import gTTS

    narration = build_audio_briefing(
        intake,
        cob_report,
    )

    output_dir = Path("outputs/briefings")

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        output_dir / "duco_case_briefing.mp3"
    )

    tts = gTTS(
        text=narration,
        lang="en",
        slow=False,
    )

    tts.save(str(output_path))

    return str(output_path), narration
