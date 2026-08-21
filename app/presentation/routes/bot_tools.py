from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.business.services.bot_tools import BotToolService
from app.config import settings
from app.data.database import get_db
from app.presentation.schemas.bot_tools import (
    CaseLookupRequest,
    ClaimLookupRequest,
    ClaimToolResponse,
    DocumentStatusRequest,
    DocumentStatusResponse,
    EscalationRequest,
    EscalationResponse,
    GOPStatusResponse,
    MemberCaseResponse,
    PendingDocumentsRequest,
    PendingDocumentsResponse,
    PolicyCoverageRequest,
    PolicyCoverageResponse,
    VerifyMemberRequest,
    VerifyMemberResponse,
)
from app.presentation.schemas.schemas import InteractionCreate, InteractionOut

router = APIRouter(prefix=f"{settings.api_prefix}/bot-tools", tags=["Cognify Bot Tools"])


@router.post("/verify-member", response_model=VerifyMemberResponse)
def verify_member(payload: VerifyMemberRequest, db: Session = Depends(get_db)):
    return BotToolService(db).verify_member(payload)


@router.post("/gop-status", response_model=GOPStatusResponse)
def get_gop_status(payload: CaseLookupRequest, db: Session = Depends(get_db)):
    result = BotToolService(db).get_gop_status(payload)
    if not result:
        raise HTTPException(status_code=404, detail="GOP case not found")
    return result


@router.post("/member-case", response_model=MemberCaseResponse)
def get_member_case(payload: CaseLookupRequest, db: Session = Depends(get_db)):
    result = BotToolService(db).get_member_case(payload)
    if not result:
        raise HTTPException(status_code=404, detail="Member case not found")
    return result


@router.post("/document-status", response_model=DocumentStatusResponse)
def get_document_status(payload: DocumentStatusRequest, db: Session = Depends(get_db)):
    result = BotToolService(db).get_document_status(payload)
    if not result:
        raise HTTPException(status_code=404, detail="Member or document case not found")
    return result


@router.post("/pending-documents", response_model=PendingDocumentsResponse)
def get_pending_documents(payload: PendingDocumentsRequest, db: Session = Depends(get_db)):
    result = BotToolService(db).get_pending_documents(payload)
    if not result:
        raise HTTPException(status_code=404, detail="Member not found")
    return result


@router.post("/claim", response_model=ClaimToolResponse)
def get_claim(payload: ClaimLookupRequest, db: Session = Depends(get_db)):
    result = BotToolService(db).get_claim(payload)
    if not result:
        raise HTTPException(status_code=404, detail="Claim not found")
    return result


@router.post("/policy-coverage", response_model=PolicyCoverageResponse)
def get_policy_coverage(payload: PolicyCoverageRequest, db: Session = Depends(get_db)):
    result = BotToolService(db).get_policy_coverage(payload)
    if not result:
        raise HTTPException(status_code=404, detail="Policy not found")
    return result


@router.post("/escalations", response_model=EscalationResponse, status_code=201)
def create_escalation(payload: EscalationRequest, db: Session = Depends(get_db)):
    try:
        return BotToolService(db).create_escalation(payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/interactions", response_model=InteractionOut, status_code=201)
def log_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    return BotToolService(db).log_interaction(payload)
