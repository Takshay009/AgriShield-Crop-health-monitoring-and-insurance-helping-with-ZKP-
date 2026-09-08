# FarmerPulse — Code Review (Senior Dev Pass)

Date: 2026-09-08
Scope: backend/ (FastAPI), `main.py`, `services/`, diagnosis/whatsapp/rsk/nft/scheduler, models/auth.
Tone: lazy senior dev. No praise. Only signal.

## TL;DR
Too much theater for too little logic. ZK proofs for an `if score >= 60`, pandas for 7 numbers, 20 adapter classes for hardcoded dicts, torch installed to run a hash function. Core insurance path (`verify_zk_proof`) fails open. Fix bugs first, delete the rest.

## Overengineering Hall of Fame

### 1. ZK Groth16 to check `risk >= 60` — `backend/services/core.py:55`
Spawns `snarkjs groth16 fullprove` via subprocess, writes temp files into `circuits/`, falls back to a hardcoded mock on any error. This is an integer comparison. Delete `circuits/` binaries (`.ptau/.zkey/.r1cs` should never be committed), replace with `is_eligible = risk_probability >= 0.6`.

### 2. pandas/numpy for 7-element lists — `backend/services/water_risk_service.py:53`
`pd.Series(...).sum()/.mean()`, `np.sqrt`, groupby-cumsum to count dry days. Pure-python `sum()/len()` does it in 5 lines with zero heavy deps. Weights sum to 1.2, so the "vectorized science" doesn't even normalize.

### 3. 20-class Adapter Pattern for demo data — `backend/services/land_records.py:1-572`
`LandRecordAdapter` + 20 state subclasses, 10 of which are just `_unavailable_message()` strings. Underneath: hardcoded `DEMO_RECORDS` dicts. Collapse to one `dict[state -> records]` + single `lookup()`.

### 4. Triple diagnosis stack — `backend/diagnosis_service.py:162-403`
Gemini Vision → ResNet18 → hash-based `_mock_classify()` + 150 lines of hardcoded 5-language disease strings + in-memory `LATEST_FARM_DIAGNOSIS` dict lost on restart. Pick one real path. The mock returns fake precision (`0.82 + hash%16/100`), which is dishonest — return fixed low confidence + `needs_escalation=true`.

### 5. WhatsApp "replaces keyword matching" with keyword matching — `backend/whatsapp_ai_service.py:288`
Docstring claims LLM replacement, then 65-line `if "weather" in prompt / if "urea" in prompt` fallback in 5 languages. Plus unbounded in-memory `_whatsapp_conversations` list and a JSON language file re-read on every message. Require `GROQ_API_KEY`, store language/conversations in DB.

### 6. SVG renamed to NFT — `backend/nft_service.py:5`
Writes a gradient SVG to `data/nfts/` and returns `/nfts/xxx.svg`. No mint, no chain, no tokenId. Rename to `badge_svg/` before someone demos this to an insurer.

### 7. Heavy deps installed to be mocked — `backend/requirements.txt:1`
`torch`, `torchvision`, `faster-whisper`, `gTTS` installed always, but `.env.example` sets `USE_MOCK_*=true` by default. Move to `requirements-ml.txt` / extras so backend boots in seconds, not minutes.

### 8. 694-line god-file — `backend/main.py:1-694`
All routes inline, only `water_risk` got an APIRouter. Split into `routers/auth.py, farms.py, claims.py, advisory.py, webhooks.py`.

## Bugs (fix now)

| Location | Severity | Problem | Fix |
|---|---|---|---|
| `services/core.py:143` | bug | `verify_zk_proof` returns `True` on exception/fallback — fails open, claim fraud | Return `False` on error, never mock-verify |
| `services/blockchain.py:18` | bug | Returns `""` on Web3 failure, looks like logged tx | Return `None` / raise, don't persist empty hash |
| `services/core.py:111` | bug | `USE_MOCK_CHAIN` defined but `log_to_blockchain()` ignores it | Wire flag or delete it |
| `rsk_escalation_service.py:159` | bug | `user.phone` accessed but `User` model has no `phone` column | Add column or drop SMS loop |
| `whatsapp_ai_service.py:404` | bug | Photo diagnosis hardcodes `crop_type="Paddy"` | Pass `farm.crop_type` |
| `whatsapp_ai_service.py:88` | bug | `get_user_language()` re-reads file every message, ignores `_user_languages` cache | Use cache or DB column |
| `main.py:28` | bug | `run_migrations()` swallows all ALTER errors with bare `pass` | Check `PRAGMA table_info` first |
| `models.py:22` | bug | All numerics (`lat/lng/ndvi/risk`) stored as `String`, `float()` spam everywhere | Migrate to `Float` |

## Risks

| Location | Problem | Fix |
|---|---|---|
| `main.py:51` | `start_scheduler()` on import + N+1 weather API calls for all farms every 24h | Opt-in cron / worker, not import side-effect |
| `diagnosis_service.py:25` | `LATEST_FARM_DIAGNOSIS` in-memory, no lock, lost on restart | Persist latest severity on `FarmMetric` |
| `whatsapp_ai_service.py:41` | Unbounded `_whatsapp_conversations` list grows forever | Cap / persist to DB with TTL |
| `auth.py:13` | Comment says role `'admin'`, guard checks `insurance_admin` | Unify role names, seed admin via script |

## Nits / Questions

| Location | Problem | Fix |
|---|---|---|
| `routers/water_risk.py:16` | Weights sum to 1.2, composite score is arbitrary | Normalize to 1.0 or document |
| `rsk_escalation_service.py:12` | `should_escalate()` ignores `severity=high` when `confidence>=0.85` | Escalate on all `high` |
| `diagnosis_service.py:388` | Fake confidence `0.82-0.97` from sha256 | Return honest `0.5` + escalate |

## What I'd delete this week
1. `circuits/` binaries + snarkjs subprocess → 3-line threshold check.
2. `pandas/numpy` from water-risk → stdlib.
3. 20 land-record adapters → 1 dict.
4. WhatsApp keyword fallback → require Groq or return "offline".
5. `torch/whisper/gTTS` from default install → extras.
6. Split `main.py` → routers. No new features until then.

`LGTM` — not given. Earn it by deleting code.
