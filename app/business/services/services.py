from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.data.models.entities import (
    Complaint,
    ComplaintPriority,
    ComplaintStatus,
    DocumentStatus,
    Interaction,
    InteractionChannel,
)
from app.data.repositories.repositories import (
    ClaimRepository,
    ComplaintRepository,
    DocumentRepository,
    HospitalRepository,
    InteractionRepository,
    MemberRepository,
    PolicyRepository,
    PreAuthRepository,
)
from app.presentation.schemas.schemas import (
    ActionItem,
    BotHints,
    ClaimDetail,
    ClaimSummary,
    ComplaintCreate,
    ComplaintOut,
    DependentSummary,
    DocumentOut,
    HospitalOut,
    InteractionCreate,
    InteractionOut,
    Member360Response,
    MemberDetail,
    MemberSummary,
    PolicyDetail,
    PolicySummary,
    PreAuthOut,
)


class MemberService:
    def __init__(self, db: Session):
        self.members = MemberRepository(db)
        self.policies = PolicyRepository(db)
        self.claims = ClaimRepository(db)
        self.documents = DocumentRepository(db)
        self.complaints = ComplaintRepository(db)
        self.interactions = InteractionRepository(db)

    def _to_member_detail(self, member) -> MemberDetail:
        return MemberDetail.model_validate(member)

    def get_by_member_id(self, member_id: str) -> MemberDetail | None:
        member = self.members.find_by_member_id(member_id)
        return self._to_member_detail(member) if member else None

    def get_by_mobile(self, mobile: str) -> MemberDetail | None:
        member = self.members.find_by_mobile(mobile)
        return self._to_member_detail(member) if member else None

    def search(self, query: str) -> list[MemberSummary]:
        return [MemberSummary.model_validate(m) for m in self.members.search(query)]

    def get_360(self, member_id: str) -> Member360Response | None:
        member = self.members.find_by_member_id(member_id)
        if not member:
            return None

        dependents = [
            DependentSummary.model_validate(d)
            for d in self.members.get_dependents(member_id)
        ]
        policies = [
            PolicySummary.model_validate(p)
            for p in self.policies.find_by_member_id(member_id)
        ]
        claims = self.claims.find_by_member_id(member_id)
        open_claims = [
            ClaimSummary.model_validate(c)
            for c in claims
            if c.status.value not in ("settled", "closed", "rejected")
        ]
        pending_docs = [
            DocumentOut.model_validate(d)
            for d in self.documents.find_pending_by_member(member_id)
        ]
        complaints = self.complaints.find_by_member_id(member_id)
        open_complaints = [
            ComplaintOut.model_validate(c)
            for c in complaints
            if c.status.value in ("open", "in_progress", "escalated")
        ]
        interactions = [
            InteractionOut.model_validate(i)
            for i in self.interactions.find_by_member_id(member_id, limit=5)
        ]

        action_items = self._build_action_items(pending_docs, open_claims, policies, open_complaints)
        bot_hints = self._build_bot_hints(open_complaints, pending_docs, open_claims)

        return Member360Response(
            member=self._to_member_detail(member),
            dependents=dependents,
            policies=policies,
            open_claims=open_claims,
            pending_documents=pending_docs,
            open_complaints=open_complaints,
            recent_interactions=interactions,
            action_items=action_items,
            bot_hints=bot_hints,
        )

    def _build_action_items(self, pending_docs, open_claims, policies, open_complaints) -> list[ActionItem]:
        items: list[ActionItem] = []

        for doc in pending_docs:
            items.append(
                ActionItem(
                    type="pending_document",
                    title=f"Submit {doc.document_type.replace('_', ' ').title()}",
                    description=f"Document required for {doc.related_entity_type} {doc.related_entity_id}",
                    due_date=doc.due_date,
                    priority="high" if doc.due_date and doc.due_date <= date.today() else "medium",
                    reference_id=str(doc.id),
                )
            )

        for claim in open_claims:
            if claim.status == "query_raised":
                items.append(
                    ActionItem(
                        type="claim_query",
                        title=f"Respond to query on claim {claim.claim_number}",
                        description=claim.current_stage or "Insurer has raised a query on your claim",
                        due_date=claim.sla_due_date,
                        priority="high",
                        reference_id=claim.claim_number,
                    )
                )

        for policy in policies:
            if policy.premium_payment_status == "overdue":
                items.append(
                    ActionItem(
                        type="premium_overdue",
                        title=f"Premium overdue for policy {policy.policy_number}",
                        description="Pay premium to avoid lapse",
                        priority="critical",
                        reference_id=policy.policy_number,
                    )
                )

        for complaint in open_complaints:
            if complaint.escalation_level != "L1":
                items.append(
                    ActionItem(
                        type="escalated_complaint",
                        title=f"Escalated complaint {complaint.ticket_number}",
                        description=complaint.description[:120],
                        due_date=complaint.sla_target_date,
                        priority="high",
                        reference_id=complaint.ticket_number,
                    )
                )

        return items

    def _build_bot_hints(self, open_complaints, pending_docs, open_claims) -> BotHints:
        hints = BotHints()
        if any(c.escalation_level in ("L2", "L3") for c in open_complaints):
            hints.escalation_recommended = True
            hints.handoff_bot = "complaint_bot"
        elif pending_docs:
            hints.handoff_bot = "document_bot"
            hints.suggested_next_questions = [
                "Would you like to know which documents are pending?",
                "Shall I help you upload the required documents?",
            ]
        elif open_claims:
            hints.handoff_bot = "claims_bot"
            hints.suggested_next_questions = [
                "Would you like a status update on your open claim?",
                "Do you want to know the expected settlement timeline?",
            ]
        else:
            hints.suggested_next_questions = [
                "Would you like to check your policy coverage?",
                "Do you need help finding a network hospital?",
            ]
        return hints


