def tool(client, name, payload):
    response = client.post(f"/api/v1/bot-tools/{name}", json=payload)
    assert response.status_code in (200, 201), response.text
    return response.json()


def verify_chesly(client):
    return tool(
        client,
        "verify-member",
        {"member_card_number": "8003456009", "full_name": "Chesly Agatha", "dob": "2020-08-15"},
    )


def test_scenario_1_gop_admission_sequence(client):
    verified = verify_chesly(client)
    gop = tool(client, "gop-status", {"member_id": verified["member_id"], "scenario_key": "gop_approved"})
    logged = tool(client, "interactions", {"member_id": verified["member_id"], "bot_name": "bot_1", "intent": "gop_status", "summary": f"Reported {gop['gop_status']} GOP and delivery status."})
    assert gop["gop_status"] == "approved"
    assert logged["intent"] == "gop_status"


def test_scenario_2_pending_gop_escalation_sequence(client):
    verified = verify_chesly(client)
    gop = tool(client, "gop-status", {"member_id": verified["member_id"], "scenario_key": "gop_pending"})
    escalation = tool(client, "escalations", {"member_id": verified["member_id"], "policy_number": "POL-GE-CHESLY-001", "category": "urgent_discharge_gop_discrepancy", "priority": "critical", "description": f"Hospital says all documents submitted; CRM says {gop['pending_requirement']}. Urgent discharge.", "assigned_team": "Medical Operations"})
    tool(client, "interactions", {"member_id": verified["member_id"], "bot_name": "bot_2", "intent": "urgent_discharge_escalation", "summary": "Transferred with verification and discrepancy context.", "related_complaint_number": escalation["ticket_number"], "handoff_to": "Medical Operations"})
    assert gop["gop_status"] == "requested"
    assert escalation["assigned_team"] == "Medical Operations"


def test_scenario_3_ultrasound_spt_sequence(client):
    verified = verify_chesly(client)
    case = tool(client, "member-case", {"member_id": verified["member_id"], "hospital_name": "Brawijaya Hospital", "scenario_key": "hospital_ultrasound_spt"})
    gop = tool(client, "gop-status", {"member_id": verified["member_id"], "hospital_name": "Brawijaya Hospital", "scenario_key": "hospital_ultrasound_spt"})
    assert case["hospital_match"] is False
    assert gop["required_actions"] == [
        "Submit the SPT Form from the Hospital Portal",
        "Include the clinical indication",
        "Include the estimated procedure cost",
        "Upload the form under the existing patient case",
    ]


def test_scenario_4_document_receipt_sequence(client):
    status = tool(client, "document-status", {"member_card_number": "8003456009", "case_number": "AB001", "submitted_document_names": ["Additional medical record from Dr Handoyo", "Full blood count", "USG report"], "submitted_at": "2026-08-21T10:00:00"})
    pending = tool(client, "pending-documents", {"member_card_number": "8003456009", "case_number": "AB001"})
    tool(client, "interactions", {"member_id": status["member_id"], "bot_name": "bot_4", "intent": "document_receipt_status", "summary": "Reported only CRM-recorded received documents and assessment state."})
    assert len(status["received_documents"]) == 2
    assert pending["pending_documents"] == []
    assert status["case_status"] == "awaiting_assessment"


def test_scenario_5_claim_rejection_escalation_sequence(client):
    verified = tool(client, "verify-member", {"claim_number": "CLM-998823", "full_name": "Sarah J", "dob": "1985-05-12"})
    claim = tool(client, "claim", {"claim_number": "CLM-998823"})
    coverage = tool(client, "policy-coverage", {"policy_number": claim["policy_number"]})
    escalation = tool(client, "escalations", {"member_id": verified["member_id"], "policy_number": claim["policy_number"], "claim_number": claim["claim_number"], "category": "claim_rejection_review", "priority": "high", "description": "Caller disputes pre-existing classification and requests review.", "assigned_team": "Claims Specialist"})
    tool(client, "interactions", {"member_id": verified["member_id"], "bot_name": "bot_5", "intent": "claim_rejection_escalation", "summary": "Transferred claim dispute with complete CRM context.", "related_policy_number": claim["policy_number"], "related_claim_number": claim["claim_number"], "related_complaint_number": escalation["ticket_number"], "handoff_to": "Claims Specialist"})
    assert claim["claim_status"] == "rejected"
    assert any(item["exclusion_code"] == "EX-PED-001" for item in coverage["exclusions"])
    assert escalation["assigned_team"] == "Claims Specialist"
