import json

from sqlalchemy.orm import Session

from app.business.services.services import (
    ClaimService,
    ComplaintService,
    InteractionService,
    PolicyService,
)
from app.data.repositories.repositories import (
    ClaimRepository,
    DocumentRepository,
    MemberRepository,
    PolicyRepository,
    PreAuthRepository,
)
from app.presentation.schemas.bot_tools import (
    CaseLookupRequest,
    ClaimLookupRequest,
    ClaimToolResponse,
    CoverageExclusion,
    CoverageWaitingPeriod,
    DocumentStatusRequest,
    DocumentStatusResponse,
    EscalationRequest,
    EscalationResponse,
    GOPStatusResponse,
    MemberCaseResponse,
    PendingDocumentRequirement,
    PendingDocumentsRequest,
    PendingDocumentsResponse,
    PolicyCoverageRequest,
    PolicyCoverageResponse,
    ReceivedDocument,
    VerifyMemberRequest,
    VerifyMemberResponse,
)
from app.presentation.schemas.schemas import ComplaintCreate, InteractionCreate, InteractionOut


class BotToolService:
    def __init__(self, db: Session):
        self.members = MemberRepository(db)
        self.claims = ClaimRepository(db)
        self.policies = PolicyRepository(db)
        self.pre_auths = PreAuthRepository(db)
        self.documents = DocumentRepository(db)
        self.claim_service = ClaimService(db)
        self.policy_service = PolicyService(db)
        self.complaint_service = ComplaintService(db)
        self.interaction_service = InteractionService(db)

    def verify_member(self, payload: VerifyMemberRequest) -> VerifyMemberResponse:
        member = None
        if payload.member_card_number:
            member = self.members.find_by_health_card_number(payload.member_card_number)
        elif payload.claim_number:
            claim = self.claims.find_by_claim_number(payload.claim_number)
            member = self.members.find_by_member_id(claim.member_id) if claim else None

        if not member:
            return VerifyMemberResponse(verified=False)

        supplied_name = " ".join(payload.full_name.split()).casefold()
        stored_name = " ".join(member.full_name.split()).casefold()
        card_matches = not payload.member_card_number or member.health_card_number == payload.member_card_number
        verified = card_matches and supplied_name == stored_name and payload.dob == member.dob
        if not verified:
            return VerifyMemberResponse(verified=False)

        return VerifyMemberResponse(
            verified=True,
            member_id=member.member_id,
            member_card_number=member.health_card_number,
            full_name=member.full_name,
            dob=member.dob,
            status=member.status.value,
        )

    def get_gop_status(self, payload: CaseLookupRequest) -> GOPStatusResponse | None:
        preauth = self._find_case(payload)
        if not preauth:
            return None
        return GOPStatusResponse(
            member_id=preauth.member_id,
            case_number=preauth.case_number,
            preauth_number=preauth.preauth_number,
            gop_status=preauth.status.value,
            hospital_name=preauth.hospital_name,
            hospital_match=self._hospital_match(payload.hospital_name, preauth.hospital_name),
            requested_procedure=preauth.requested_procedure,
            approved_at=preauth.approved_at,
            delivery_status=preauth.delivery_status,
            pending_requirement=preauth.pending_requirement,
            urgency=preauth.urgency,
            current_stage=preauth.current_stage,
            required_actions=json.loads(preauth.required_actions_json or "[]"),
        )

    def get_member_case(self, payload: CaseLookupRequest) -> MemberCaseResponse | None:
        preauth = self._find_case(payload)
        if not preauth:
            return None
        policy = self.policies.find_by_id(preauth.policy_id)
        claim = self.claims.find_by_id(preauth.linked_claim_id) if preauth.linked_claim_id else None
        if not policy:
            return None
        current_stage = (
            preauth.current_stage
            or (claim.current_stage if claim else None)
            or (claim.status.value if claim else preauth.status.value)
        )
        return MemberCaseResponse(
            member_id=preauth.member_id,
            case_number=preauth.case_number,
            hospital_name=preauth.hospital_name,
            hospital_match=self._hospital_match(payload.hospital_name, preauth.hospital_name),
            policy_number=policy.policy_number,
            claim_number=claim.claim_number if claim else None,
            preauth_number=preauth.preauth_number,
            case_status=claim.status.value if claim else preauth.status.value,
            gop_status=preauth.status.value,
            current_stage=current_stage,
        )

    def get_document_status(self, payload: DocumentStatusRequest) -> DocumentStatusResponse | None:
        member_id = self._resolve_member_id(payload.member_id, payload.member_card_number)
        if not member_id:
            return None
        docs = self.documents.find_by_member(
            member_id,
            case_number=payload.case_number,
            claim_number=payload.claim_number,
        )
        received = [
            ReceivedDocument(
                document_name=doc.document_type,
                status=doc.status.value,
                received_at=doc.received_at,
            )
            for doc in docs
            if doc.status.value in ("received", "verified")
        ]
        pending = [doc.document_type for doc in docs if doc.status.value == "pending"]
        received_times = [doc.received_at for doc in docs if doc.received_at]
        if pending:
            case_status = "awaiting_documents"
        elif received:
            case_status = "awaiting_assessment"
        else:
            case_status = "no_documents_recorded"
        return DocumentStatusResponse(
            member_id=member_id,
            case_number=payload.case_number,
            claim_number=payload.claim_number,
            received_documents=received,
            received_at=max(received_times) if received_times else None,
            pending_documents=pending,
            case_status=case_status,
            additional_requirements=pending,
        )

    def get_pending_documents(self, payload: PendingDocumentsRequest) -> PendingDocumentsResponse | None:
        member_id = self._resolve_member_id(payload.member_id, payload.member_card_number)
        if not member_id:
            return None
        docs = self.documents.find_by_member(
            member_id,
            case_number=payload.case_number,
            claim_number=payload.claim_number,
        )
        pending = [
            PendingDocumentRequirement(
                document_id=doc.id,
                document_name=doc.document_type,
                related_entity_type=doc.related_entity_type,
                related_entity_id=doc.related_entity_id,
                due_date=doc.due_date,
                requested_by=doc.requested_by,
            )
            for doc in docs
            if doc.status.value == "pending"
        ]
        return PendingDocumentsResponse(member_id=member_id, pending_documents=pending)

    def get_claim(self, payload: ClaimLookupRequest) -> ClaimToolResponse | None:
        claim = self.claim_service.get_by_claim_number(payload.claim_number)
        if not claim:
            return None
        return ClaimToolResponse(
            claim_number=claim.claim_number,
            member_id=claim.member_id,
            policy_number=claim.policy_number,
            claim_status=claim.status,
            hospital_name=claim.hospital_name,
            diagnosis=claim.diagnosis,
            procedure_name=claim.procedure_name,
            rejection_reason=claim.rejection_reason or claim.deduction_reasons,
            assessment_notes=claim.assessment_notes,
            coverage_basis=claim.coverage_basis,
            current_stage=claim.current_stage,
        )

    def get_policy_coverage(self, payload: PolicyCoverageRequest) -> PolicyCoverageResponse | None:
        policy = self.policy_service.get_coverage(payload.policy_number)
        if not policy:
            return None
        return PolicyCoverageResponse(
            policy_number=policy.policy_number,
            policy_status=policy.status,
            start_date=policy.start_date,
            end_date=policy.end_date,
            exclusions=[CoverageExclusion(**item.model_dump()) for item in policy.exclusions],
            waiting_periods=[CoverageWaitingPeriod(**item.model_dump()) for item in policy.waiting_periods],
        )

    def create_escalation(self, payload: EscalationRequest) -> EscalationResponse:
        complaint = self.complaint_service.create(
            ComplaintCreate(
                member_id=payload.member_id,
                policy_number=payload.policy_number,
                claim_number=payload.claim_number,
                category=payload.category,
                priority=payload.priority,
                description=payload.description,
                assigned_team=payload.assigned_team,
            )
        )
        return EscalationResponse(
            ticket_number=complaint.ticket_number,
            status=complaint.status,
            assigned_team=complaint.assigned_team,
            priority=complaint.priority,
            created_at=complaint.created_at,
        )

    def log_interaction(self, payload: InteractionCreate) -> InteractionOut:
        return self.interaction_service.create(payload)

    def _find_case(self, payload: CaseLookupRequest):
        if not self.members.find_by_member_id(payload.member_id):
            return None
        return self.pre_auths.find_for_case(
            payload.member_id,
            scenario_key=payload.scenario_key,
            case_number=payload.case_number,
        )

    def _resolve_member_id(self, member_id: str | None, card_number: str | None) -> str | None:
        if member_id:
            return member_id if self.members.find_by_member_id(member_id) else None
        member = self.members.find_by_health_card_number(card_number) if card_number else None
        return member.member_id if member else None

    @staticmethod
    def _hospital_match(supplied: str | None, stored: str) -> bool | None:
        if not supplied:
            return None
        return supplied.strip().casefold() == stored.strip().casefold()
