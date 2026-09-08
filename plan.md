# FarmerPulse — Hackathon Win Plan

Goal: make parametric insurance + ZKP story undeniable in a 3-minute judge demo.
Rule: every item is demo-visible. No invisible refactors.

Current claim flow (`backend/main.py:445-567`): create → generate-proof → log-blockchain → admin verify → approve/reject.
Current `Claim` (`backend/models.py:77-88`): id, farm_id, user_id, metric_id, status, is_eligible, proof_data, tx_hash, created_at.
Current `ClaimResponse` (`backend/schemas.py:78-90`): mirrors model, no amounts.

## Phase 1 — Money + Timeline (highest judge ROI)

### 1.1 Payout amounts on claims
- DB: add `amount` (quoted sum insured, String to match existing numeric-as-String convention) and `payout_amount` (nullable String) to `Claim` in `backend/models.py:77-88`.
- Migration: follow existing `run_migrations()` ALTER TABLE pattern in `backend/main.py` (check how farms columns are added on boot; add same for claims).
- Logic: compute `amount` at create in `create_claim` (`main.py:445-468`) from farm area × flat rate (e.g. ₹20,000/ha — document constant). Set `payout_amount = amount` on approve (`main.py:541-557`), `None` on reject.
- Schema: add both fields to `ClaimResponse` (`schemas.py:78-90`).
- Frontend: show ₹ amount on `claims/page.tsx` cards, `claims/[id]/page.tsx` detail, `admin/claims/[id]/page.tsx` review.
- Accept: create → amount present; approve → payout_amount == amount; reject → payout None; old rows migrate without crash.

### 1.2 Claim lifecycle timeline UI
- New shared component `frontend/src/components/ClaimTimeline.tsx`: 5 steps (Created → Proof → On-chain → Verified → Decided), states derived from `proof_data`, `tx_hash`, `status`.
- Mount in `claims/[id]/page.tsx` and `admin/claims/[id]/page.tsx`.
- Accept: pending claim with proof+tx shows 3/5 filled; approved shows 5/5.

### 1.3 Fix admin claims list
- `frontend/src/app/admin/claims/page.tsx` is currently a redirect. Replace with real table: all claims (`GET /admin/claims`, `main.py:521-523`), columns: id, farm, risk%, amount, proof (yes/no), tx (short hash), status, inline Approve/Reject buttons.
- Needs farm name + risk%: extend admin list response or add `GET /admin/claims/with-details` returning joined farm/metric fields (do NOT break existing `ClaimResponse` contract — new endpoint).
- Accept: admin sees every claim + acts without opening detail page.

### 1.4 Enrich farmer claims list
- `frontend/src/app/claims/page.tsx`: add farm name, risk %, ₹ amount, ZKP status dot per card; add "New Claim" button (farm picker → `POST /claims`).
- Needs joined data: add `GET /claims/with-details` (same join as 1.3, farmer-scoped).
- Accept: list shows name/risk/amount/proof-status without N+1 fetches.

### 1.5 Dashboard stats strip
- `frontend/src/app/dashboard/page.tsx`: add 4 tiles (Total Farms, Active Claims, Pending Payout ₹, High-Risk Farms) fed by existing `GET /farms`, `GET /claims`, `GET /api/insurance/eligibility/{farm_id}`.
- Accept: tiles render from live API, zeros look intentional (not broken).

## Phase 2 — Make ZKP tangible

### 2.1 Proof explainer card
- `claims/[id]/page.tsx`: next to proof `<pre>` block add human card: "Circuit: risk_score ≥ 60 (groth16/bn128) — proves eligibility without revealing exact score." Show proof byte size + generation timestamp.
- Accept: non-crypto judge understands what was proven in 10 seconds.

### 2.2 Block explorer link
- `claims/[id]/page.tsx` + admin detail: if `tx_hash` starts with `0xmock`, label "Mock (local dev)"; else link to Polygonscan (`https://amoy.polygonscan.com/tx/{hash}` or mainnet per `RPC_URL`).
- Accept: real tx clickable; mock clearly labeled (no fake-out).

### 2.3 Verify details on admin page
- Extend `POST /admin/claims/{id}/verify` (`main.py:532-539`) response: `{is_valid, circuit, threshold, verified_at}` (static circuit info + server time; do NOT leak risk score).
- `admin/claims/[id]/page.tsx`: render result badge + these fields.
- Accept: verify shows what/against-what/when, not just true/false.

## Phase 3 — Remove judge traps (dead/fake UI)

### 3.1 Kill or wire dead buttons
- `dashboard/report-issue/page.tsx`: remove disabled "Simulate Bhashini STT" path (dead `conversationTurns` flow). Keep real MediaRecorder + form POST.
- `dashboard/recommended-crops/page.tsx`: remove fake "Check Live Satellite Data" setTimeout-hardcode OR wire to real `weather_service`/sentinel endpoint. No middle ground.
- Accept: every visible button does something real; `grep -ri "simulate\|setTimeout.*satellite" frontend/src` clean.

### 3.2 Farm detail polish
- `farms/[id]/page.tsx`: replace `any` on claim-related state with `ClaimResponse` type; add link farm → its claims (`/claims?farm=` filter or farm-scoped section).
- Accept: `tsc --noEmit` clean on touched files; judge can go farm → claims in one click.

## Phase 4 — Demo-moment features (only after Phase 1–2)

### 4.1 One-click full-claim demo
- New `POST /api/demo/full-claim` (dev-gated, e.g. requires `ENV!=prod`): create metric with risk 0.78 → create claim → generate proof → log chain → return all artifacts. Frontend button on dashboard "Run 30-sec Demo".
- Accept: fresh DB goes empty → complete approved-ready claim in one click; disabled in prod.

### 4.2 Live risk refresh
- `farms/[id]/page.tsx`: poll `GET /api/insurance/eligibility/{farm_id}` every 15s + manual Refresh; toast when farm flips eligible.
- Accept: "Trigger High Risk" → eligibility badge flips without page reload.

### 4.3 i18n on judge-visible pages
- Apply existing `backend/i18n/{en,hi,te,mr}.json` strings to dashboard + claims list headers (language toggle in nav). Cover headers/buttons only, not every paragraph.
- Accept: toggle switches dashboard + claims chrome across 4 languages.

## Build order
1. 1.1 → 1.2 → 1.4 → 1.3 → 1.5 (money first, then visibility)
2. 2.1 → 2.2 → 2.3 (crypto story)
3. 3.1 → 3.2 (remove traps)
4. 4.1 → 4.2 → 4.3 (wow, time permitting)

## Verification per phase
- Backend: `python3 -m py_compile main.py models.py schemas.py services/core.py services/blockchain.py` from `backend/`; boot via `venv/bin/python -c "import main"` and check routes present.
- Frontend: `npm run build` in `frontend/` (kills dead-route and type regressions).
- E2E (do once after Phase 1): register → farm → refresh-metrics (high risk) → `POST /claims` (amount present) → generate-proof → log-blockchain → admin verify `{is_valid:true}` → approve (payout set) → claim timeline 5/5.
