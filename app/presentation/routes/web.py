from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.business.services.services import (
    ClaimService,
    ComplaintService,
    MemberService,
    PolicyService,
)
from app.data.database import get_db

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(tags=["CRM UI"])

DEMO_MEMBERS = [
    {"member_id": "MEM001", "name": "Budi Santoso", "scenario": "Active, no claims · Jakarta"},
    {"member_id": "MEM002", "name": "Siti Aminah", "scenario": "Family floater, settled claim · Bandung"},
    {"member_id": "MEM003", "name": "Agus Wijaya", "scenario": "Cashless claim in progress · Surabaya"},
    {"member_id": "MEM004", "name": "Dewi Lestari", "scenario": "Query raised + pending docs · Jakarta"},
    {"member_id": "MEM005", "name": "Eko Prasetyo", "scenario": "Reimbursement settled w/ deductions · Medan"},
    {"member_id": "MEM006", "name": "Fitri Handayani", "scenario": "Claim rejected (waiting period) · Denpasar"},
    {"member_id": "MEM007", "name": "Hendra Gunawan", "scenario": "Grace period / premium overdue · Semarang"},
    {"member_id": "MEM008", "name": "Indah Permata", "scenario": "Escalated complaint L2 · Yogyakarta"},
    {"member_id": "MEM009", "name": "Joko Nugroho", "scenario": "Group/corporate policy · Jakarta"},
]


@router.get("/ui")
def ui_home(request: Request, q: str | None = None, db: Session = Depends(get_db)):
    results = []
    if q and len(q.strip()) >= 2:
        results = MemberService(db).search(q.strip())
    return templates.TemplateResponse(
        request,
        "home.html",
        {
            "title": "Member Search",
            "query": q or "",
            "results": results,
            "demo_members": DEMO_MEMBERS,
        },
    )


@router.post("/ui/search")
def ui_search(q: str = Form(...)):
    return RedirectResponse(url=f"/ui?q={q.strip()}", status_code=303)


@router.get("/ui/members/{member_id}")
def ui_member_360(request: Request, member_id: str, db: Session = Depends(get_db)):
    view = MemberService(db).get_360(member_id)
    if not view:
        raise HTTPException(status_code=404, detail="Member not found")
    return templates.TemplateResponse(
        request,
        "member_360.html",
        {"title": f"{view.member.full_name} · 360", "view": view},
    )


@router.get("/ui/policies/{policy_number}")
def ui_policy(request: Request, policy_number: str, db: Session = Depends(get_db)):
    policy = PolicyService(db).get_coverage(policy_number)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    hospitals = PolicyService(db).get_hospitals(policy_number)
    return templates.TemplateResponse(
        request,
        "policy.html",
        {"title": f"Policy {policy_number}", "policy": policy, "hospitals": hospitals},
    )


@router.get("/ui/claims/{claim_number}")
def ui_claim(request: Request, claim_number: str, db: Session = Depends(get_db)):
    claim = ClaimService(db).get_by_claim_number(claim_number)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return templates.TemplateResponse(
        request,
        "claim.html",
        {"title": f"Claim {claim_number}", "claim": claim},
    )


@router.get("/ui/members/{member_id}/complaints")
def ui_complaints(request: Request, member_id: str, db: Session = Depends(get_db)):
    member = MemberService(db).get_by_member_id(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    complaints = ComplaintService(db).list_by_member(member_id)
    return templates.TemplateResponse(
        request,
        "complaints.html",
        {
            "title": f"Complaints · {member.full_name}",
            "member": member,
            "complaints": complaints,
        },
    )
