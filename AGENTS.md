# AGENTS.md — FarmerPulse AI Memo

## 1. What this is
FarmerPulse: parametric crop insurance + ZKP platform.
Monorepo: `backend/` (FastAPI) + `frontend/` (Next.js). Deploys on Railway (`railway.json`).
Messaging removed: no WhatsApp/OpenWA, no SMS/IVR/Twilio.

## 2. Stack
- Backend: FastAPI, Python 3.10+, SQLAlchemy, SQLite (`./data/cropguard.db`, or `DATABASE_URL` w/ postgres fix), PyJWT + bcrypt, slowapi, Web3.py, APScheduler, torch/torchvision, faster-whisper, gTTS.
- Frontend: Next.js 16 App Router, React 19, TypeScript, Tailwind v4 (`@tailwindcss/postcss`), Leaflet/`react-leaflet`, Chart.js/`react-chartjs-2`, lucide-react.
- AI: Groq `llama-3.3-70b-versatile` (chat) + `llama-3.2-90b-vision` (diagnosis), PyTorch classifier (mockable).
- Insurance/ZKP: `services/core.py` (compute_risk, generate_zk_proof groth16/snarkjs, strict verify_zk_proof), `services/blockchain.py` (EVM logClaim, mock fallback), Circom circuits in `backend/circuits/`.

## 3. Run
```bash
# backend (from backend/)
cp .env.example .env   # must set JWT_SECRET
pip install -r requirements.txt
uvicorn main:app --reload --port 8000  # docs: /docs
# frontend (from frontend/)
npm install && npm run dev  # :3000
```
Tests: `python test_groq_vision.py`, `python test.py` (repo root).

## 4. Key files
- `backend/main.py` — ALL routes (no APIRouter except water_risk). Entry point.
- `backend/models.py` — User (+`preferred_lang`), Farm, FarmMetric, EscalationTicket, Claim.
- `backend/schemas.py`, `crop_recommendation_schemas.py`, `advisory_schemas.py` — Pydantic contracts.
- `backend/auth.py` — JWT (HS256, 30min), bcrypt, cookie `token` + Bearer. Roles: `farmer` (default) | `insurance_admin` | `rsk_expert`.
- `backend/database.py` — engine + `get_db()`. SQLite `check_same_thread=False`.
- Services: `diagnosis_service.py` (classify_image, extract_symptoms), `weather_service.py`, `advisory_engine.py` (analyze_forecast), `crop_recommendation_service.py`, `nft_service.py`, `rsk_escalation_service.py` (DB-only, no SMS push), `services/` (sentinel NDVI, land_records adapters, zk/chain), `routers/water_risk.py`, `dry_spell_scheduler.py` (advisory log only, no SMS), `language_router.py`, `i18n/{en,hi,te,mr}.json`.
- Frontend: `src/app/` pages (`page.tsx`, `login/`, `register/`, `dashboard/`, `farms/[id]/`, `claims/[id]/`, `admin/`), `src/components/` (FarmMap, MetricsChart, ui/), `src/lib/` (API wrappers).

## 5. API map (backend/main.py)
- Auth: `POST /auth/register`, `POST /auth/login` (20/min limit, sets httpOnly cookie), `POST /auth/logout`, `GET /users/me`.
- Farms: `GET/POST /farms`, `GET/PUT/DELETE /farms/{id}`, `POST /farms/{id}/refresh-metrics?simulate_high_risk=`, `GET /farms/{id}/metrics`, `POST /farms/{id}/mint-nft`, `GET /api/land-records/lookup?state=&survey_number|ulpin=`.
- Advisory: `POST /api/recommend-crop`, `GET /api/advisory/{farm_id}`, `POST /api/sensor-data`.
- Health/RSK: `POST /api/health-report` (multipart: farm_id, description, language, photo, audio), `GET /api/rsk/queue|/all`, `POST /api/rsk/respond` (rsk_expert only).
- Claims: `POST/GET /claims`, `GET /claims/with-details`, `GET /claims/{id}`, `POST /claims/{id}/generate-proof` → `/log-blockchain`, `GET /api/insurance/eligibility/{farm_id}`, `GET /api/insurance/status`, `POST /api/demo/full-claim` (one-click demo), `GET /admin/claims`, `GET /admin/claims/with-details`, `GET/POST /admin/*` (insurance_admin only). Approve requires eligible + proof + tx_hash + valid ZK verify.
- Static: `/nfts` → `backend/data/nfts/`. Uploads: `backend/media_storage/uploads/` (health).

## 6. Data model notes
- All numeric Farm/FarmMetric fields stored as **String** (`lat`, `lng`, `ndvi_avg`, `risk_probability`). Cast to float in code.
- Claims include `amount` (quoted cover INR = area_ha × 20,000) and `payout_amount` (settled on approval).
- Claim eligibility: `risk_probability >= 0.6`. Flow: create → generate-proof (ZK) → log-blockchain (tx_hash) → admin verify → approve/reject. Verify rejects malformed proofs + mock_fallback notes in strict mode.
- Health report: photo/audio saved as `{HR-XXXX}_photo|audio.ext`, always runs `classify_image()` (falls back to crop guess from farm name: wheat/cotton/sugarcane/paddy). Escalates to RSK ticket if `should_escalate(confidence, severity)`.
- `run_migrations()` in main.py ALTER TABLEs farms & claims columns on boot — ignore "already exists" errors.

## 7. Env vars (`backend/.env`)
Required: `JWT_SECRET`. Optional: `GROQ_API_KEY`, `FRONTEND_URL`, `ENV=prod` (secure cookies), `DATABASE_URL`, `RPC_URL`, `CONTRACT_ADDRESS`, `PRIVATE_KEY`. Mocks: `USE_MOCK_CLASSIFIER=true`, `USE_MOCK_STT_TTS=true`, `USE_MOCK_CHAIN=true`, `USE_MOCK_ZKP=false`.

## 8. Gotchas for agents
- `sys.path.insert(0, backend_dir)` in main.py — run uvicorn from `backend/`, imports are flat (`import models`, not `backend.models`).
- Title is `"FarmerPulse Insurance + ZKP"`; frontend package name is `cropguard-frontend`. Railway frontend source=`frontend`, backend Dockerfile=`backend/Dockerfile`.
- CORS allowlist: localhost:3000/3001 + Railway prod + `FRONTEND_URL`. Update if adding origins.
- Auth reads Bearer first, falls back to `token` cookie. Admin guard checks `role=="insurance_admin"`, RSK guard `"rsk_expert"` — register creates `farmer` only; seed other roles directly in DB.
- Password min 8 chars (Pydantic validator). Login form uses `OAuth2PasswordRequestForm` (username=email).
- Frontend API base: check `src/lib/` — default expects backend at `:8000`.
