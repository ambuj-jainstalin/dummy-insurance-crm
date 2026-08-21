from app.config import settings


def post_tool(client, name, payload):
    return client.post(f"/api/v1/bot-tools/{name}", json=payload)


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_verify_member_success(client):
    response = post_tool(
        client,
        "verify-member",
        {"member_card_number": "8003456009", "full_name": "Chesly Agatha", "dob": "2020-08-15"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "verified": True,
        "member_id": "MEM010",
        "member_card_number": "8003456009",
        "full_name": "Chesly Agatha",
        "dob": "2020-08-15",
        "status": "active",
    }


def test_verify_member_failure_does_not_leak_identity(client):
    response = post_tool(
        client,
        "verify-member",
        {"member_card_number": "8003456009", "full_name": "Wrong Name", "dob": "2020-08-15"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["verified"] is False
    assert body["member_id"] is None
    assert body["full_name"] is None


def test_gop_approved_scenario(client):
    response = post_tool(client, "gop-status", {"member_id": "MEM010", "scenario_key": "gop_approved"})
    assert response.status_code == 200
    body = response.json()
    assert body["gop_status"] == "approved"
    assert body["approved_at"].endswith("T09:00:00")
    assert body["delivery_status"] == "sent_to_hospital_admissions"


def test_gop_pending_scenario(client):
    response = post_tool(client, "gop-status", {"member_id": "MEM010", "scenario_key": "gop_pending"})
    assert response.status_code == 200
    body = response.json()
    assert body["gop_status"] == "requested"
    assert "Final medical report" in body["pending_requirement"]
    assert body["urgency"] == "urgent_discharge"


def test_active_case_lookup_and_hospital_discrepancy(client):
    response = post_tool(
        client,
        "member-case",
        {"member_id": "MEM010", "scenario_key": "hospital_ultrasound_spt", "hospital_name": "Brawijaya Hospital"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["case_number"] == "AB001"
    assert body["hospital_name"] == "Siloam Hospital Bali"
    assert body["hospital_match"] is False
    assert body["policy_number"] == "POL-GE-CHESLY-001"


def test_received_document_history(client):
    response = post_tool(
        client,
        "document-status",
        {
            "member_card_number": "8003456009",
            "case_number": "AB001",
            "submitted_document_names": ["Additional medical record from Dr Handoyo", "Full blood count", "USG report"],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert [item["document_name"] for item in body["received_documents"]] == [
        "updated_medical_report",
        "laboratory_results",
    ]
    assert body["received_at"].endswith("T10:15:00")
    assert body["case_status"] == "awaiting_assessment"
    assert body["additional_requirements"] == []


def test_pending_document_lookup_and_existing_endpoint(client):
    response = post_tool(client, "pending-documents", {"member_id": "MEM004", "claim_number": "CLM-2025-33456"})
    assert response.status_code == 200
    assert {item["document_name"] for item in response.json()["pending_documents"]} == {
        "discharge_summary",
        "investigation_report",
    }
    old_endpoint = client.get("/api/v1/members/MEM004/documents/pending")
    assert old_endpoint.status_code == 200
    assert len(old_endpoint.json()) == 2


def test_claim_rejection_lookup(client):
    response = post_tool(client, "claim", {"claim_number": "CLM-998823"})
    assert response.status_code == 200
    body = response.json()
    assert body["claim_status"] == "rejected"
    assert "pre-existing" in body["rejection_reason"]
    assert "symptom onset" in body["assessment_notes"]
    assert body["coverage_basis"] == "Pre-existing condition exclusion EX-PED-001"


def test_policy_exclusion_lookup(client):
    response = post_tool(client, "policy-coverage", {"policy_number": "POL-GE-SARAH-001"})
    assert response.status_code == 200
    body = response.json()
    exclusion = next(item for item in body["exclusions"] if item["exclusion_code"] == "EX-PED-001")
    assert "documented symptom onset" in exclusion["description"]
    assert any(item["period_type"] == "pre_existing_disease" for item in body["waiting_periods"])


def test_complaint_escalation_creation(client):
    response = post_tool(
        client,
        "escalations",
        {
            "member_id": "MEM011",
            "policy_number": "POL-GE-SARAH-001",
            "claim_number": "CLM-998823",
            "category": "claim_rejection_review",
            "priority": "high",
            "description": "Caller disputes documented onset and requests manager review.",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["ticket_number"].startswith("TKT")
    assert body["assigned_team"] == "Claims Specialist"
    assert body["priority"] == "high"


def test_interaction_logging(client):
    response = post_tool(
        client,
        "interactions",
        {
            "member_id": "MEM010",
            "bot_name": "test_bot",
            "intent": "test",
            "summary": "Focused interaction logging test.",
            "related_policy_number": "POL-GE-CHESLY-001",
            "sentiment": "neutral",
        },
    )
    assert response.status_code == 201
    assert response.json()["summary"] == "Focused interaction logging test."


def test_member_360_still_works(client):
    response = client.get("/api/v1/members/MEM004/360")
    assert response.status_code == 200
    assert response.json()["member"]["member_id"] == "MEM004"


def test_crm_ui_routes_still_work(client):
    assert client.get("/ui").status_code == 200
    assert client.get("/ui/members/MEM010").status_code == 200


def test_api_key_auth_when_enabled(client, monkeypatch):
    monkeypatch.setattr(settings, "crm_api_key", "test-secret")
    assert client.get("/health").status_code == 200
    assert client.get("/ui").status_code == 200
    assert client.get("/api/v1/members/MEM010").status_code == 401
    assert client.get("/api/v1/members/MEM010", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get("/api/v1/members/MEM010", headers={"X-API-Key": "test-secret"}).status_code == 200
