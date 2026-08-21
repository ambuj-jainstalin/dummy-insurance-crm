# Insurance CRM Mock API

Mock medical insurance CRM backend for the **Global Excel Indonesia 5-bot demo**.

## Global Excel Cognify Integration

```text
CRM -> stable HTTPS API -> Cognify Tools -> 5 Bot Workflows
```

One shared CRM serves these tools: `verify_member`, `get_gop_status`, `get_member_case`, `get_document_status`, `get_pending_documents`, `get_claim`, `get_policy_coverage`, `create_escalation`, and `log_interaction`. `transfer_to_human` and `end_interaction` are Cognify-native.

The five workflows are GOP admission/discharge status, pending GOP smart escalation, hospital ultrasound/SPT, document receipt confirmation, and claim rejection explanation/escalation. Tool schemas and examples are in `cognify/tool_manifest.json`; copy-paste setup is in `cognify/TOOL_SETUP.md`.

```bash
pip install -r requirements.txt
python -m scripts.seed_db
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Docker:

```bash
docker build -t global-excel-crm .
docker run --name global-excel-crm -p 8000:8000 --env-file .env -v crm-data:/app/data global-excel-crm
```

For volume-backed SQLite, set `DATABASE_URL=sqlite:////app/data/insurance_crm.db`. The container seeds only when the database has no member table. For hosted demos, set `CRM_API_KEY` and send it as `X-API-Key`; set `CORS_ORIGINS` to a comma-separated production allowlist. `/health`, `/docs`, and `/ui` remain public. Do not use ephemeral container storage for interaction and escalation persistence.

## Architecture (3-Tier)

```
┌─────────────────────────────────────────────────────────┐
│  PRESENTATION TIER                                      │
│  FastAPI routes + Pydantic schemas                      │
│  /app/presentation/routes/api.py                        │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│  BUSINESS LOGIC TIER                                    │
│  Services (MemberService, PolicyService, etc.)          │
│  /app/business/services/services.py                     │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│  DATA ACCESS TIER                                       │
│  Repositories + SQLAlchemy models + SQLite              │
│  /app/data/repositories/  /app/data/models/           │
└─────────────────────────────────────────────────────────┘
```

## Quick Start

```bash
cd insurance-crm-mock
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.seed_db
uvicorn app.main:app --reload --port 8000
```

- **CRM UI:** http://localhost:8000/ui
- **API Docs:** http://localhost:8000/docs
- **Health:** http://localhost:8000/health

## Demo Members (Indonesia)

| Member ID | Name | Mobile | City | Scenario |
|-----------|------|--------|------|----------|
| MEM001 | Budi Santoso | 081234567890 | Jakarta | Active, no claims |
| MEM002 | Siti Aminah | 081234567891 | Bandung | Family floater, settled claim |
| MEM003 | Agus Wijaya | 081234567892 | Surabaya | Cashless claim in progress |
| MEM004 | Dewi Lestari | 081234567893 | Jakarta | Query raised + pending docs |
| MEM005 | Eko Prasetyo | 081234567894 | Medan | Reimbursement settled w/ deductions |
| MEM006 | Fitri Handayani | 081234567895 | Denpasar | Claim rejected (waiting period) |
| MEM007 | Hendra Gunawan | 081234567896 | Semarang | Grace period / premium overdue |
| MEM008 | Indah Permata | 081234567897 | Yogyakarta | Escalated complaint L2 |
| MEM009 | Joko Nugroho | 081234567898 | Jakarta | Group/corporate policy |

Amounts are in **IDR (Rp)**. Insurer: Global Excel Indonesia. TPAs: AdMedika / Garda Medika.

## Key API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/members/{member_id}/360` | Full member view for bots |
| GET | `/api/v1/members/by-mobile/{mobile}` | Lookup by mobile |
| GET | `/api/v1/members/search?q=` | Search members |
| GET | `/api/v1/policies/{policy_number}` | Policy with coverage & limits |
| GET | `/api/v1/policies/{policy_number}/coverage` | Benefits & utilization |
| GET | `/api/v1/policies/{policy_number}/hospitals` | Network hospitals |
| GET | `/api/v1/claims/{claim_number}` | Claim detail + timeline |
| GET | `/api/v1/members/{member_id}/claims` | Member claims list |
| GET | `/api/v1/preauth/{preauth_number}` | Pre-authorization status |
| GET | `/api/v1/members/{member_id}/documents/pending` | Pending documents |
| GET | `/api/v1/members/{member_id}/complaints` | Complaints list |
| GET | `/api/v1/complaints/{ticket_number}` | Complaint detail |
| GET | `/api/v1/members/{member_id}/interactions` | Interaction history |
| POST | `/api/v1/interactions` | Log bot interaction |
| POST | `/api/v1/complaints` | Create complaint |
| POST | `/api/v1/documents/{id}/upload` | Mock document upload |

## Bot Integration Notes

1. Start with **Member 360** (`/members/{id}/360`) — returns `action_items` and `bot_hints`
2. Never invent data — only cite API response fields
3. Use `bot_hints.handoff_bot` for cross-bot routing
4. Log every conversation via `POST /interactions`

## CRM Web UI

Browse members and drill into 360 views, policies, claims, and complaints:

| Path | Page |
|------|------|
| `/ui` | Member search + demo roster |
| `/ui/members/{member_id}` | Member 360 |
| `/ui/policies/{policy_number}` | Policy coverage |
| `/ui/claims/{claim_number}` | Claim detail + timeline |
| `/ui/members/{member_id}/complaints` | Complaints list |

## Example Calls

```bash
# Member 360 view (Dewi Lestari — query + pending docs)
curl http://localhost:8000/api/v1/members/MEM004/360

# Policy coverage — MEM004
curl http://localhost:8000/api/v1/policies/POL-HS-2023-078/coverage

# Family floater coverage — MEM002 (Bandung)
curl http://localhost:8000/api/v1/policies/POL-HS-2023-045/coverage

# Network hospitals in Jakarta
curl "http://localhost:8000/api/v1/policies/POL-HS-2024-001/hospitals?city=Jakarta&cashless=true"

# Claim with timeline
curl http://localhost:8000/api/v1/claims/CLM-2025-33456

# Log bot interaction
curl -X POST http://localhost:8000/api/v1/interactions \
  -H "Content-Type: application/json" \
  -d '{"member_id":"MEM001","bot_name":"policy_bot","summary":"Checked room rent limit","intent":"coverage_check"}'
```
