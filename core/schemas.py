
from typing import Optional, List
from pydantic import BaseModel, Field


class ServiceLine(BaseModel):
    description: str
    cpt_code: Optional[str] = None
    amount_inr: float = 0
    code_status: str = "unverified"
    confidence: float = 0.0


class ClinicalRecord(BaseModel):
    diagnosis: List[str] = Field(default_factory=list)
    findings: List[str] = Field(default_factory=list)
    icd10_suggestions: List[str] = Field(default_factory=list)
    requires_clinical_review: bool = True


class PatientRecord(BaseModel):
    name: str
    role: str
    primary_insurer: str
    secondary_insurer: str


class ClaimRecord(BaseModel):
    patient: str
    service_type: str
    total_amount_inr: float
    service_lines: List[ServiceLine] = Field(default_factory=list)
    clinical_record: ClinicalRecord = Field(
        default_factory=ClinicalRecord
    )


class IntakeResult(BaseModel):
    case_id: str
    patients: List[PatientRecord]
    claims: List[ClaimRecord]
    source_files: List[str] = Field(default_factory=list)
    extraction_warnings: List[str] = Field(default_factory=list)
    needs_human_review: bool = True
