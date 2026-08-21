"""Validate Cognify workflow JSON files against the shared tool contract."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOT_DIR = ROOT / "cognify" / "bots"
MANIFEST_PATH = ROOT / "cognify" / "tool_manifest.json"
VARIABLE_PATTERN = re.compile(r"{{\s*([A-Za-z_][A-Za-z0-9_]*)")
CRM_REFERENCE_PATTERN = re.compile(r"https?://|localhost|/api/v1", re.IGNORECASE)
NATIVE_TOOLS = {"transfer_to_human", "end_interaction"}


def _walk_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _walk_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_strings(item)


def validate_bot(path: Path, manifest_tools: set[str]) -> list[str]:
    errors: list[str] = []
    try:
        bot = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{path.name}: invalid JSON: {exc}"]

    if bot.get("schemaVersion") != 2:
        errors.append(f"{path.name}: schemaVersion must be 2")

    states = bot.get("states")
    if not isinstance(states, list) or not states:
        return errors + [f"{path.name}: states must be a non-empty list"]

    state_ids = [state.get("id") for state in states]
    if None in state_ids or len(state_ids) != len(set(state_ids)):
        errors.append(f"{path.name}: state IDs must be present and unique")
    if bot.get("initialState") not in state_ids:
        errors.append(f"{path.name}: initialState points to a missing state")

    declared_tools = {tool.get("name") for tool in bot.get("tools", [])}
    if None in declared_tools:
        errors.append(f"{path.name}: every tool declaration needs a name")
    declared_variables = set(bot.get("variables", {}))

    referenced_tools: set[str] = set()
    for state in states:
        for transition in state.get("transitions", []):
            if transition.get("target") not in state_ids:
                errors.append(
                    f"{path.name}: state {state.get('id')} targets missing state {transition.get('target')}"
                )
        for action in state.get("actions", []):
            if action.get("type") == "tool":
                referenced_tools.add(action.get("tool"))
        for instruction in _walk_strings(state.get("instructions", [])):
            if CRM_REFERENCE_PATTERN.search(instruction):
                errors.append(
                    f"{path.name}: state {state.get('id')} embeds a CRM URL or endpoint in conversational instructions"
                )

    missing_tools = referenced_tools - declared_tools
    if missing_tools:
        errors.append(f"{path.name}: referenced tools are undeclared: {sorted(missing_tools)}")
    unknown_crm_tools = (referenced_tools - NATIVE_TOOLS) - manifest_tools
    if unknown_crm_tools:
        errors.append(f"{path.name}: tools are missing from tool_manifest.json: {sorted(unknown_crm_tools)}")
    for required in ("log_interaction", "end_interaction"):
        if required not in referenced_tools:
            errors.append(f"{path.name}: required tool {required} is not used")

    referenced_variables = set()
    for text in _walk_strings(bot):
        referenced_variables.update(VARIABLE_PATTERN.findall(text))
    missing_variables = referenced_variables - declared_variables
    if missing_variables:
        errors.append(f"{path.name}: referenced variables are undeclared: {sorted(missing_variables)}")
    return errors


def validate_all() -> list[str]:
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"tool_manifest.json: invalid or missing: {exc}"]
    manifest_tools = {tool.get("tool_name") for tool in manifest.get("tools", [])}
    errors: list[str] = []
    bot_paths = sorted(BOT_DIR.glob("*.json"))
    if len(bot_paths) != 5:
        errors.append(f"Expected 5 bot JSON files, found {len(bot_paths)}")
    for path in bot_paths:
        errors.extend(validate_bot(path, manifest_tools))
    return errors


def main() -> int:
    errors = validate_all()
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Validated 5 Cognify bot workflows against the shared tool contract.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
