from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Member ---

class MemberSummary(ORMBase):
    member_id: str
    full_name: str
    mobile: str
    email: str
    status: str
    kyc_status: str
    health_card_number: str | None = None


class MemberDetail(MemberSummary):
    dob: date
    gender: str
    address_line: str
    city: str
    state: str
    pincode: str
    member_type: str
    relationship_to_primary: str
    nominee_name: str | None = None
    nominee_relation: str | None = None
    tpa_member_id: str | None = None
    bank_account_number: str | None = None
    bank_ifsc: str | None = None
    bank_name: str | None = None
    employee_id: str | None = None


class DependentSummary(ORMBase):
    member_id: str
    full_name: str
    relationship_to_primary: str
    dob: date
    status: str


# --- Policy ---

class BenefitOut(ORMBase):
    category: str
    display_name: str
    limit_amount: float | None
    limit_type: str
    co_pay_percent: float
    waiting_period_days: int
    waiting_period_met: bool
    covered: str
    utilized_amount: float
    remaining_amount: float | None
    notes: str | None = None


class UtilizationOut(ORMBase):
    policy_year: str
    sum_insured_total: float
    sum_insured_utilized: float
    sum_insured_remaining: float
    restoration_used: bool
    restoration_remaining: float
    claim_count_ytd: int


class TreatmentOut(ORMBase):
    category: str
    procedure_name: str
    icd10_code: str | None
    covered: str
    waiting_period_days: int
    max_amount: float | None
    notes: str | None = None


class ExclusionOut(ORMBase):
    exclusion_code: str
    description: str
    permanent: bool


class WaitingPeriodOut(ORMBase):
    period_type: str
    waiting_days: int
    met: bool
    description: str | None = None


class PolicySummary(ORMBase):
    policy_number: str
    product_name: str
    policy_type: str
    status: str
    start_date: date
    end_date: date
    renewal_date: date
    times_renewed: int = 0
    sum_insured: float
    premium_amount: float
    premium_payment_status: str


class PolicyDetail(PolicySummary):
    product_code: str
    grace_period_end_date: date | None = None
    original_inception_date: date | None = None
    premium_frequency: str
    last_premium_paid_date: date | None = None
    deductible_amount: float
    co_pay_percent: float
    co_pay_non_network_percent: float
    no_claim_bonus_percent: float
    ncb_amount: float
    restoration_benefit: bool
    restoration_limit_percent: float
    geographic_coverage: str
    tpa_name: str
    tpa_id: str
    tpa_helpline: str
    insurer_name: str
    agent_name: str | None = None
    agent_contact: str | None = None
    employer_name: str | None = None
    policy_document_url: str | None = None
    benefits: list[BenefitOut] = []
    utilization: UtilizationOut | None = None
    treatments: list[TreatmentOut] = []
    exclusions: list[ExclusionOut] = []
    waiting_periods: list[WaitingPeriodOut] = []
    covered_members: list[str] = []


class HospitalOut(ORMBase):
    hospital_id: str
    name: str
    address: str
    city: str
    state: str
    pincode: str
    network_tier: str
    cashless_enabled: bool
    specialties: str
    contact_phone: str
    empanelment_status: str


# --- Claims ---

class ClaimTimelineOut(ORMBase):
    status: str
    stage: str
    notes: str | None = None
    occurred_at: datetime


class ClaimQueryOut(ORMBase):
    query_text: str
    raised_date: date
    response_due_date: date
    status: str


class ClaimSummary(ORMBase):
    claim_number: str
    claim_type: str
    status: str
    hospital_name: str | None = None
    claimed_amount: float
    approved_amount: float
    settlement_amount: float
    current_stage: str | None = None
    admission_date: date | None = None
    discharge_date: date | None = None
    sla_due_date: date | None = None


class ClaimDetail(ClaimSummary):
    policy_number: str | None = None
    member_id: str
    diagnosis: str | None = None
    procedure_name: str | None = None
    icd10_code: str | None = None
    deduction_amount: float
    deduction_reasons: str | None = None
    settlement_date: date | None = None
    settlement_mode: str | None = None
    settlement_utr: str | None = None
    tpa_reference_number: str | None = None
    assigned_adjuster: str | None = None
    rejection_reason: str | None = None
    assessment_notes: str | None = None
    coverage_basis: str | None = None
    sla_due_date: date | None = None
    timeline: list[ClaimTimelineOut] = []
    queries: list[ClaimQueryOut] = []


class PreAuthOut(ORMBase):
    preauth_number: str
    case_number: str | None = None
    scenario_key: str | None = None
    hospital_name: str
    requested_procedure: str
    requested_amount: float
    status: str
    approved_amount: float
    validity_from: date | None = None
    validity_to: date | None = None
    approved_at: datetime | None = None
    delivery_status: str | None = None
    pending_requirement: str | None = None
    urgency: str | None = None
    current_stage: str | None = None


# --- Documents ---

class DocumentOut(ORMBase):
    id: int
    related_entity_type: str
    related_entity_id: str
    document_type: str
    status: str
    requested_date: date
    due_date: date | None = None
    received_date: date | None = None
    received_at: datetime | None = None
    rejection_reason: str | None = None
    requested_by: str


class DocumentUploadRequest(BaseModel):
    status: str = "received"
    file_url: str | None = None


# --- Complaints ---

class ComplaintOut(ORMBase):
    ticket_number: str
    category: str
    priority: str
    status: str
    escalation_level: str
    description: str
    resolution_summary: str | None = None
    sla_target_date: date
    assigned_team: str
    created_at: datetime
    resolved_at: datetime | None = None


class ComplaintCreate(BaseModel):
    member_id: str
    policy_number: str | None = None
    claim_number: str | None = None
    category: str
    priority: str = "medium"
    description: str
    assigned_team: str | None = None


# --- Interactions ---

class InteractionOut(ORMBase):
    channel: str
    bot_name: str | None = None
    agent_name: str | None = None
    direction: str
    intent: str | None = None
    summary: str
    transcript_snippet: str | None = None
    related_policy_number: str | None = None
    related_claim_number: str | None = None
    related_complaint_number: str | None = None
    sentiment: str
    handoff_to: str | None = None
    occurred_at: datetime


class InteractionCreate(BaseModel):
    member_id: str
    channel: str = "bot"
    bot_name: str | None = None
    intent: str | None = None
    summary: str
    transcript_snippet: str | None = None
    related_policy_number: str | None = None
    related_claim_number: str | None = None
    related_complaint_number: str | None = None
    sentiment: str = "neutral"
    handoff_to: str | None = None


# --- Composite / Bot-friendly ---

class ActionItem(BaseModel):
    type: str
    title: str
    description: str
    due_date: date | None = None
    priority: str = "medium"
    reference_id: str | None = None


class BotHints(BaseModel):
    suggested_next_questions: list[str] = []
    escalation_recommended: bool = False
    handoff_bot: str | None = None


class Member360Response(BaseModel):
    member: MemberDetail
    dependents: list[DependentSummary] = []
    policies: list[PolicySummary] = []
    open_claims: list[ClaimSummary] = []
    pending_documents: list[DocumentOut] = []
    open_complaints: list[ComplaintOut] = []
    recent_interactions: list[InteractionOut] = []
    action_items: list[ActionItem] = []
    bot_hints: BotHints = Field(default_factory=BotHints)


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str


class MessageResponse(BaseModel):
    message: str
    data: dict[str, Any] | None = None
