
from pathlib import Path
from datetime import date

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
    KeepTogether,
)

OUTPUT_DIR = Path("outputs/letters")

# Professional document styling
NAVY = colors.HexColor("#17365D")
BLUE = colors.HexColor("#2878B5")
LIGHT_BLUE = colors.HexColor("#EAF2F8")
GREY = colors.HexColor("#666666")


def get_styles():
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="LetterTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=22,
        textColor=NAVY,
        alignment=TA_CENTER,
        spaceAfter=8,
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        fontSize=11,
        leading=15,
        textColor=BLUE,
        spaceBefore=12,
        spaceAfter=6,
    ))

    styles.add(ParagraphStyle(
        name="LetterBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        spaceAfter=7,
    ))

    styles.add(ParagraphStyle(
        name="SmallNote",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11,
        textColor=GREY,
    ))

    return styles


def make_table(data, widths=None):
    table = Table(data, colWidths=widths, repeatRows=1)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D5DDE5")),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))

    return table


def generate_letter(
    filename,
    title,
    recipient,
    patient,
    claim,
    payer_role,
    request_type,
    additional_notes=None,
):
    """Generate a professional insurance request PDF."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = OUTPUT_DIR / filename
    styles = get_styles()

    story = []

    # Header
    story.append(Paragraph("DuCO-Agent", styles["LetterTitle"]))
    story.append(Paragraph(
        "Dual Coverage Coordination & Claims Assistance",
        styles["SmallNote"]
    ))
    story.append(Spacer(1, 5))
    story.append(HRFlowable(
        width="100%",
        thickness=1.5,
        color=NAVY,
    ))
    story.append(Spacer(1, 12))

    story.append(Paragraph(title, styles["LetterTitle"]))

    story.append(Paragraph(
        f"Date: {date.today().strftime('%d %B %Y')}",
        styles["LetterBody"],
    ))

    story.append(Paragraph(
        f"To: Claims / Pre-Authorization Department, {recipient}",
        styles["LetterBody"],
    ))

    story.append(Paragraph(
        "Subject: " + request_type,
        styles["LetterBody"],
    ))

    story.append(Paragraph(
        "Dear Claims Team,",
        styles["LetterBody"],
    ))

    # Patient details
    story.append(Paragraph(
        "1. Patient Information",
        styles["SectionHeading"],
    ))

    patient_data = [
        ["Field", "Details"],
        ["Patient Name", patient],
        ["Policyholder / Relationship", payer_role],
        ["Policy Number", "To be provided"],
        ["Member ID", "To be provided"],
        ["Claim Type", claim.service_type],
        ["Estimated / Billed Amount",
         f"INR {claim.total_amount_inr:,.2f}"],
    ]

    story.append(make_table(
        patient_data,
        [55 * mm, 115 * mm],
    ))

    # Clinical details
    story.append(Paragraph(
        "2. Clinical Information",
        styles["SectionHeading"],
    ))

    for diagnosis in claim.clinical_record.diagnosis:
        story.append(Paragraph(
            f"• {diagnosis}",
            styles["LetterBody"],
        ))

    for finding in claim.clinical_record.findings:
        story.append(Paragraph(
            f"• {finding}",
            styles["LetterBody"],
        ))

    if not claim.clinical_record.findings:
        story.append(Paragraph(
            "Clinical findings require supporting documentation.",
            styles["LetterBody"],
        ))

    # Billing details
    story.append(Paragraph(
        "3. Procedure and Billing Details",
        styles["SectionHeading"],
    ))

    billing_data = [
        ["CPT Code", "Service Description", "Amount (INR)"],
    ]

    for line in claim.service_lines:
        billing_data.append([
            line.cpt_code or "Not supplied",
            line.description,
            f"{line.amount_inr:,.2f}"
            if line.amount_inr > 0 else "Not allocated",
        ])

    story.append(make_table(
        billing_data,
        [30 * mm, 95 * mm, 45 * mm],
    ))

    story.append(Spacer(1, 8))

    story.append(Paragraph(
        f"<b>Total claim amount: INR "
        f"{claim.total_amount_inr:,.2f}</b>",
        styles["LetterBody"],
    ))

    # Request
    story.append(Paragraph(
        "4. Request to Insurer",
        styles["SectionHeading"],
    ))

    if request_type.lower().find("pre-authorization") >= 0:
        request_text = (
            "We request a review of the proposed medical procedure "
            "and issuance of pre-authorization, subject to your "
            "policy terms, clinical documentation and medical "
            "necessity assessment. Kindly confirm the applicable "
            "benefits, network conditions, exclusions and approved "
            "amount before the procedure."
        )

    elif request_type.lower().find("coordination") >= 0:
        request_text = (
            "We request coordination of benefits under the "
            "patient's secondary coverage. Kindly review the "
            "primary insurer's Explanation of Benefits (EOB), "
            "adjudicated claim details and remaining eligible "
            "expenses. Please confirm the secondary benefit "
            "available under the applicable policy."
        )

    else:
        request_text = (
            "We request review and adjudication of the submitted "
            "medical expense under the applicable policy. "
            "Kindly confirm eligibility and reimbursement "
            "according to the policy terms."
        )

    story.append(Paragraph(request_text, styles["LetterBody"]))

    # Attachments
    story.append(Paragraph(
        "5. Supporting Documents",
        styles["SectionHeading"],
    ))

    attachments = [
        "Patient identity and policy/member details",
        "Relevant clinical records and medical reports",
        "Itemized invoice / surgeon estimate",
        "Applicable CPT and diagnosis documentation",
    ]

    if "Aarav" in patient:
        attachments.append("MRI report and surgeon's clinical notes")

    if "Priya" in patient:
        attachments.append("Physical Therapy invoice and session records")

    if payer_role.lower().find("secondary") >= 0:
        attachments.append(
            "Primary insurer's Explanation of Benefits (EOB)"
        )

    for item in attachments:
        story.append(Paragraph(
            f"• {item}",
            styles["LetterBody"],
        ))

    # Missing information
    story.append(Paragraph(
        "6. Pending Information and Verification",
        styles["SectionHeading"],
    ))

    pending = [
        "Policy number and member identification",
        "Actual policy terms, deductibles and benefit limits",
        "Provider details and network status",
        "Required clinical documentation and supporting records",
    ]

    if payer_role.lower().find("secondary") >= 0:
        pending.append(
            "Primary insurer adjudication and EOB, where applicable"
        )

    for item in pending:
        story.append(Paragraph(
            f"• {item}",
            styles["LetterBody"],
        ))

    if additional_notes:
        story.append(Paragraph(
            "Additional Notes",
            styles["SectionHeading"],
        ))
        story.append(Paragraph(
            additional_notes,
            styles["LetterBody"],
        ))

    # Closing
    story.append(Spacer(1, 10))

    story.append(Paragraph(
        "We request your review and written confirmation of the "
        "applicable coverage and next steps. This request does not "
        "represent an assertion of approved benefits or guaranteed "
        "payment.",
        styles["LetterBody"],
    ))

    story.append(Paragraph(
        "Sincerely,<br/><br/>"
        "<b>DuCO-Agent Claims Assistance System</b><br/>"
        "Generated draft — authorized signature required",
        styles["LetterBody"],
    ))

    story.append(Spacer(1, 12))

    story.append(HRFlowable(
        width="100%",
        thickness=0.5,
        color=GREY,
    ))

    story.append(Paragraph(
        "CONFIDENTIAL — Contains personal and medical information. "
        "Review and complete all pending fields before submission. "
        "This document is an AI-generated draft, not an insurer "
        "authorization or coverage determination.",
        styles["SmallNote"],
    ))

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=title,
        author="DuCO-Agent",
    )

    doc.build(story)

    return str(output_path)


def generate_all_letters(intake):
    """Generate four insurance letters from structured intake."""

    priya = next(
        claim for claim in intake.claims
        if claim.patient == "Priya Sen"
    )

    aarav = next(
        claim for claim in intake.claims
        if claim.patient == "Aarav Sen"
    )

    letters = []

    # Aarav: Primary preauthorization — Insurer2
    letters.append(generate_letter(
        filename="aarav_insurer2_preauth.pdf",
        title="Medical Pre-Authorization Request",
        recipient="Insurer2",
        patient="Aarav Sen",
        claim=aarav,
        payer_role="Employee / Primary Policyholder — Plan B",
        request_type="Pre-Authorization for ACL Reconstruction Surgery",
    ))

    # Aarav: Secondary coordination — Insurer1
    letters.append(generate_letter(
        filename="aarav_insurer1_cob_letter.pdf",
        title="Secondary Coverage Coordination Request",
        recipient="Insurer1",
        patient="Aarav Sen",
        claim=aarav,
        payer_role="Spouse Dependent / Secondary Coverage — Plan A",
        request_type="Secondary Coordination of Benefits",
    ))

    # Priya: Primary reimbursement — Insurer1
    letters.append(generate_letter(
        filename="priya_insurer1_pt_claim.pdf",
        title="Physical Therapy Reimbursement Request",
        recipient="Insurer1",
        patient="Priya Sen",
        claim=priya,
        payer_role="Employee / Primary Policyholder — Plan A",
        request_type="Physical Therapy Reimbursement Claim",
    ))

    # Priya: Secondary coordination — Insurer2
    letters.append(generate_letter(
        filename="priya_insurer2_cob_letter.pdf",
        title="Secondary Coverage Coordination Request",
        recipient="Insurer2",
        patient="Priya Sen",
        claim=priya,
        payer_role="Spouse Dependent / Secondary Coverage — Plan B",
        request_type="Secondary Coordination of Benefits",
    ))

    return letters
