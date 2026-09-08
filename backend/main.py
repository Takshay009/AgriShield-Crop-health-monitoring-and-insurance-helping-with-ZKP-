from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, status, APIRouter, Request, UploadFile, File, Form
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
import os
import sys
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

# Ensure backend dir is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.staticfiles import StaticFiles
import models, schemas, auth, services, nft_service
from database import engine, get_db
from crop_recommendation_schemas import CropRecommendationRequest, CropRecommendationResponse
from crop_recommendation_service import get_recommendations
from advisory_schemas import AdvisoryResponse, SensorDataRequest
from advisory_engine import analyze_forecast
from weather_service import fetch_weather_forecast
from dry_spell_scheduler import start_scheduler
from routers.water_risk import router as water_risk_router

models.Base.metadata.create_all(bind=engine)

def _table_columns(conn, table: str) -> set:
    from sqlalchemy import text as _text
    try:
        rows = conn.execute(_text(f"PRAGMA table_info({table})")).fetchall()
        # PRAGMA table_info returns rows: cid, name, type, notnull, dflt, pk
        return {r[1] for r in rows}
    except Exception:
        return set()

def run_migrations():
    from sqlalchemy import text
    with engine.begin() as conn:
        farm_cols = _table_columns(conn, "farms")
        for col, col_type in [
            ("survey_number", "VARCHAR"),
            ("ulpin", "VARCHAR"),
            ("state", "VARCHAR"),
            ("district", "VARCHAR"),
            ("taluka", "VARCHAR"),
            ("village", "VARCHAR"),
            ("registration_method", "VARCHAR")
        ]:
            if col in farm_cols:
                continue
            try:
                conn.execute(text(f"ALTER TABLE farms ADD COLUMN {col} {col_type}"))
                print(f"Migration: Added column {col} to farms table")
            except Exception as e:
                print(f"Migration skipped farms.{col}: {e}")
        user_cols = _table_columns(conn, "users")
        if "preferred_lang" not in user_cols:
            try:
                conn.execute(text("ALTER TABLE users ADD COLUMN preferred_lang VARCHAR"))
                print("Migration: Added column preferred_lang to users table")
            except Exception as e:
                print(f"Migration skipped users.preferred_lang: {e}")
        claim_cols = _table_columns(conn, "claims")
        for col in ["amount", "payout_amount"]:
            if col in claim_cols:
                continue
            try:
                conn.execute(text(f"ALTER TABLE claims ADD COLUMN {col} VARCHAR"))
                print(f"Migration: Added column {col} to claims table")
            except Exception as e:
                print(f"Migration skipped claims.{col}: {e}")

run_migrations()

app = FastAPI(title="FarmerPulse Insurance + ZKP")
app.include_router(water_risk_router)
# Scheduler is opt-in (worker/cron), not an import side-effect.
# Set ENABLE_SCHEDULER=true to run dry-spell checks every 24h.
if os.getenv("ENABLE_SCHEDULER", "false").lower() == "true":
    start_scheduler()
else:
    print("Scheduler disabled (set ENABLE_SCHEDULER=true to enable).")

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(429, _rate_limit_exceeded_handler)

