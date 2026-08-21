import enum
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.data.database import Base


class MemberStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class KycStatus(str, enum.Enum):
    VERIFIED = "verified"
    PENDING = "pending"
    FAILED = "failed"


class MemberType(str, enum.Enum):
    PRIMARY = "primary"
    DEPENDENT = "dependent"


class RelationshipType(str, enum.Enum):
    SELF = "self"
    SPOUSE = "spouse"
    CHILD = "child"
    PARENT = "parent"


class PolicyStatus(str, enum.Enum):
    ACTIVE = "active"
    LAPSED = "lapsed"
    CANCELLED = "cancelled"
    GRACE_PERIOD = "grace_period"
    EXPIRED = "expired"


class PolicyType(str, enum.Enum):
    INDIVIDUAL = "individual"
    FAMILY_FLOATER = "family_floater"
    GROUP = "group"


class PremiumFrequency(str, enum.Enum):
    ANNUAL = "annual"
    SEMI_ANNUAL = "semi_annual"
    MONTHLY = "monthly"


class PaymentStatus(str, enum.Enum):
    PAID = "paid"
    DUE = "due"
    OVERDUE = "overdue"


class ClaimType(str, enum.Enum):
    CASHLESS = "cashless"
    REIMBURSEMENT = "reimbursement"
    PRE_AUTH = "pre_auth"


class ClaimStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    QUERY_RAISED = "query_raised"
    APPROVED = "approved"
    PARTIALLY_APPROVED = "partially_approved"
    REJECTED = "rejected"
    SETTLED = "settled"
    CLOSED = "closed"


class PreAuthStatus(str, enum.Enum):
    REQUESTED = "requested"
    APPROVED = "approved"
    ENHANCED = "enhanced"
    REJECTED = "rejected"
    EXPIRED = "expired"


class DocumentStatus(str, enum.Enum):
    PENDING = "pending"
    RECEIVED = "received"
    VERIFIED = "verified"
    REJECTED = "rejected"


class ComplaintStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"


class ComplaintPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class InteractionChannel(str, enum.Enum):
    VOICE = "voice"
    CHAT = "chat"
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    BOT = "bot"


class Member(Base):
    __tablename__ = "members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    member_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    dob: Mapped[date] = mapped_column(Date)
    gender: Mapped[str] = mapped_column(String(20))
    mobile: Mapped[str] = mapped_column(String(15), index=True)
    email: Mapped[str] = mapped_column(String(120), index=True)
    address_line: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(80))
    state: Mapped[str] = mapped_column(String(80))
    pincode: Mapped[str] = mapped_column(String(10))
    kyc_status: Mapped[KycStatus] = mapped_column(Enum(KycStatus), default=KycStatus.VERIFIED)
    member_type: Mapped[MemberType] = mapped_column(Enum(MemberType), default=MemberType.PRIMARY)
    relationship_to_primary: Mapped[RelationshipType] = mapped_column(
        Enum(RelationshipType), default=RelationshipType.SELF
    )
    primary_member_id: Mapped[str | None] = mapped_column(String(20), ForeignKey("members.member_id"), nullable=True)
    employee_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    nominee_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    nominee_relation: Mapped[str | None] = mapped_column(String(50), nullable=True)
    health_card_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    tpa_member_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    bank_account_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    bank_ifsc: Mapped[str | None] = mapped_column(String(15), nullable=True)
    bank_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    status: Mapped[MemberStatus] = mapped_column(Enum(MemberStatus), default=MemberStatus.ACTIVE)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    primary_member: Mapped["Member | None"] = relationship("Member", remote_side="Member.member_id")
    policy_links: Mapped[list["PolicyMember"]] = relationship(back_populates="member")
    claims: Mapped[list["Claim"]] = relationship(back_populates="member")
    pre_auths: Mapped[list["PreAuth"]] = relationship(back_populates="member")
    complaints: Mapped[list["Complaint"]] = relationship(back_populates="member")
    interactions: Mapped[list["Interaction"]] = relationship(back_populates="member")


