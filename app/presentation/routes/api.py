from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.business.services.services import (
    ClaimService,
    ComplaintService,
    DocumentService,
    InteractionService,
    MemberService,
    PolicyService,
)
from app.config import settings
from app.data.database import get_db
from app.presentation.schemas.schemas import (
    ClaimDetail,
    ClaimSummary,
    ComplaintCreate,
    ComplaintOut,
    DocumentOut,
    DocumentUploadRequest,
    HospitalOut,
    InteractionCreate,
    InteractionOut,
    Member360Response,
    MemberDetail,
    MemberSummary,
    MessageResponse,
    PolicyDetail,
    PreAuthOut,
)

router = APIRouter(prefix=settings.api_prefix)


# --- Members ---

@router.get("/members/search", response_model=list[MemberSummary])
def search_members(q: str = Query(..., min_length=2), db: Session = Depends(get_db)):
    return MemberService(db).search(q)


@router.get("/members/by-mobile/{mobile}", response_model=MemberDetail)
def get_member_by_mobile(mobile: str, db: Session = Depends(get_db)):
    member = MemberService(db).get_by_mobile(mobile)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@router.get("/members/{member_id}", response_model=MemberDetail)
def get_member(member_id: str, db: Session = Depends(get_db)):
    member = MemberService(db).get_by_member_id(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@router.get("/members/{member_id}/360", response_model=Member360Response)
def get_member_360(member_id: str, db: Session = Depends(get_db)):
    result = MemberService(db).get_360(member_id)
    if not result:
        raise HTTPException(status_code=404, detail="Member not found")
    return result


# --- Policies ---

@router.get("/policies/{policy_number}", response_model=PolicyDetail)
def get_policy(policy_number: str, db: Session = Depends(get_db)):
    policy = PolicyService(db).get_by_policy_number(policy_number)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return policy


@router.get("/policies/{policy_number}/coverage", response_model=PolicyDetail)
def get_policy_coverage(policy_number: str, db: Session = Depends(get_db)):
    policy = PolicyService(db).get_coverage(policy_number)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return policy


@router.get("/policies/{policy_number}/hospitals", response_model=list[HospitalOut])
def get_policy_hospitals(
    policy_number: str,
    city: str | None = None,
    cashless: bool | None = None,
    db: Session = Depends(get_db),
):
    policy = PolicyService(db).get_by_policy_number(policy_number)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return PolicyService(db).get_hospitals(policy_number, city=city, cashless=cashless)


# --- Claims ---

@router.get("/claims/{claim_number}", response_model=ClaimDetail)
def get_claim(claim_number: str, db: Session = Depends(get_db)):
    claim = ClaimService(db).get_by_claim_number(claim_number)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return claim


@router.get("/members/{member_id}/claims", response_model=list[ClaimSummary])
def list_member_claims(
    member_id: str,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    return ClaimService(db).list_by_member(member_id, status=status)


@router.get("/preauth/{preauth_number}", response_model=PreAuthOut)
def get_preauth(preauth_number: str, db: Session = Depends(get_db)):
    preauth = ClaimService(db).get_pre_auth(preauth_number)
    if not preauth:
        raise HTTPException(status_code=404, detail="Pre-authorization not found")
    return preauth


@router.get("/members/{member_id}/preauth", response_model=list[PreAuthOut])
def list_member_preauth(member_id: str, db: Session = Depends(get_db)):
    return ClaimService(db).list_pre_auths(member_id)


# --- Documents ---

@router.get("/members/{member_id}/documents/pending", response_model=list[DocumentOut])
def list_pending_documents(member_id: str, db: Session = Depends(get_db)):
    return DocumentService(db).list_pending(member_id)


@router.get("/members/{member_id}/documents", response_model=list[DocumentOut])
def list_documents(member_id: str, db: Session = Depends(get_db)):
    return DocumentService(db).list_all(member_id)


@router.post("/documents/{document_id}/upload", response_model=DocumentOut)
def upload_document(document_id: int, payload: DocumentUploadRequest, db: Session = Depends(get_db)):
    doc = DocumentService(db).mark_received(document_id, file_url=payload.file_url)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


# --- Complaints ---

@router.get("/members/{member_id}/complaints", response_model=list[ComplaintOut])
def list_complaints(member_id: str, db: Session = Depends(get_db)):
    return ComplaintService(db).list_by_member(member_id)


@router.get("/complaints/{ticket_number}", response_model=ComplaintOut)
def get_complaint(ticket_number: str, db: Session = Depends(get_db)):
    complaint = ComplaintService(db).get_by_ticket(ticket_number)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    return complaint


@router.post("/complaints", response_model=ComplaintOut, status_code=201)
def create_complaint(payload: ComplaintCreate, db: Session = Depends(get_db)):
    try:
        return ComplaintService(db).create(payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# --- Interactions ---

@router.get("/members/{member_id}/interactions", response_model=list[InteractionOut])
def list_interactions(
    member_id: str,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    return InteractionService(db).list_by_member(member_id, limit=limit)


@router.post("/interactions", response_model=InteractionOut, status_code=201)
def log_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    return InteractionService(db).create(payload)