class PolicyService:
    def __init__(self, db: Session):
        self.policies = PolicyRepository(db)
        self.hospitals = HospitalRepository(db)

    def get_by_policy_number(self, policy_number: str) -> PolicyDetail | None:
        policy = self.policies.find_by_policy_number(policy_number)
        if not policy:
            return None
        return self._to_detail(policy)

    def get_coverage(self, policy_number: str) -> PolicyDetail | None:
        return self.get_by_policy_number(policy_number)

    def get_hospitals(
        self, policy_number: str, city: str | None = None, cashless: bool | None = None
    ) -> list[HospitalOut]:
        policy = self.policies.find_by_policy_number(policy_number)
        if not policy:
            return []
        hospitals = self.hospitals.find_by_policy(policy.id, city=city, cashless=cashless)
        return [HospitalOut.model_validate(h) for h in hospitals]

    def _to_detail(self, policy) -> PolicyDetail:
        utilization = policy.utilizations[0] if policy.utilizations else None
        return PolicyDetail(
            policy_number=policy.policy_number,
            product_name=policy.product_name,
            product_code=policy.product_code,
            policy_type=policy.policy_type.value,
            status=policy.status.value,
            start_date=policy.start_date,
            end_date=policy.end_date,
            renewal_date=policy.renewal_date,
            grace_period_end_date=policy.grace_period_end_date,
            original_inception_date=policy.original_inception_date or policy.start_date,
            times_renewed=policy.times_renewed or 0,
            sum_insured=policy.sum_insured,
            premium_amount=policy.premium_amount,
            premium_frequency=policy.premium_frequency.value,
            premium_payment_status=policy.premium_payment_status.value,
            last_premium_paid_date=policy.last_premium_paid_date,
            deductible_amount=policy.deductible_amount,
            co_pay_percent=policy.co_pay_percent,
            co_pay_non_network_percent=policy.co_pay_non_network_percent,
            no_claim_bonus_percent=policy.no_claim_bonus_percent,
            ncb_amount=policy.ncb_amount,
            restoration_benefit=policy.restoration_benefit,
            restoration_limit_percent=policy.restoration_limit_percent,
            geographic_coverage=policy.geographic_coverage,
            tpa_name=policy.tpa_name,
            tpa_id=policy.tpa_id,
            tpa_helpline=policy.tpa_helpline,
            insurer_name=policy.insurer_name,
            agent_name=policy.agent_name,
            agent_contact=policy.agent_contact,
            employer_name=policy.employer_name,
            policy_document_url=policy.policy_document_url,
            benefits=[b for b in policy.benefits],
            utilization=utilization,
            treatments=[t for t in policy.treatments],
            exclusions=[e for e in policy.exclusions],
            waiting_periods=[w for w in policy.waiting_periods],
            covered_members=[pm.member_id for pm in policy.members],
        )