class Policy(Base):
    __tablename__ = "policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_number: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    product_name: Mapped[str] = mapped_column(String(120))
    product_code: Mapped[str] = mapped_column(String(20))
    policy_type: Mapped[PolicyType] = mapped_column(Enum(PolicyType))
    status: Mapped[PolicyStatus] = mapped_column(Enum(PolicyStatus), default=PolicyStatus.ACTIVE)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    renewal_date: Mapped[date] = mapped_column(Date)
    grace_period_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    original_inception_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    times_renewed: Mapped[int] = mapped_column(Integer, default=0)
    premium_amount: Mapped[float] = mapped_column(Float)
    premium_frequency: Mapped[PremiumFrequency] = mapped_column(Enum(PremiumFrequency))
    premium_payment_status: Mapped[PaymentStatus] = mapped_column(Enum(PaymentStatus))
    last_premium_paid_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    sum_insured: Mapped[float] = mapped_column(Float)
    sum_insured_type: Mapped[str] = mapped_column(String(20), default="floater")
    deductible_amount: Mapped[float] = mapped_column(Float, default=0)
    co_pay_percent: Mapped[float] = mapped_column(Float, default=0)
    co_pay_non_network_percent: Mapped[float] = mapped_column(Float, default=20)
    no_claim_bonus_percent: Mapped[float] = mapped_column(Float, default=0)
    ncb_amount: Mapped[float] = mapped_column(Float, default=0)
    restoration_benefit: Mapped[bool] = mapped_column(Boolean, default=True)
    restoration_limit_percent: Mapped[float] = mapped_column(Float, default=100)
    geographic_coverage: Mapped[str] = mapped_column(String(30), default="domestic")
    tpa_name: Mapped[str] = mapped_column(String(80))
    tpa_id: Mapped[str] = mapped_column(String(20))
    tpa_helpline: Mapped[str] = mapped_column(String(20))
    insurer_name: Mapped[str] = mapped_column(String(80))
    branch_code: Mapped[str] = mapped_column(String(20))
    agent_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    agent_contact: Mapped[str | None] = mapped_column(String(20), nullable=True)
    employer_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    policy_document_url: Mapped[str | None] = mapped_column(String(255), nullable=True)

    members: Mapped[list["PolicyMember"]] = relationship(back_populates="policy")
    benefits: Mapped[list["BenefitCategory"]] = relationship(back_populates="policy")
    utilizations: Mapped[list["PolicyUtilization"]] = relationship(back_populates="policy")
    treatments: Mapped[list["CoveredTreatment"]] = relationship(back_populates="policy")
    exclusions: Mapped[list["Exclusion"]] = relationship(back_populates="policy")
    waiting_periods: Mapped[list["WaitingPeriod"]] = relationship(back_populates="policy")
    network_links: Mapped[list["PolicyNetwork"]] = relationship(back_populates="policy")
    claims: Mapped[list["Claim"]] = relationship(back_populates="policy")
    pre_auths: Mapped[list["PreAuth"]] = relationship(back_populates="policy")
    complaints: Mapped[list["Complaint"]] = relationship(back_populates="policy")


