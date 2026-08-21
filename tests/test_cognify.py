import json
from pathlib import Path

from scripts.validate_cognify import ROOT, validate_all


EXPECTED_CRM_TOOLS = {
    "verify_member",
    "get_gop_status",
    "get_member_case",
    "get_document_status",
    "get_pending_documents",
    "get_claim",
    "get_policy_coverage",
    "create_escalation",
    "log_interaction",
}


def test_all_five_cognify_jsons_pass_structural_validation():
    assert validate_all() == []


def test_tool_manifest_contains_exact_crm_contract():
    manifest = json.loads((ROOT / "cognify" / "tool_manifest.json").read_text(encoding="utf-8"))
    assert {tool["tool_name"] for tool in manifest["tools"]} == EXPECTED_CRM_TOOLS
    assert {tool["tool_name"] for tool in manifest["native_tools"]} == {
        "transfer_to_human",
        "end_interaction",
    }


def test_no_bot_contains_a_crm_url():
    for path in Path(ROOT / "cognify" / "bots").glob("*.json"):
        text = path.read_text(encoding="utf-8").casefold()
        assert "http://" not in text
        assert "https://" not in text
        assert "/api/v1" not in text
