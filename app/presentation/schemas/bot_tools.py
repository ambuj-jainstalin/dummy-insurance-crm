from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator


class VerifyMemberRequest(BaseModel):
    full_name: str
    dob: date
    member_card_number: str | None = None
    claim_number: str | None = None

    @model_validator(mode="after")
    def require_lookup_key(self):
        if not self.member_card_number and not self.claim_number:
            raise ValueError("member_card_number or claim_number is required")
        return self


class VerifyMemberResponse(BaseModel):
    verified: bool
    member_id: str | None = None
    member_card_number: str | None = None
    full_name: str | None = None
    dob: date | None = None
    status: str | None = None


class CaseLookupRequest(BaseModel):
    member_id: str
    case_number: str | None = None
    hospital_name: str | None = None
    scenario_key: str | None = None


class GOPStatusResponse(BaseModel):
    member_id: str
    case_number: str | None = None
    preauth_number: str
    gop_status: str
    hospital_name: str
    hospital_match: bool | None = None
    requested_procedure: str
    approved_at: datetime | None = None
    delivery_status: str | None = None
    pending_requirement: str | None = None
    urgency: str | None = None
    current_stage: str | None = None
    required_actions: list[str] = Field(default_factory=list)


class MemberCaseResponse(BaseModel):
    member_id: str
    case_number: str | None = None
    hospital_name: str
    hospital_match: bool | None = None
    policy_number: str
    claim_number: str | None = None
    preauth_number: str | None = None
    case_status: str
    gop_status: str | None = None
    current_stage: str


class DocumentStatusRequest(BaseModel):
    member_id: str | None = None
    member_card_number: str | None = None
    case_number: str | None = None
    claim_number: str | None = None
    submitted_document_names: list[str] = Field(default_factory=list)
    submitted_at: datetime | None = None

    @model_validator(mode="after")
    def require_member_lookup(self):
        if not self.member_id and not self.member_card_number:
            raise ValueError("member_id or member_card_number is required")
        return self


class ReceivedDocument(BaseModel):
    document_name: str
    status: str
    received_at: datetime | None = None


class DocumentStatusResponse(BaseModel):
    member_id: str
    case_number: str | None = None
    claim_number: str | None = None
    received_documents: list[ReceivedDocument] = Field(default_factory=list)
    received_at: datetime | None = None
    pending_documents: list[str] = Field(default_factory=list)
    case_status: str
    additional_requirements: list[str] = Field(default_factory=list)


class PendingDocumentsRequest(BaseModel):
    member_id: str | None = None
    member_card_number: str | None = None
    case_number: str | None = None
    claim_number: str | None = None

    @model_validator(mode="after")
    def require_member_lookup(self):
        if not self.member_id and not self.member_card_number:
            raise ValueError("member_id or member_card_number is required")
        return self


class PendingDocumentRequirement(BaseModel):
    document_id: int
    document_name: str
    related_entity_type: str
    related_entity_id: str
    due_date: date | None = None
    requested_by: str


class PendingDocumentsResponse(BaseModel):
    member_id: str
    pending_documents: list[PendingDocumentRequirement] = Field(default_factory=list)


class ClaimLookupRequest(BaseModel):
    claim_number: str


class ClaimToolResponse(BaseModel):
    claim_number: str
    member_id: str
    policy_number: str | None = None
    claim_status: str
    hospital_name: str | None = None
    diagnosis: str | None = None
    procedure_name: str | None = None
    rejection_reason: str | None = None
    assessment_notes: str | None = None
    coverage_basis: str | None = None
    current_stage: str | None = None


class PolicyCoverageRequest(BaseModel):
    policy_number: str


class CoverageExclusion(BaseModel):
    exclusion_code: str
    description: str
    permanent: bool


class CoverageWaitingPeriod(BaseModel):
    period_type: str
    waiting_days: int
    met: bool
    description: str | None = None


class PolicyCoverageResponse(BaseModel):
    policy_number: str
    policy_status: str
    start_date: date
    end_date: date
    exclusions: list[CoverageExclusion] = Field(default_factory=list)
    waiting_periods: list[CoverageWaitingPeriod] = Field(default_factory=list)


class EscalationRequest(BaseModel):
    member_id: str
    policy_number: str | None = None
    claim_number: str | None = None
    category: str
    priority: str = "medium"
    description: str
    assigned_team: str | None = None


class EscalationResponse(BaseModel):
    ticket_number: str
    status: str
    assigned_team: str
    priority: str
    created_at: datetime