class PolicyMember(Base):
    __tablename__ = "policy_members"
    __table_args__ = (UniqueConstraint("policy_id", "member_id", name="uq_policy_member"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("policies.id"))
    member_id: Mapped[str] = mapped_column(ForeignKey("members.member_id"))
    role: Mapped[str] = mapped_column(String(20), default="primary")
    individual_sum_insured: Mapped[float | None] = mapped_column(Float, nullable=True)
    covered_from: Mapped[date] = mapped_column(Date)
    covered_to: Mapped[date] = mapped_column(Date)
    pre_existing_disease_declared: Mapped[bool] = mapped_column(Boolean, default=False)

    policy: Mapped["Policy"] = relationship(back_populates="members")
    member: Mapped["Member"] = relationship(back_populates="policy_links")


class BenefitCategory(Base):
    __tablename__ = "benefit_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("policies.id"))
    category: Mapped[str] = mapped_column(String(40))
    display_name: Mapped[str] = mapped_column(String(120))
    limit_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    limit_type: Mapped[str] = mapped_column(String(20), default="per_year")
    co_pay_percent: Mapped[float] = mapped_column(Float, default=0)
    waiting_period_days: Mapped[int] = mapped_column(Integer, default=30)
    waiting_period_met: Mapped[bool] = mapped_column(Boolean, default=True)
    covered: Mapped[str] = mapped_column(String(20), default="yes")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    utilized_amount: Mapped[float] = mapped_column(Float, default=0)
    remaining_amount: Mapped[float | None] = mapped_column(Float, nullable=True)

    policy: Mapped["Policy"] = relationship(back_populates="benefits")


class PolicyUtilization(Base):
    __tablename__ = "policy_utilizations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("policies.id"))
    policy_year: Mapped[str] = mapped_column(String(10))
    sum_insured_total: Mapped[float] = mapped_column(Float)
    sum_insured_utilized: Mapped[float] = mapped_column(Float, default=0)
    sum_insured_remaining: Mapped[float] = mapped_column(Float)
    restoration_used: Mapped[bool] = mapped_column(Boolean, default=False)
    restoration_remaining: Mapped[float] = mapped_column(Float, default=0)
    claim_count_ytd: Mapped[int] = mapped_column(Integer, default=0)

    policy: Mapped["Policy"] = relationship(back_populates="utilizations")


class CoveredTreatment(Base):
    __tablename__ = "covered_treatments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("policies.id"))
    category: Mapped[str] = mapped_column(String(40))
    procedure_name: Mapped[str] = mapped_column(String(120))
    icd10_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    covered: Mapped[str] = mapped_column(String(20), default="yes")
    waiting_period_days: Mapped[int] = mapped_column(Integer, default=0)
    max_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    policy: Mapped["Policy"] = relationship(back_populates="treatments")


class Exclusion(Base):
    __tablename__ = "exclusions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("policies.id"))
    exclusion_code: Mapped[str] = mapped_column(String(20))
    description: Mapped[str] = mapped_column(Text)
    permanent: Mapped[bool] = mapped_column(Boolean, default=True)

    policy: Mapped["Policy"] = relationship(back_populates="exclusions")


class WaitingPeriod(Base):
    __tablename__ = "waiting_periods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("policies.id"))
    period_type: Mapped[str] = mapped_column(String(40))
    waiting_days: Mapped[int] = mapped_column(Integer)
    met: Mapped[bool] = mapped_column(Boolean, default=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    policy: Mapped["Policy"] = relationship(back_populates="waiting_periods")


class NetworkHospital(Base):
    __tablename__ = "network_hospitals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    hospital_id: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(150))
    address: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(80), index=True)
    state: Mapped[str] = mapped_column(String(80))
    pincode: Mapped[str] = mapped_column(String(10))
    network_tier: Mapped[str] = mapped_column(String(10), default="tier_1")
    cashless_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    specialties: Mapped[str] = mapped_column(Text, default="")
    contact_phone: Mapped[str] = mapped_column(String(20))
    provider_code: Mapped[str | None] = mapped_column(String(30), nullable=True)
    empanelment_status: Mapped[str] = mapped_column(String(20), default="active")

    policy_links: Mapped[list["PolicyNetwork"]] = relationship(back_populates="hospital")


class PolicyNetwork(Base):
    __tablename__ = "policy_networks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("policies.id"))
    hospital_id: Mapped[int] = mapped_column(ForeignKey("network_hospitals.id"))
    cashless_available: Mapped[bool] = mapped_column(Boolean, default=True)
    co_pay_override_percent: Mapped[float | None] = mapped_column(Float, nullable=True)

    policy: Mapped["Policy"] = relationship(back_populates="network_links")
    hospital: Mapped["NetworkHospital"] = relationship(back_populates="policy_links")


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    claim_number: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("policies.id"))
    member_id: Mapped[str] = mapped_column(ForeignKey("members.member_id"))
    claim_type: Mapped[ClaimType] = mapped_column(Enum(ClaimType))
    status: Mapped[ClaimStatus] = mapped_column(Enum(ClaimStatus))
    hospital_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    hospital_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    admission_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    discharge_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    diagnosis: Mapped[str | None] = mapped_column(String(255), nullable=True)
    procedure_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    icd10_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    claimed_amount: Mapped[float] = mapped_column(Float, default=0)
    approved_amount: Mapped[float] = mapped_column(Float, default=0)
    deduction_amount: Mapped[float] = mapped_column(Float, default=0)
    deduction_reasons: Mapped[str | None] = mapped_column(Text, nullable=True)
    settlement_amount: Mapped[float] = mapped_column(Float, default=0)
    settlement_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    settlement_mode: Mapped[str | None] = mapped_column(String(20), nullable=True)
    settlement_utr: Mapped[str | None] = mapped_column(String(40), nullable=True)
    tpa_reference_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    assigned_adjuster: Mapped[str | None] = mapped_column(String(80), nullable=True)
    sla_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    current_stage: Mapped[str | None] = mapped_column(String(120), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessment_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    coverage_basis: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    policy: Mapped["Policy"] = relationship(back_populates="claims")
    member: Mapped["Member"] = relationship(back_populates="claims")
    timeline: Mapped[list["ClaimTimeline"]] = relationship(back_populates="claim")
    queries: Mapped[list["ClaimQuery"]] = relationship(back_populates="claim")
    documents: Mapped[list["Document"]] = relationship(
        back_populates="claim",
        foreign_keys="Document.claim_id",
    )


class ClaimTimeline(Base):
    __tablename__ = "claim_timelines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"))
    status: Mapped[str] = mapped_column(String(40))
    stage: Mapped[str] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    claim: Mapped["Claim"] = relationship(back_populates="timeline")