class ClaimService:
    def __init__(self, db: Session):
        self.claims = ClaimRepository(db)
        self.policies = PolicyRepository(db)
        self.pre_auths = PreAuthRepository(db)

    def get_by_claim_number(self, claim_number: str) -> ClaimDetail | None:
        claim = self.claims.find_by_claim_number(claim_number)
        if not claim:
            return None
        policy = self.policies.find_by_id(claim.policy_id)
        detail = ClaimDetail.model_validate(claim)
        detail.policy_number = policy.policy_number if policy else None
        return detail

    def list_by_member(self, member_id: str, status: str | None = None) -> list[ClaimSummary]:
        claims = self.claims.find_by_member_id(member_id, status=status)
        return [ClaimSummary.model_validate(c) for c in claims]

    def list_pre_auths(self, member_id: str) -> list[PreAuthOut]:
        pre_auths = self.pre_auths.find_by_member_id(member_id)
        return [PreAuthOut.model_validate(p) for p in pre_auths]

    def get_pre_auth(self, preauth_number: str) -> PreAuthOut | None:
        pre_auth = self.pre_auths.find_by_preauth_number(preauth_number)
        return PreAuthOut.model_validate(pre_auth) if pre_auth else None


class DocumentService:
    def __init__(self, db: Session):
        self.documents = DocumentRepository(db)

    def list_pending(self, member_id: str) -> list[DocumentOut]:
        docs = self.documents.find_pending_by_member(member_id)
        return [DocumentOut.model_validate(d) for d in docs]

    def list_all(self, member_id: str) -> list[DocumentOut]:
        docs = self.documents.find_by_member(member_id)
        return [DocumentOut.model_validate(d) for d in docs]

    def mark_received(self, document_id: int, file_url: str | None = None) -> DocumentOut | None:
        doc = self.documents.find_by_id(document_id)
        if not doc:
            return None
        doc.status = DocumentStatus.RECEIVED
        doc.received_date = date.today()
        doc.received_at = datetime.utcnow()
        if file_url:
            doc.file_url = file_url
        updated = self.documents.update(doc)
        return DocumentOut.model_validate(updated)


class ComplaintService:
    def __init__(self, db: Session):
        self.complaints = ComplaintRepository(db)
        self.members = MemberRepository(db)
        self.policies = PolicyRepository(db)
        self.claims = ClaimRepository(db)

    def list_by_member(self, member_id: str) -> list[ComplaintOut]:
        complaints = self.complaints.find_by_member_id(member_id)
        return [ComplaintOut.model_validate(c) for c in complaints]

    def get_by_ticket(self, ticket_number: str) -> ComplaintOut | None:
        complaint = self.complaints.find_by_ticket_number(ticket_number)
        return ComplaintOut.model_validate(complaint) if complaint else None

    def create(self, payload: ComplaintCreate) -> ComplaintOut:
        member = self.members.find_by_member_id(payload.member_id)
        if not member:
            raise ValueError("Member not found")

        policy_id = None
        if payload.policy_number:
            policy = self.policies.find_by_policy_number(payload.policy_number)
            policy_id = policy.id if policy else None

        claim_id = None
        if payload.claim_number:
            claim = self.claims.find_by_claim_number(payload.claim_number)
            claim_id = claim.id if claim else None

        ticket_number = f"TKT{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}"
        complaint = Complaint(
            ticket_number=ticket_number,
            member_id=payload.member_id,
            policy_id=policy_id,
            claim_id=claim_id,
            category=payload.category,
            priority=ComplaintPriority(payload.priority),
            status=ComplaintStatus.OPEN,
            escalation_level="L1",
            description=payload.description,
            sla_target_date=date.today() + timedelta(days=3),
            assigned_team=payload.assigned_team or self._assigned_team(payload.category),
        )
        created = self.complaints.create(complaint)
        return ComplaintOut.model_validate(created)

    @staticmethod
    def _assigned_team(category: str) -> str:
        category_key = category.casefold()
        if "claim" in category_key:
            return "Claims Specialist"
        if "gop" in category_key or "discharge" in category_key:
            return "Medical Operations"
        return "Customer Service"


class InteractionService:
    def __init__(self, db: Session):
        self.interactions = InteractionRepository(db)

    def list_by_member(self, member_id: str, limit: int = 10) -> list[InteractionOut]:
        items = self.interactions.find_by_member_id(member_id, limit=limit)
        return [InteractionOut.model_validate(i) for i in items]

    def create(self, payload: InteractionCreate) -> InteractionOut:
        interaction = Interaction(
            member_id=payload.member_id,
            channel=InteractionChannel(payload.channel),
            bot_name=payload.bot_name,
            intent=payload.intent,
            summary=payload.summary,
            transcript_snippet=payload.transcript_snippet,
            related_policy_number=payload.related_policy_number,
            related_claim_number=payload.related_claim_number,
            related_complaint_number=payload.related_complaint_number,
            sentiment=payload.sentiment,
            handoff_to=payload.handoff_to,
        )
        created = self.interactions.create(interaction)
        return InteractionOut.model_validate(created)
