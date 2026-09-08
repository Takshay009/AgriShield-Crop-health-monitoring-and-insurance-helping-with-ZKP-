Plan: Accurate Mock Land Records — All 20 States
Based on AGENTS.md, backend/services/land_records.py:1-572, backend/main.py:337-359, frontend/src/app/farms/new/page.tsx:1-386. Your choices applied: 20 states × 3–5 records, real 14-digit ULPIN, acres stored in JSON + convert to ha on lookup.
1. Current state (verified)
- 20 adapter classes, but only 10 have DEMO_RECORDS (15 records total): MH 2, GJ 2, KA 2, PB 2, RJ 2, UP 1, MP 1, TN 1, WB 1, HR 1. Other 10 (Bihar, Odisha, Telangana, AP, Kerala, Chhattisgarh, Jharkhand, Uttarakhand, HP, Assam) always raise ValueError → frontend lookup always fails for those states.
- Accuracy gaps: ULPINs are fake-coded (MH-PN-ML-00012-4A), not 14-digit Bhu-Aadhaar numeric; landArea comment says acres but frontend new/page.tsx:107,313 treats it as hectares with no conversion; polygons are fixed ~0.002° offsets regardless of area; village→taluka→district mostly plausible but unverified; crop types generic.
- Flow: LandRecordService.lookup(state, survey_number, ulpin) → single record dict → frontend auto-fills name/area/district/taluka/village/crop/polygon → POST /farms.
2. Target design
New file: backend/data/land_records.json (single source of truth):
{
  "maharashtra": [
    {
      "ownerName": "...", "surveyNumber": "12/4A",
      "ulpin": "27070234567891",
      "landAreaAcres": "4.50",
      "village": "Pirangut", "taluka": "Mulshi", "district": "Pune", "state": "Maharashtra",
      "coordinates": [18.513500, 73.682300],
      "polygon": [[...5 points, closed loop...]],
      "cropType": "Sugarcane",
      "surveyFormat": "gat", "source": "Mock Demo Record (Mahabhulekh format)"
    }
  ],
  "...19 more states": []
}
- Store acres in JSON (landAreaAcres). Service layer converts to ha (acres × 0.404686, 2-decimal string) and returns as landArea (keeps page.tsx + Farm.area_hectares unchanged) plus landAreaAcres for display. Fix schema comment land_records.py:9.
- Keep adapter classes as thin loaders (minimal diff, preserves ADAPTER_REGISTRY + per-state _unavailable_message with new demo keys). Each DEMO_RECORDS loaded from JSON at import. LandRecordAdapter.lookup() gains case-insensitive survey match + exact 14-digit ULPIN match + acres→ha conversion in one place.
3. Accuracy spec (per record)
1. Hierarchy: real village → taluka/tehsil/mandal → district per LGD/Census. E.g. don't invent "Jaipur Rural / Sanganer" — pick verifiable triples (3–5 per state, spread across 2–3 districts for agro diversity).
2. Survey numbers: per-state real format —
MH Gat No. (12/4A), GJ Survey/Block (45/2), KA Sy.No. (136/2), PB Khasra (22//6 style — verify vs current 22/6), RJ Khasra (301), UP Gata (512/1), MP Khasra (43/3), TN S.F.No. (78/1A), WB Dag No. (110/4), HR Killa No., Bihar Khata/Khesra, Odisha Khata/Plot, TG/AP Sy.No., Kerala Sy.No./Subdiv (78/1A-2), CG/JH Khata/Plot, UK Gata, HP Khatauni/Khasra, Assam Dag/Patta. Add surveyFormat field documenting which was used.
3. ULPIN: 14-digit numeric string, unique across all ~70–80 records. First 2 digits = state LGD code (MH 27, GJ 24, KA 29, PB 03, RJ 08, UP 09, MP 23, TN 33, WB 19, HR 06, Bihar 10, Odisha 21, TG 36, AP 28, Kerala 32, CG 22, JH 20, UK 05, HP 02, Assam 18). Remaining 12 digits random non-sequential. Validate with regex ^\d{14}$ + uniqueness check script.
4. Geo: coordinates = real village centre (6-decimal, verify via district bbox). polygon = 4–5 vertices, closed loop, WGS-84 [lat,lng], size scaled to acreage (~1 acre ≈ 63×63m ≈ 0.00057° lat). Current fixed offsets overstate small parcels 3–4× — replace with generator: centre ± k×√acres.
5. Crop: agro-zone-correct (e.g. MH: Sugarcane/Cotton/Onion; PB/HR: Wheat/Paddy; GJ: Groundnut/Cotton; KA: Ragi/Coffee; RJ: Bajra/Mustard; UP: Sugarcane/Wheat; MP: Soybean/Wheat; TN: Paddy/Coconut; WB: Jute/Paddy; Bihar: Paddy/Maize; Odisha: Paddy; TG/AP: Paddy/Cotton/Chilli; Kerala: Coconut/Rubber; CG: Paddy; JH: Paddy; UK/HP: Apple/Paddy/Wheat; Assam: Tea/Jute). Must be in frontend CROP_TYPES list or extend that list.
6. Names: linguistically plausible per state (existing 15 are good templates — keep them, fix ULPINs + polygons).
4. Execution steps
1. Scaffold: create backend/data/land_records.json (empty 20 keys) + backend/scripts/validate_land_records.py (checks: 14-digit unique ULPIN, hierarchy non-empty, coordinates in India bbox 6–38°N/68–98°E, polygon closed + area ≈ acres within 50%, crop in allowlist, survey regex per state).
2. Research pass (per state, 3–5 records): pick villages → confirm taluka/district + lat/lng + dominant crop + survey format. ~70 records total. Keep existing 15 (corrected), add ~55 new (priority: 10 empty states first).
3. Refactor land_records.py: add JSON loader + acres→ha conversion + landAreaAcres passthrough; each adapter's DEMO_RECORDS → filtered view of JSON; update _unavailable_message demo keys; fix top schema comment.
4. Validate: run validator script; pytest-style lookup smoke test for every surveyNumber + ULPIN (80+ assertions); manual GET /api/land-records/lookup + frontend farms/new fetch for 1 record/state.
5. Docs: update AGENTS.md §5 demo-key list + add backend/data/land_records.README.md table (state → demo survey numbers → ULPINs) for demo operators.
5. Files touched
- Create: backend/data/land_records.json, backend/scripts/validate_land_records.py, backend/data/land_records.README.md
- Edit: backend/services/land_records.py only (loader + conversion + messages). No change to main.py, models.py, schemas.py, page.tsx (backward-compatible landArea stays hectares-as-string).
6. Risks / tradeoffs
- Real village coordinates need manual verification (~2 hrs); alternative is district-centre + jitter (faster, less "fully accurate").
- Acres→ha conversion changes displayed area values slightly vs today (e.g. 1.82 acres → 0.74 ha) — correct behavior, but demo screenshots change.
- CODE_REVIEW.md:19 suggests collapsing 20 adapters to 1 dict; this plan intentionally keeps adapters (smaller diff, preserves per-state error messages). Say the word if you want the collapse instead.