class PreAuth(Base):
    __tablename__ = "pre_auths"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    preauth_number: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    case_number: Mapped[str | None] = mapped_column(String(30), index=True, nullable=True)
    scenario_key: Mapped[str | None] = mapped_column(String(60), index=True, nullable=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("policies.id"))
    member_id: Mapped[str] = mapped_column(ForeignKey("members.member_id"))
    hospital_id: Mapped[str] = mapped_column(String(20))
    hospital_name: Mapped[str] = mapped_column(String(150))
    requested_procedure: Mapped[str] = mapped_column(String(150))
    requested_amount: Mapped[float] = mapped_column(Float)
    status: Mapped[PreAuthStatus] = mapped_column(Enum(PreAuthStatus))
    approved_amount: Mapped[float] = mapped_column(Float, default=0)
    validity_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    validity_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    linked_claim_id: Mapped[int | None] = mapped_column(ForeignKey("claims.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    delivery_status: Mapped[str | None] = mapped_column(String(80), nullable=True)
    pending_requirement: Mapped[str | None] = mapped_column(Text, nullable=True)
    urgency: Mapped[str | None] = mapped_column(String(40), nullable=True)
    current_stage: Mapped[str | None] = mapped_column(String(120), nullable=True)
    required_actions_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    policy: Mapped["Policy"] = relationship(back_populates="pre_auths")
    member: Mapped["Member"] = relationship(back_populates="pre_auths")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    related_entity_type: Mapped[str] = mapped_column(String(20))
    related_entity_id: Mapped[str] = mapped_column(String(30))
    claim_id: Mapped[int | None] = mapped_column(ForeignKey("claims.id"), nullable=True)
    document_type: Mapped[str] = mapped_column(String(40))
    status: Mapped[DocumentStatus] = mapped_column(Enum(DocumentStatus))
    requested_date: Mapped[date] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    received_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    received_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    requested_by: Mapped[str] = mapped_column(String(40), default="system")
    member_id: Mapped[str] = mapped_column(ForeignKey("members.member_id"))

    claim: Mapped["Claim | None"] = relationship(
        back_populates="documents",
        foreign_keys=[claim_id],
    )


class ClaimQuery(Base):
    __tablename__ = "claim_queries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"))
    query_text: Mapped[str] = mapped_column(Text)
    raised_date: Mapped[date] = mapped_column(Date)
    response_due_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="open")

    claim: Mapped["Claim"] = relationship(back_populates="queries")


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_number: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    member_id: Mapped[str] = mapped_column(ForeignKey("members.member_id"))
    policy_id: Mapped[int | None] = mapped_column(ForeignKey("policies.id"), nullable=True)
    claim_id: Mapped[int | None] = mapped_column(ForeignKey("claims.id"), nullable=True)
    category: Mapped[str] = mapped_column(String(40))
    priority: Mapped[ComplaintPriority] = mapped_column(Enum(ComplaintPriority))
    status: Mapped[ComplaintStatus] = mapped_column(Enum(ComplaintStatus))
    escalation_level: Mapped[str] = mapped_column(String(10), default="L1")
    description: Mapped[str] = mapped_column(Text)
    resolution_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    sla_target_date: Mapped[date] = mapped_column(Date)
    assigned_team: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    member: Mapped["Member"] = relationship(back_populates="complaints")
    policy: Mapped["Policy | None"] = relationship(back_populates="complaints")


class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    member_id: Mapped[str] = mapped_column(ForeignKey("members.member_id"))
    channel: Mapped[InteractionChannel] = mapped_column(Enum(InteractionChannel))
    bot_name: Mapped[str | None] = mapped_column(String(60), nullable=True)
    agent_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    direction: Mapped[str] = mapped_column(String(10), default="inbound")
    intent: Mapped[str | None] = mapped_column(String(60), nullable=True)
    summary: Mapped[str] = mapped_column(Text)
    transcript_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    related_policy_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    related_claim_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    related_complaint_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    sentiment: Mapped[str] = mapped_column(String(20), default="neutral")
    handoff_to: Mapped[str | None] = mapped_column(String(60), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    member: Mapped["Member"] = relationship(back_populates="interactions")