# Build allowed origins list for CORS
_origins = [
    "http://localhost:3000",
    "http://localhost:3001",
    "https://farmerpulse-production-e0dc.up.railway.app",
]
_frontend_url = os.getenv("FRONTEND_URL", "")
if _frontend_url and _frontend_url not in _origins:
    _origins.append(_frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for NFTs
base_dir = os.path.dirname(os.path.abspath(__file__))
nfts_dir = os.path.join(base_dir, "data", "nfts")
os.makedirs(nfts_dir, exist_ok=True)
app.mount("/nfts", StaticFiles(directory=nfts_dir), name="nfts")

# Phase 2: Crop Recommendation endpoint
@app.post("/api/recommend-crop", response_model=CropRecommendationResponse, tags=["Crop Recommendation"])
def recommend_crop(req: CropRecommendationRequest):
    """Get crop recommendations based on location, soil type, pH, and season."""
    result = get_recommendations(
        lat=float(req.lat),
        lng=float(req.lng),
        soil_type=req.soil_type,
        ph=req.ph,
        month=req.month,
        top_n=req.top_n or 5,
        groundwater_depth_m=req.groundwater_depth_m or 10.0,
    )
    return result

# Phase 2B: Advisory & Alert endpoints
@app.get("/api/advisory/{farm_id}", response_model=AdvisoryResponse, tags=["Advisory"])
def get_advisory(farm_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Get weather forecast and advisory alerts for a farm."""
    db_farm = db.query(models.Farm).filter(models.Farm.id == farm_id, models.Farm.user_id == current_user.id).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    
    forecast = fetch_weather_forecast(float(db_farm.lat), float(db_farm.lng), days=7)
    alerts = analyze_forecast(forecast, farm_id)
    
    from datetime import datetime as dt
    return {
        "farm_id": farm_id,
        "farm_name": db_farm.name,
        "lat": db_farm.lat,
        "lng": db_farm.lng,
        "forecast": forecast,
        "alerts": alerts,
        "generated_at": dt.utcnow().isoformat(),
    }

@app.post("/api/sensor-data", tags=["Advisory"])
def post_sensor_data(data: SensorDataRequest, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Ingest sensor readings from IoT devices or manual input."""
    db_farm = db.query(models.Farm).filter(models.Farm.id == data.farm_id, models.Farm.user_id == current_user.id).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    return {
        "status": "received",
        "farm_id": data.farm_id,
        "moisture_pct": data.moisture_pct,
        "temperature_c": data.temperature_c,
    }

# Phase 2C removed: SMS/IVR/WhatsApp gateways deleted. Focus = insurance + ZKP.
from fastapi.responses import Response, JSONResponse

@app.get("/api/insurance/status", tags=["Insurance"])
def insurance_status():
    """Insurance + ZKP service status (chain, ZK, thresholds)."""
    from services.core import USE_MOCK_ZKP, USE_MOCK_CHAIN
    return {
        "focus": "parametric-insurance-zkp",
        "eligibility_threshold": 0.6,
        "zk_mode": "mock" if USE_MOCK_ZKP else "snarkjs-groth16",
        "chain_mode": "mock" if USE_MOCK_CHAIN else "evm",
        "claim_flow": ["create", "generate-proof", "log-blockchain", "admin-verify", "approve/reject"],
    }

# Phase 2D: Health Report + Diagnosis + RSK Escalation
from diagnosis_service import classify_image, extract_symptoms_from_text, get_latest_farm_severity
from rsk_escalation_service import (
    should_escalate, create_escalation_ticket, add_ticket,
    get_open_tickets, get_all_tickets, respond_to_ticket,
)

# Ensure upload directory exists
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media_storage", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/api/health-report", tags=["Health Report"])
async def create_health_report(
    farm_id: int = Form(...),
    description: str = Form(""),
    language: str = Form("hi"),
    photo: Optional[UploadFile] = File(None),
    audio: Optional[UploadFile] = File(None),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Submit a crop health report with optional photo and voice recording."""
    from typing import Optional as Opt
    import uuid as _uuid

    db_farm = db.query(models.Farm).filter(
        models.Farm.id == farm_id, models.Farm.user_id == current_user.id
    ).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found. Create a farm first before submitting a health report.")

    report_id = f"HR-{_uuid.uuid4().hex[:8].upper()}"
    image_path = None
    audio_path = None

    # Save photo
    if photo and photo.filename:
        ext = os.path.splitext(photo.filename)[1] or ".jpg"
        image_filename = f"{report_id}_photo{ext}"
        image_path = os.path.join(UPLOAD_DIR, image_filename)
        content = await photo.read()
        with open(image_path, "wb") as f:
            f.write(content)

    # Save audio
    if audio and audio.filename:
        ext = os.path.splitext(audio.filename)[1] or ".webm"
        audio_filename = f"{report_id}_audio{ext}"
        audio_path = os.path.join(UPLOAD_DIR, audio_filename)
        content = await audio.read()
        with open(audio_path, "wb") as f:
            f.write(content)

    # Run diagnosis (always run using photo OR voice/text description)
    crop_val = getattr(db_farm, "crop_type", None)
    if not crop_val:
        name_lower = (db_farm.name or "").lower()
        if "wheat" in name_lower:
            crop_val = "Wheat"
        elif "cotton" in name_lower:
            crop_val = "Cotton"
        elif "sugarcane" in name_lower:
            crop_val = "Sugarcane"
        else:
            crop_val = "Paddy"

    diagnosis = classify_image(
        image_path=image_path or f"voice_{report_id}.jpg",
        farm_id=farm_id,
        crop_type=crop_val,
        description=description,
        language=language,
    )

    # Extract symptoms from text description
    symptoms = extract_symptoms_from_text(description) if description else []

    # Check if RSK escalation needed
    escalation_ticket = None
    if diagnosis and should_escalate(diagnosis["confidence"], diagnosis["severity"]):
        ticket = create_escalation_ticket(
            farm_id=farm_id,
            health_report_id=report_id,
            disease_name=diagnosis["disease_name"],
            confidence=diagnosis["confidence"],
            severity=diagnosis["severity"],
            symptoms=symptoms,
            image_path=image_path,
            audio_path=audio_path,
            farmer_description=description,
        )
        escalation_ticket = add_ticket(ticket)

    return {
        "report_id": report_id,
        "farm_id": farm_id,
        "diagnosis": diagnosis,
        "symptoms_detected": symptoms,
        "has_photo": image_path is not None,
        "has_audio": audio_path is not None,
        "escalated": escalation_ticket is not None,
        "escalation_ticket": escalation_ticket,
        "created_at": datetime.utcnow().isoformat(),
    }


@app.get("/api/rsk/queue", tags=["RSK"])
def rsk_queue(current_user: models.User = Depends(auth.get_current_rsk_user)):
    """Get all open RSK escalation tickets (admin/RSK expert view)."""
    return get_open_tickets()


@app.get("/api/rsk/all", tags=["RSK"])
def rsk_all(current_user: models.User = Depends(auth.get_current_rsk_user)):
    """Get all RSK tickets including resolved."""
    return get_all_tickets()


@app.post("/api/rsk/respond", tags=["RSK"])
def rsk_respond(ticket_id: str = Form(...), response: str = Form(...), expert_name: str = Form("RSK Expert"), current_user: models.User = Depends(auth.get_current_rsk_user)):
    """RSK expert responds to an escalation ticket."""
    result = respond_to_ticket(ticket_id, response, expert_name)
    if not result:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return result


@app.post("/auth/register", response_model=schemas.UserResponse)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    db_user = models.User(
        email=user.email,
        name=user.name,
        password_hash=hashed_password,
        role="farmer"
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/auth/login", response_model=schemas.Token)
@limiter.limit("20/minute")
def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    resp = JSONResponse(content={"access_token": access_token, "token_type": "bearer"})
    resp.set_cookie(
        key="token",
        value=access_token,
        httponly=True,
        samesite="lax",
        secure=os.getenv("ENV", "dev") == "prod",
        max_age=auth.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/"
    )
    return resp

@app.post("/auth/logout")
def logout(response: Response, current_user: models.User = Depends(auth.get_current_user)):
    response.delete_cookie("token", path="/")
    return {"message": "Logged out"}

@app.get("/users/me", response_model=schemas.UserResponse)
def read_users_me(current_user: models.User = Depends(auth.get_current_user)):
    return current_user

@app.get("/api/land-records/lookup")
def lookup_land_record(
    state: str,
    survey_number: Optional[str] = None,
    ulpin: Optional[str] = None,
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    Lookup official land records by state and survey number/ULPIN.
    Uses Adapter Pattern to route to the appropriate state adapter.
    """
    from services.land_records import LandRecordService
    if not state:
        raise HTTPException(status_code=400, detail="State parameter is required.")
    if not survey_number and not ulpin:
        raise HTTPException(status_code=400, detail="Either Survey Number or ULPIN must be provided.")
    try:
        record = LandRecordService.lookup(state=state, survey_number=survey_number, ulpin=ulpin)
        return record
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error checking land records: {str(e)}")

@app.get("/farms", response_model=list[schemas.FarmResponse])
def get_farms(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    farms = db.query(models.Farm).filter(models.Farm.user_id == current_user.id).all()
    return farms

@app.post("/farms", response_model=schemas.FarmResponse)
def create_farm(farm: schemas.FarmCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_farm = models.Farm(**farm.model_dump(), user_id=current_user.id)
    db.add(db_farm)
    db.commit()
    db.refresh(db_farm)
    return db_farm

@app.get("/farms/{id}", response_model=schemas.FarmResponse)
def get_farm(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    farm = db.query(models.Farm).filter(models.Farm.id == id, models.Farm.user_id == current_user.id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    return farm

@app.put("/farms/{id}", response_model=schemas.FarmResponse)
def update_farm(id: int, farm_update: schemas.FarmCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_farm = db.query(models.Farm).filter(models.Farm.id == id, models.Farm.user_id == current_user.id).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    for key, value in farm_update.model_dump().items():
        setattr(db_farm, key, value)
    db.commit()
    db.refresh(db_farm)
    return db_farm

@app.delete("/farms/{id}")
def delete_farm(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_farm = db.query(models.Farm).filter(models.Farm.id == id, models.Farm.user_id == current_user.id).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    db.delete(db_farm)
    db.commit()
    return {"message": "Farm deleted"}

@app.post("/farms/{id}/refresh-metrics", response_model=schemas.FarmMetricResponse)
def refresh_metrics(id: int, simulate_high_risk: bool = False, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_farm = db.query(models.Farm).filter(models.Farm.id == id, models.Farm.user_id == current_user.id).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    
    if simulate_high_risk:
        ndvi = 0.32
        weather = {"rainfall_mm": 2.1, "temp_c": 36.5, "humidity": 18.0}
        risk_level = "high"
        risk_prob = 0.78
    else:
        from services.sentinel import fetch_real_ndvi
        today_str = date.today().isoformat()
        ndvi = fetch_real_ndvi(str(id), db_farm.boundary_geojson, today_str)
        
        # Try to calculate ndvi_change based on previous metric
        prev_metric = db.query(models.FarmMetric).filter(models.FarmMetric.farm_id == id).order_by(models.FarmMetric.captured_at.desc()).first()
        ndvi_change = 0.0
        if prev_metric:
            ndvi_change = ndvi - float(prev_metric.ndvi_avg)
        
        lat = float(db_farm.lat) if db_farm.lat else 20.5937
        lng = float(db_farm.lng) if db_farm.lng else 78.9629
        weather = services.fetch_weather(lat, lng)
        disease_severity = get_latest_farm_severity(id)
        risk_level, risk_prob = services.compute_risk(ndvi, ndvi_change, weather['rainfall_mm'], weather['temp_c'], weather['humidity'], disease_severity)
    
    new_metric = models.FarmMetric(
        farm_id=id,
        ndvi_avg=str(ndvi),
        rainfall_mm=str(weather['rainfall_mm']),
        temp_c=str(weather['temp_c']),
        humidity=str(weather['humidity']),
        risk_level=risk_level,
        risk_probability=str(risk_prob),
        source="demo_simulation" if simulate_high_risk else "real"
    )
    db.add(new_metric)
    db.commit()
    db.refresh(new_metric)
    return new_metric

@app.get("/farms/{id}/metrics", response_model=list[schemas.FarmMetricResponse])
def get_metrics(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_farm = db.query(models.Farm).filter(models.Farm.id == id, models.Farm.user_id == current_user.id).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    return db.query(models.FarmMetric).filter(models.FarmMetric.farm_id == id).order_by(models.FarmMetric.captured_at.asc()).all()


def _demo_snapshot_png(width: int = 512, height: int = 512) -> bytes:
    """Dependency-free placeholder 'field' PNG (stdlib zlib + struct) for demo mode."""
    import zlib
    import struct

    def _chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            # Farm-field stripe pattern: alternate light/dark green rows, dark border
            if x < 8 or x >= width - 8 or y < 8 or y >= height - 8:
                r, g, b = 20, 70, 40
            else:
                band = (y // 40) % 2
                r, g, b = (86 + band * 30, 148 + band * 40, 78 + band * 22)
                if (x // 26 + y // 26) % 2 == 0:
                    r, g, b = r + 14, g + 12, b + 8
            row.extend((r, g, b))
        rows.append(bytes(row))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(b"".join(rows))) + _chunk(b"IEND", b"")


@app.get("/api/farms/{id}/satellite-snapshot")
def get_satellite_snapshot(id: int, variant: str = "rgb", db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_farm = db.query(models.Farm).filter(models.Farm.id == id, models.Farm.user_id == current_user.id).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found")

    variant = variant if variant in ("rgb", "ndvi") else "rgb"
    today_str = date.today().isoformat()

    cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "satellite")
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, f"{id}_{today_str}_{variant}.png")

    if os.path.exists(cache_path):
        with open(cache_path, "rb") as fh:
            content = fh.read()
        return Response(content=content, media_type="image/png", headers={"X-Snapshot-Source": "sentinel_hub"})

    from services.sentinel import fetch_satellite_snapshot
    try:
        png = fetch_satellite_snapshot(db_farm.boundary_geojson, variant=variant, date_str=today_str)
    except Exception as e:
        print(f"Satellite snapshot error: {e}")
        png = None

    if png:
        try:
            with open(cache_path, "wb") as fh:
                fh.write(png)
        except Exception as e:
            print(f"Satellite snapshot cache write error: {e}")
        return Response(content=png, media_type="image/png", headers={"X-Snapshot-Source": "sentinel_hub"})

    # Demo fallback when Sentinel Hub creds/API unavailable
    demo_png = _demo_snapshot_png()
    return Response(content=demo_png, media_type="image/png", headers={"X-Snapshot-Source": "demo"})

@app.post("/claims", response_model=schemas.ClaimResponse)
def create_claim(claim: schemas.ClaimCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_farm = db.query(models.Farm).filter(models.Farm.id == claim.farm_id, models.Farm.user_id == current_user.id).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    
    latest_metric = db.query(models.FarmMetric).filter(models.FarmMetric.farm_id == claim.farm_id).order_by(models.FarmMetric.captured_at.desc()).first()
    if not latest_metric:
        raise HTTPException(status_code=400, detail="Farm has no metrics to claim against")

    # Check eligibility threshold 0.6
    is_eligible = float(latest_metric.risk_probability) >= 0.6

    # Flat insurance rate: INR 20,000 per hectare (default 1.0 ha if unstated)
    try:
        area_ha = float(db_farm.area_hectares) if db_farm.area_hectares else 1.0
    except (ValueError, TypeError):
        area_ha = 1.0
    amount_inr = int(round(area_ha * 20000))

    new_claim = models.Claim(
        farm_id=claim.farm_id,
        user_id=current_user.id,
        metric_id=latest_metric.id,
        status="pending",
        is_eligible=is_eligible,
        amount=str(amount_inr),
        payout_amount=None
    )
    db.add(new_claim)
    db.commit()
    db.refresh(new_claim)
    return new_claim

@app.get("/claims", response_model=list[schemas.ClaimResponse])
def get_claims(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    return db.query(models.Claim).filter(models.Claim.user_id == current_user.id).order_by(models.Claim.created_at.desc()).all()

@app.get("/claims/with-details", response_model=list[schemas.ClaimDetailResponse])
def get_claims_with_details(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    claims = db.query(models.Claim).filter(models.Claim.user_id == current_user.id).order_by(models.Claim.created_at.desc()).all()
    results = []
    for c in claims:
        farm = db.query(models.Farm).filter(models.Farm.id == c.farm_id).first()
        metric = db.query(models.FarmMetric).filter(models.FarmMetric.id == c.metric_id).first()
        item = {
            "id": c.id,
            "farm_id": c.farm_id,
            "user_id": c.user_id,
            "metric_id": c.metric_id,
            "status": c.status,
            "is_eligible": c.is_eligible,
            "proof_data": c.proof_data,
            "tx_hash": c.tx_hash,
            "amount": c.amount,
            "payout_amount": c.payout_amount,
            "created_at": c.created_at,
            "farm_name": farm.name if farm else f"Farm #{c.farm_id}",
            "farmer_name": current_user.name,
            "farmer_email": current_user.email,
            "risk_probability": metric.risk_probability if metric else None,
            "ndvi_avg": metric.ndvi_avg if metric else None,
        }
        results.append(item)
    return results

@app.get("/claims/{id}", response_model=schemas.ClaimResponse)
def get_claim(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_claim = db.query(models.Claim).filter(models.Claim.id == id, models.Claim.user_id == current_user.id).first()
    if not db_claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return db_claim

@app.post("/claims/{id}/generate-proof", response_model=schemas.ClaimResponse)
def generate_proof(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_claim = db.query(models.Claim).filter(models.Claim.id == id, models.Claim.user_id == current_user.id).first()
    if not db_claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    if db_claim.proof_data:
        return db_claim # Already generated
    
    # Get the metric to pass to ZK circuit
    db_metric = db.query(models.FarmMetric).filter(models.FarmMetric.id == db_claim.metric_id).first()
    if not db_metric:
        raise HTTPException(status_code=400, detail="Metric missing")

    risk_probability = float(db_metric.risk_probability)
    
    proof_json = services.generate_zk_proof(db_claim.id, risk_probability)
    db_claim.proof_data = proof_json
    db.commit()
    db.refresh(db_claim)
    return db_claim

@app.post("/claims/{id}/log-blockchain", response_model=schemas.ClaimResponse)
def log_blockchain(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_claim = db.query(models.Claim).filter(models.Claim.id == id, models.Claim.user_id == current_user.id).first()
    if not db_claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    if db_claim.tx_hash:
        return db_claim # Already logged

    if not db_claim.proof_data:
        raise HTTPException(status_code=400, detail="Must generate proof before logging to blockchain")

    tx_hash = services.log_to_blockchain(db_claim.id, db_claim.proof_data)
    db_claim.tx_hash = tx_hash
    db.commit()
    db.refresh(db_claim)
    return db_claim

@app.get("/admin/claims", response_model=list[schemas.ClaimResponse])
def admin_get_claims(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin_user)):
    return db.query(models.Claim).order_by(models.Claim.created_at.desc()).all()

@app.get("/admin/claims/with-details", response_model=list[schemas.ClaimDetailResponse])
def admin_get_claims_with_details(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin_user)):
    claims = db.query(models.Claim).order_by(models.Claim.created_at.desc()).all()
    results = []
    for c in claims:
        farm = db.query(models.Farm).filter(models.Farm.id == c.farm_id).first()
        metric = db.query(models.FarmMetric).filter(models.FarmMetric.id == c.metric_id).first()
        farmer = db.query(models.User).filter(models.User.id == c.user_id).first()
        item = {
            "id": c.id,
            "farm_id": c.farm_id,
            "user_id": c.user_id,
            "metric_id": c.metric_id,
            "status": c.status,
            "is_eligible": c.is_eligible,
            "proof_data": c.proof_data,
            "tx_hash": c.tx_hash,
            "amount": c.amount,
            "payout_amount": c.payout_amount,
            "created_at": c.created_at,
            "farm_name": farm.name if farm else f"Farm #{c.farm_id}",
            "farmer_name": farmer.name if farmer else f"User #{c.user_id}",
            "farmer_email": farmer.email if farmer else None,
            "risk_probability": metric.risk_probability if metric else None,
            "ndvi_avg": metric.ndvi_avg if metric else None,
        }
        results.append(item)
    return results

@app.get("/admin/claims/{id}", response_model=schemas.ClaimResponse)
def admin_get_claim(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin_user)):
    db_claim = db.query(models.Claim).filter(models.Claim.id == id).first()
    if not db_claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return db_claim

@app.post("/admin/claims/{id}/verify")
def admin_verify_claim(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin_user)):
    db_claim = db.query(models.Claim).filter(models.Claim.id == id).first()
    if not db_claim or not db_claim.proof_data:
        raise HTTPException(status_code=404, detail="Claim or proof not found")
    
    is_valid = services.verify_zk_proof(db_claim.id, db_claim.proof_data)
    return {
        "is_valid": is_valid,
        "circuit": "risk_score >= 60 (groth16/bn128)",
        "threshold": "60% climate risk trigger",
        "verified_at": datetime.utcnow().isoformat()
    }

@app.post("/admin/claims/{id}/approve", response_model=schemas.ClaimResponse)
def admin_approve_claim(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin_user)):
    db_claim = db.query(models.Claim).filter(models.Claim.id == id).first()
    if not db_claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if not db_claim.is_eligible:
        raise HTTPException(status_code=400, detail="Claim ineligible: risk < 0.6")
    if not db_claim.proof_data:
        raise HTTPException(status_code=400, detail="Missing ZK proof: run generate-proof first")
    if not db_claim.tx_hash:
        raise HTTPException(status_code=400, detail="Missing blockchain log: run log-blockchain first")
    if not services.verify_zk_proof(db_claim.id, db_claim.proof_data):
        raise HTTPException(status_code=400, detail="ZK proof invalid")
    db_claim.status = "approved"
    db_claim.payout_amount = db_claim.amount or "20000"
    db.commit()
    db.refresh(db_claim)
    return db_claim

@app.post("/admin/claims/{id}/reject", response_model=schemas.ClaimResponse)
def admin_reject_claim(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_admin_user)):
    db_claim = db.query(models.Claim).filter(models.Claim.id == id).first()
    if not db_claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    db_claim.status = "rejected"
    db_claim.payout_amount = None
    db.commit()
    db.refresh(db_claim)
    return db_claim

@app.post("/farms/{id}/mint-nft", response_model=schemas.FarmResponse)
def mint_farm_nft(id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_farm = db.query(models.Farm).filter(models.Farm.id == id, models.Farm.user_id == current_user.id).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found")

    latest_metric = db.query(models.FarmMetric).filter(models.FarmMetric.farm_id == id).order_by(models.FarmMetric.captured_at.desc()).first()
    if not latest_metric:
        raise HTTPException(status_code=400, detail="Farm has no metrics to mint NFT")

    nft_url = nft_service.generate_farm_nft(
        farm_id=id,
        risk_level=latest_metric.risk_level,
        ndvi=latest_metric.ndvi_avg
    )

    db_farm.nft_url = nft_url
    db.commit()
    db.refresh(db_farm)
    return db_farm


@app.get("/api/insurance/eligibility/{farm_id}", tags=["Insurance"])
def insurance_eligibility(farm_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Parametric eligibility check: latest risk vs 0.6 threshold."""
    db_farm = db.query(models.Farm).filter(models.Farm.id == farm_id, models.Farm.user_id == current_user.id).first()
    if not db_farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    m = db.query(models.FarmMetric).filter(models.FarmMetric.farm_id == farm_id).order_by(models.FarmMetric.captured_at.desc()).first()
    if not m:
        raise HTTPException(status_code=400, detail="No metrics yet")
    risk = float(m.risk_probability)
    return {"farm_id": farm_id, "risk_probability": risk, "threshold": 0.6, "eligible": risk >= 0.6, "metric_id": m.id}

@app.post("/api/demo/full-claim", tags=["Demo"])
def demo_full_claim(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """One-click 30-second judge demo flow: creates farm metric -> creates claim -> generates ZK proof -> logs on-chain."""
    if os.getenv("ENV") == "prod":
        raise HTTPException(status_code=403, detail="Demo endpoint disabled in prod")

    # Find or create a demo farm
    db_farm = db.query(models.Farm).filter(models.Farm.user_id == current_user.id).first()
    if not db_farm:
        db_farm = models.Farm(
            user_id=current_user.id,
            name="Demo Punjab Wheat Farm",
            lat="30.9010",
            lng="75.8573",
            area_hectares="2.5",
            crop_type="Wheat"
        )
        db.add(db_farm)
        db.commit()
        db.refresh(db_farm)

    # 1. High risk metric (78%)
    demo_metric = models.FarmMetric(
        farm_id=db_farm.id,
        ndvi_avg="0.22",
        rainfall_mm="4.2",
        temp_c="39.5",
        humidity="30",
        risk_level="Critical Drought",
        risk_probability="0.78",
        source="demo_simulation"
    )
    db.add(demo_metric)
    db.commit()
    db.refresh(demo_metric)

    # 2. Compute claim amount (2.5 ha * 20000 = 50,000 INR)
    amount_inr = int(round(float(db_farm.area_hectares or 1.0) * 20000))

    # 3. Create claim
    new_claim = models.Claim(
        farm_id=db_farm.id,
        user_id=current_user.id,
        metric_id=demo_metric.id,
        status="pending",
        is_eligible=True,
        amount=str(amount_inr),
        payout_amount=None
    )
    db.add(new_claim)
    db.commit()
    db.refresh(new_claim)

    # 4. Generate ZK Proof
    proof_json = services.generate_zk_proof(new_claim.id, 0.78)
    new_claim.proof_data = proof_json

    # 5. Log to blockchain
    tx_hash = services.log_to_blockchain(new_claim.id, proof_json)
    new_claim.tx_hash = tx_hash
    db.commit()
    db.refresh(new_claim)

    return {
        "status": "success",
        "message": "30-second judge demo flow executed successfully",
        "farm_id": db_farm.id,
        "claim_id": new_claim.id,
        "amount": new_claim.amount,
        "tx_hash": new_claim.tx_hash,
        "zk_proof_generated": True
    }




