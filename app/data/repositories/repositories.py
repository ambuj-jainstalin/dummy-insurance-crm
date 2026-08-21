from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.data.models.entities import (
    Claim,
    ClaimStatus,
    Complaint,
    Document,
    DocumentStatus,
    Interaction,
    Member,
    NetworkHospital,
    Policy,
    PolicyMember,
    PreAuth,
)


class MemberRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_by_member_id(self, member_id: str) -> Member | None:
        return self.db.query(Member).filter(Member.member_id == member_id).first()

    def find_by_mobile(self, mobile: str) -> Member | None:
        return self.db.query(Member).filter(Member.mobile == mobile).first()

    def find_by_email(self, email: str) -> Member | None:
        return self.db.query(Member).filter(Member.email == email).first()

    def find_by_health_card_number(self, card_number: str) -> Member | None:
        return self.db.query(Member).filter(Member.health_card_number == card_number).first()

    def search(self, query: str) -> list[Member]:
        return (
            self.db.query(Member)
            .filter(
                or_(
                    Member.member_id.ilike(f"%{query}%"),
                    Member.mobile.ilike(f"%{query}%"),
                    Member.full_name.ilike(f"%{query}%"),
                    Member.email.ilike(f"%{query}%"),
                )
            )
            .limit(20)
            .all()
        )

    def get_dependents(self, primary_member_id: str) -> list[Member]:
        return (
            self.db.query(Member)
            .filter(Member.primary_member_id == primary_member_id)
            .all()
        )

    def create(self, member: Member) -> Member:
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member


class PolicyRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_by_policy_number(self, policy_number: str) -> Policy | None:
        return (
            self.db.query(Policy)
            .options(
                joinedload(Policy.benefits),
                joinedload(Policy.utilizations),
                joinedload(Policy.treatments),
                joinedload(Policy.exclusions),
                joinedload(Policy.waiting_periods),
                joinedload(Policy.members).joinedload(PolicyMember.member),
                joinedload(Policy.network_links),
            )
            .filter(Policy.policy_number == policy_number)
            .first()
        )

    def find_by_id(self, policy_id: int) -> Policy | None:
        return (
            self.db.query(Policy)
            .options(
                joinedload(Policy.benefits),
                joinedload(Policy.utilizations),
                joinedload(Policy.treatments),
                joinedload(Policy.exclusions),
                joinedload(Policy.waiting_periods),
                joinedload(Policy.members).joinedload(PolicyMember.member),
            )
            .filter(Policy.id == policy_id)
            .first()
        )

    def find_by_member_id(self, member_id: str) -> list[Policy]:
        return (
            self.db.query(Policy)
            .join(PolicyMember)
            .filter(PolicyMember.member_id == member_id)
            .all()
        )


class ClaimRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_by_claim_number(self, claim_number: str) -> Claim | None:
        return (
            self.db.query(Claim)
            .options(joinedload(Claim.timeline), joinedload(Claim.queries))
            .filter(Claim.claim_number == claim_number)
            .first()
        )

    def find_by_id(self, claim_id: int) -> Claim | None:
        return self.db.query(Claim).filter(Claim.id == claim_id).first()

    def find_by_member_id(self, member_id: str, status: str | None = None) -> list[Claim]:
        query = self.db.query(Claim).filter(Claim.member_id == member_id)
        if status:
            query = query.filter(Claim.status == ClaimStatus(status))
        return query.order_by(Claim.created_at.desc()).all()


class PreAuthRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_by_preauth_number(self, preauth_number: str) -> PreAuth | None:
        return self.db.query(PreAuth).filter(PreAuth.preauth_number == preauth_number).first()

    def find_by_member_id(self, member_id: str) -> list[PreAuth]:
        return (
            self.db.query(PreAuth)
            .filter(PreAuth.member_id == member_id)
            .order_by(PreAuth.id.asc())
            .all()
        )

    def find_for_case(
        self,
        member_id: str,
        scenario_key: str | None = None,
        case_number: str | None = None,
    ) -> PreAuth | None:
        query = self.db.query(PreAuth).filter(PreAuth.member_id == member_id)
        if scenario_key:
            query = query.filter(PreAuth.scenario_key == scenario_key)
        if case_number:
            query = query.filter(PreAuth.case_number == case_number)
        return query.order_by(PreAuth.id.asc()).first()


class DocumentRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_pending_by_member(self, member_id: str) -> list[Document]:
        return (
            self.db.query(Document)
            .filter(Document.member_id == member_id, Document.status == DocumentStatus.PENDING)
            .all()
        )

    def find_by_member(
        self,
        member_id: str,
        case_number: str | None = None,
        claim_number: str | None = None,
    ) -> list[Document]:
        query = self.db.query(Document).filter(Document.member_id == member_id)
        reference = case_number or claim_number
        if reference:
            query = query.filter(Document.related_entity_id == reference)
        return query.order_by(Document.id.asc()).all()

    def find_by_id(self, document_id: int) -> Document | None:
        return self.db.query(Document).filter(Document.id == document_id).first()

    def update(self, document: Document) -> Document:
        self.db.commit()
        self.db.refresh(document)
        return document


class ComplaintRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_by_ticket_number(self, ticket_number: str) -> Complaint | None:
        return self.db.query(Complaint).filter(Complaint.ticket_number == ticket_number).first()

    def find_by_member_id(self, member_id: str) -> list[Complaint]:
        return (
            self.db.query(Complaint)
            .filter(Complaint.member_id == member_id)
            .order_by(Complaint.created_at.desc())
            .all()
        )

    def create(self, complaint: Complaint) -> Complaint:
        self.db.add(complaint)
        self.db.commit()
        self.db.refresh(complaint)
        return complaint


class InteractionRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_by_member_id(self, member_id: str, limit: int = 10) -> list[Interaction]:
        return (
            self.db.query(Interaction)
            .filter(Interaction.member_id == member_id)
            .order_by(Interaction.occurred_at.desc())
            .limit(limit)
            .all()
        )

    def create(self, interaction: Interaction) -> Interaction:
        self.db.add(interaction)
        self.db.commit()
        self.db.refresh(interaction)
        return interaction


class HospitalRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_by_policy(self, policy_id: int, city: str | None = None, cashless: bool | None = None):
        from app.data.models.entities import PolicyNetwork

        query = (
            self.db.query(NetworkHospital)
            .join(PolicyNetwork)
            .filter(PolicyNetwork.policy_id == policy_id)
        )
        if city:
            query = query.filter(NetworkHospital.city.ilike(f"%{city}%"))
        if cashless is not None:
            query = query.filter(NetworkHospital.cashless_enabled == cashless)
        return query.all()

    def find_by_hospital_id(self, hospital_id: str) -> NetworkHospital | None:
        return self.db.query(NetworkHospital).filter(NetworkHospital.hospital_id == hospital_id).first()
