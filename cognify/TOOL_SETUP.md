# Cognify Tool Setup

Configure one stable HTTPS CRM base URL, then create the nine CRM tools below. Do not paste the base URL, authentication, HTTP implementation, or response parsing into conversational prompts.

## Shared connection

- Base URL: the deployed CRM origin, for example `https://crm.example.com`
- Content type: `application/json`
- Optional authentication: add `X-API-Key: <CRM_API_KEY>` when the host configures `CRM_API_KEY`
- Health check: `GET /health` (no API key required)
- Full machine-readable schemas and examples: `cognify/tool_manifest.json`

## CRM tools

| Tool name | Method | Path | Bots |
|---|---|---|---|
| `verify_member` | POST | `/api/v1/bot-tools/verify-member` | 1, 2, 3, 5 |
| `get_gop_status` | POST | `/api/v1/bot-tools/gop-status` | 1, 2, 3 |
| `get_member_case` | POST | `/api/v1/bot-tools/member-case` | 3 |
| `get_document_status` | POST | `/api/v1/bot-tools/document-status` | 4 |
| `get_pending_documents` | POST | `/api/v1/bot-tools/pending-documents` | 4 |
| `get_claim` | POST | `/api/v1/bot-tools/claim` | 5 |
| `get_policy_coverage` | POST | `/api/v1/bot-tools/policy-coverage` | 5 |
| `create_escalation` | POST | `/api/v1/bot-tools/escalations` | 1-5 |
| `log_interaction` | POST | `/api/v1/bot-tools/interactions` | 1-5 |

## Cognify-native tools

`transfer_to_human` and `end_interaction` must be configured as platform-native functions. They are intentionally not CRM endpoints.

## Deterministic GOP demo selection

The caller never speaks a scenario identifier. Configure these values as hidden/static tool inputs:

- Bot 1 `get_gop_status`: `scenario_key = gop_approved`
- Bot 2 `get_gop_status`: `scenario_key = gop_pending`
- Bot 3 `get_gop_status` and `get_member_case`: `scenario_key = hospital_ultrasound_spt`

This prevents the same verified patient identity from producing an ambiguous GOP lookup. Bot 3 also sends the caller-provided `hospital_name`; the response includes `hospital_match`. A false value must route to human support rather than silently reconciling Brawijaya and Siloam.

## Import and validation

1. Configure the nine CRM tools from `tool_manifest.json`.
2. Configure the two Cognify-native tools.
3. Import the five files in `cognify/bots/`.
4. Keep the hidden `scenario_key` defaults supplied in those workflows.
5. Run `python -m scripts.validate_cognify` before importing any edited workflow.

The validator fails for invalid JSON, dangling transitions, missing variables, undeclared tools, manifest mismatches, or CRM URLs/endpoints embedded in conversational instructions.

## Hosting notes

`/health`, `/docs`, and `/ui` remain public even when `CRM_API_KEY` is set. Every `/api/v1` route requires the configured key. Set `CORS_ORIGINS` to a comma-separated allowlist for production; `*` is the development/demo default.

The default SQLite file is suitable for local development. On a hosted container, mount `/app/insurance_crm.db` on persistent storage or set `DATABASE_URL` to a persistent managed database. An ephemeral filesystem loses complaints and interaction logs when the instance restarts.
