from fastapi.responses import FileResponse, HTMLResponse
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
import shutil
import json
import uuid
import os

from measurement_engine import measure_rooftop_sign_in_feet, generate_measurement_hash
from pdf_generator import generate_consolidated_demand_notice
from notification_service import send_consolidated_demand_sms
from ai_vision import analyze_signage_image
from auth import hash_password, verify_password, create_access_token, require_role
from id_verification import verify_tin_number, verify_nida_number
import database as db

UPLOAD_DIR = "uploads"
NOTICE_DIR = "notices"
DASHBOARD_DIR = "dashboard"
AGENT_DIR = "agent"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(NOTICE_DIR, exist_ok=True)
os.makedirs(DASHBOARD_DIR, exist_ok=True)
os.makedirs(AGENT_DIR, exist_ok=True)

BASE_URL = os.getenv("BASE_URL", "https" + chr(58) +
                     "//mabango." + "ascerics.com")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect_db()
    yield
    await db.close_db()

app = FastAPI(title="ASCERICS Municipal Signage Revenue API",
              lifespan=lifespan)


@app.middleware("http")
async def ensure_db_pool(request, call_next):
    if db.pool is None:
        await db.connect_db()
    return await call_next(request)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.mount("/static/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/static/notices", StaticFiles(directory=NOTICE_DIR), name="notices")
app.mount("/dashboard", StaticFiles(directory=DASHBOARD_DIR,
          html=True), name="dashboard")
app.mount("/agent", StaticFiles(directory=AGENT_DIR, html=True), name="agent")


@app.post("/api/v1/auth/register-user")
async def create_system_user(
    agent_code: str = Form(...),
    full_name: str = Form(...),
    phone_number: str = Form(...),
    role: str = Form(...),
    assigned_region: str = Form(...),
    password: str = Form(...),
):
    try:
        if db.pool is None:
            await db.connect_db()
        hashed = hash_password(password)
        query = (
            "INSERT INTO system_users (agent_code, full_name, phone_number, role, assigned_region, password_hash) "
            "VALUES ($1, $2, $3, $4, $5, $6) RETURNING id::text, agent_code, role;"
        )
        async with db.pool.acquire() as conn:
            user = await conn.fetchrow(
                query, agent_code, full_name, phone_number, role.upper(), assigned_region, hashed
            )
            return {"status": "USER_CREATED", "user": dict(user)}
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"{type(e).__name__}: {str(e)}")


@app.get("/", response_class=HTMLResponse)
async def portal_gateway():
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Ascerics Municipal Signage Revenue System</title>
  <style>
    * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
    body { margin: 0; min-height: 100vh; background: linear-gradient(135deg, #0f172a 0%, #102442 60%, #1e3a8a 100%); color: #f8fafc; display: flex; flex-direction: column; justify-content: center; align-items: center; padding: 20px; }
    .wrap { max-width: 760px; width: 100%; text-align: center; }
    .pill { display: inline-block; background: rgba(234, 179, 8, 0.16); color: #fde047; border: 1px solid rgba(234, 179, 8, 0.4); padding: 6px 14px; border-radius: 999px; font-size: 12px; font-weight: 700; letter-spacing: 0.5px; margin-bottom: 14px; }
    h1 { margin: 0 0 8px; font-size: 28px; letter-spacing: -0.3px; }
    p.sub { margin: 0 0 28px; color: #cbd5e1; font-size: 14.5px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 18px; text-align: left; }
    .card { background: #ffffff; color: #0f172a; border-radius: 14px; padding: 24px; box-shadow: 0 12px 30px rgba(0,0,0,0.28); display: flex; flex-direction: column; justify-content: space-between; border-top: 5px solid #0284c7; }
    .card.exec { border-top-color: #d97706; }
    .card h2 { margin: 0 0 8px; font-size: 19px; color: #102442; }
    .card p { margin: 0 0 20px; font-size: 13.5px; color: #475569; line-height: 1.5; }
    .btn { display: block; text-align: center; text-decoration: none; padding: 12px 16px; border-radius: 8px; font-weight: 700; font-size: 14px; color: #ffffff; background: #0284c7; }
    .btn.gold { background: #102442; }
    footer { margin-top: 32px; font-size: 12px; color: #94a3b8; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="pill">HALMASHAURI YA JIJI ARUSHA &bull; ASC-LEVY PLATFORM</div>
    <h1>Ascerics Signage Revenue Portal</h1>
    <p class="sub">Select your operational workspace to continue</p>
    <div class="grid">
      <div class="card">
        <div>
          <h2>Field Agent Portal</h2>
          <p>Capture mabango &amp; branded vehicles in Feet, verify TIN/NIDA details, and issue 7-Day Demand Notices on site.</p>
        </div>
        <a class="btn" href="/agent/">Open Field Agent Login &rarr;</a>
      </div>
      <div class="card exec">
        <div>
          <h2>Supervisor &amp; Enforcement Portal</h2>
          <p>Monitor live GIS pins, reconcile TAUSI Control Numbers, manage tariffs &amp; staff, and log physical takedowns.</p>
        </div>
        <a class="btn gold" href="/dashboard/">Open Executive Login &rarr;</a>
      </div>
    </div>
    <footer>ASCERICS LIMITED &bull; Ngorongoro Building, 3rd Floor, Arusha &bull; TIN: 128-410-708</footer>
  </div>
</body>
</html>"""


@app.post("/api/v1/auth/login")
async def login_user(agent_code: str = Form(...), password: str = Form(...)):
    query = (
        "SELECT id::text, agent_code, full_name, role, assigned_region, password_hash "
        "FROM system_users WHERE agent_code = $1 AND is_active = TRUE;"
    )
    async with db.pool.acquire() as conn:
        user = await conn.fetchrow(query, agent_code)
        if not user or not verify_password(password, user["password_hash"]):
            raise HTTPException(
                status_code=401, detail="Invalid agent code or password.")
        token = create_access_token({
            "sub": user["id"],
            "agent_code": user["agent_code"],
            "role": user["role"],
            "region": user["assigned_region"],
        })
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "agent_code": user["agent_code"],
                "full_name": user["full_name"],
                "role": user["role"],
                "region": user["assigned_region"],
            },
        }


@app.get("/api/v1/verify-id")
async def verify_taxpayer_ids(
    tin: str | None = None,
    nida: str | None = None,
    user: dict = Depends(require_role(["FIELD_AGENT", "ADMIN_SUPERVISOR"])),
):
    response = {}
    if tin:
        response["tin_result"] = await verify_tin_number(tin)
    if nida:
        response["nida_result"] = await verify_nida_number(nida)
    return response


@app.post("/api/v1/signage/scan-item")
async def scan_signage_item(
    distance_feet: float = Form(35.0),
    tilt_degrees: float = Form(0.0),
    sign_type: str = Form("NILL"),
    quantity: int = Form(1),
    sides: int = Form(1),
    manual_corners_json: str | None = Form(None),
    manual_length_ft: float | None = Form(None),
    manual_width_ft: float | None = Form(None),
    photo: UploadFile = File(...),
    user: dict = Depends(require_role(["FIELD_AGENT", "ADMIN_SUPERVISOR"])),
):
    """Measures a rooftop bango or vehicle poster in Feet (Camera Auto or Physical Tape Override)."""
    item_id = str(uuid.uuid4())
    raw_filename = f"item_{item_id}_raw.jpg"
    ver_filename = f"item_{item_id}_verified.jpg"
    raw_path = os.path.join(UPLOAD_DIR, raw_filename)
    annotated_path = os.path.join(UPLOAD_DIR, ver_filename)

    with open(raw_path, "wb") as buffer:
        shutil.copyfileobj(photo.file, buffer)

    corners = json.loads(manual_corners_json) if manual_corners_json else None

    try:
        measured = measure_rooftop_sign_in_feet(
            image_path=raw_path,
            annotated_output_path=annotated_path,
            distance_feet=distance_feet,
            tilt_degrees=tilt_degrees,
            sign_type=sign_type,
            quantity=quantity,
            sides=sides,
            manual_corners=corners,
        )
    except ValueError as e:
        if manual_length_ft and manual_width_ft:
            shutil.copy(raw_path, annotated_path)
            clean_type = "ILL" if sign_type.strip().upper() == "ILL" else "NILL"
            rate_tzs = 10000.0 if clean_type == "ILL" else 7000.0
            measured = {
                "length_ft": round(float(manual_length_ft), 2),
                "width_ft": round(float(manual_width_ft), 2),
                "quantity": int(quantity),
                "sides": int(sides),
                "area_sqft": 0.0,
                "sign_type": clean_type,
                "rate_per_sqft_tzs": rate_tzs,
                "amount_tzs": 0.0,
                "measurement_method": "MANUAL_TAPE_VERIFIED",
            }
        else:
            if os.path.exists(raw_path):
                os.remove(raw_path)
            raise HTTPException(status_code=422, detail=str(e))

    # Apply Physical Tape Override if agent entered manual measurements
    is_manual = False
    if manual_length_ft and manual_width_ft and float(manual_length_ft) > 0 and float(manual_width_ft) > 0:
        is_manual = True
        length_ft = round(float(manual_length_ft), 2)
        width_ft = round(float(manual_width_ft), 2)
        total_sqft = round(float(length_ft * width_ft *
                           int(quantity) * int(sides)), 2)
        amount_tzs = round(
            float(total_sqft * measured["rate_per_sqft_tzs"]), 2)
        measured["length_ft"] = length_ft
        measured["width_ft"] = width_ft
        measured["area_sqft"] = total_sqft
        measured["amount_tzs"] = amount_tzs
        measured["measurement_method"] = "MANUAL_TAPE_VERIFIED"

    lock_hash = generate_measurement_hash(
        item_id, measured["length_ft"], measured["width_ft"], measured["amount_tzs"]
    )
    ai_insights = analyze_signage_image(raw_path)

    return {
        "item_id": item_id,
        "raw_image_path": raw_path,
        "annotated_image_path": annotated_path,
        "verified_image_url": f"{BASE_URL}/static/uploads/{ver_filename}",
        "locked_measurement": {
            **measured,
            "measurement_hash": lock_hash,
            "editable_by_agent": is_manual,
        },
        "ai_extracted_details": ai_insights,
    }


@app.post("/api/v1/notices/generate-consolidated")
async def create_consolidated_demand_notice(
    company_name: str = Form(...),
    contact_person: str = Form(""),
    phone_number: str = Form(...),
    nida_number: str = Form(...),
    tin_number: str = Form(...),
    postal_address: str = Form("ARUSHA"),
    region: str = Form("Arusha"),
    outstanding_arrears_tzs: float = Form(0.0),
    arrears_period: str = Form("2025-2026"),
    items_json: str = Form(...),
    user: dict = Depends(require_role(["FIELD_AGENT", "ADMIN_SUPERVISOR"])),
):
    try:
        if db.pool is None:
            await db.connect_db()

        tin_check = await verify_tin_number(tin_number)
        if not tin_check.get("valid"):
            raise HTTPException(status_code=422, detail=tin_check.get(
                "error", "Invalid 9-digit TIN number."))

        nida_check = await verify_nida_number(nida_number)
        if not nida_check.get("valid"):
            raise HTTPException(status_code=422, detail=nida_check.get(
                "error", "Invalid 20-digit NIDA number."))

        items = json.loads(items_json)
        if not items:
            raise HTTPException(
                status_code=400, detail="Add at least one bango or vehicle before issuing a notice."
            )

        agent_code = user.get("agent_code", "AGT-01")
        ref_number = await db.generate_municipal_reference()
        safe_ref = ref_number.replace("/", "_")
        pdf_filename = f"Demand_Notice_{safe_ref}.pdf"
        pdf_path = os.path.join(NOTICE_DIR, pdf_filename)

        current_bill = sum(float(i["amount_tzs"]) for i in items)
        total_payable = round(current_bill + float(outstanding_arrears_tzs), 2)
        issued_at = datetime.now()
        due_date = issued_at + timedelta(days=7)

        async with db.pool.acquire() as conn:
            async with conn.transaction():
                taxpayer_id = await conn.fetchval(
                    "INSERT INTO taxpayers (company_or_owner_name, contact_person, phone_number, nida_number, tin_number, postal_address, outstanding_arrears_tzs, arrears_period) "
                    "VALUES ($1, $2, $3, $4, $5, $6, $7, $8) RETURNING id;",
                    company_name.strip(),
                    contact_person.strip(),
                    phone_number.strip(),
                    nida_number.strip(),
                    tin_number.strip(),
                    postal_address.strip(),
                    float(outstanding_arrears_tzs),
                    arrears_period.strip(),
                )

                notice_id = await conn.fetchval(
                    "INSERT INTO consolidated_notices (reference_number, taxpayer_id, agent_id, region, current_bill_tzs, outstanding_tzs, total_payable_tzs, pdf_path, due_date) "
                    "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9) RETURNING id;",
                    ref_number,
                    taxpayer_id,
                    agent_code,
                    region,
                    current_bill,
                    float(outstanding_arrears_tzs),
                    total_payable,
                    pdf_path,
                    due_date,
                )

                for idx, item in enumerate(items, start=1):
                    lat = float(item.get("latitude", -3.3685))
                    lon = float(item.get("longitude", 36.6945)) + \
                        (idx * 0.00001)
                    await conn.execute(
                        "INSERT INTO notice_signage_items ("
                        "notice_id, agent_id, asset_category, plate_number, location_name, ward_street, "
                        "latitude, longitude, sign_type, quantity, sides, length_ft, width_ft, "
                        "area_sqft, rate_per_sqft_tzs, amount_tzs, measurement_method, measurement_hash, "
                        "raw_image_path, annotated_image_path"
                        ") VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18, $19, $20);",
                        notice_id,
                        agent_code,
                        item.get("asset_category", "BUILDING_SIGN"),
                        item.get("plate_number") or None,
                        item["location_name"],
                        item.get("ward_street", ""),
                        lat,
                        lon,
                        item["sign_type"],
                        int(item["quantity"]),
                        int(item["sides"]),
                        float(item["length_ft"]),
                        float(item["width_ft"]),
                        float(item["area_sqft"]),
                        float(item["rate_per_sqft_tzs"]),
                        float(item["amount_tzs"]),
                        item.get("measurement_method", "GUIDED_GYRO_AUTO"),
                        item["measurement_hash"],
                        item["raw_image_path"],
                        item["annotated_image_path"],
                    )

        notice_payload = {
            "reference_number": ref_number,
            "issued_date": issued_at.strftime("%d/%m/%Y"),
            "due_date": due_date.strftime("%d/%m/%Y"),
            "company_name": company_name,
            "postal_address": postal_address,
            "phone_number": phone_number,
            "tin_number": tin_number,
            "nida_number": nida_number,
            "current_bill_tzs": current_bill,
            "outstanding_tzs": float(outstanding_arrears_tzs),
            "arrears_period": arrears_period,
            "total_payable_tzs": total_payable,
            "items": items,
        }
        generate_consolidated_demand_notice(notice_payload, pdf_path)

        pdf_url = f"{BASE_URL}/static/notices/{pdf_filename}"
        await send_consolidated_demand_sms(
            phone_number=phone_number,
            company_name=company_name,
            item_count=len(items),
            total_payable_tzs=total_payable,
            reference_number=ref_number,
            due_date=due_date.strftime("%d/%m/%Y"),
            pdf_download_url=pdf_url,
        )

        return {
            "status": "CONSOLIDATED_NOTICE_ISSUED",
            "notice_id": str(notice_id),
            "reference_number": ref_number,
            "item_count": len(items),
            "current_bill_tzs": current_bill,
            "outstanding_tzs": float(outstanding_arrears_tzs),
            "total_payable_tzs": total_payable,
            "due_date": due_date.strftime("%d/%m/%Y"),
            "pdf_url": pdf_url,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"{type(e).__name__}: {str(e)}")


@app.get("/api/v1/agent/my-work")
async def get_agent_dashboard(user: dict = Depends(require_role(["FIELD_AGENT", "ADMIN_SUPERVISOR"]))):
    agent_code = user.get("agent_code")
    query = (
        "SELECT n.id::text, n.reference_number, t.company_or_owner_name AS company_name, t.phone_number, "
        "n.region, n.current_bill_tzs, n.outstanding_tzs, n.total_payable_tzs, n.tausi_control_number, "
        "n.status, n.issued_at, n.due_date, "
        "(SELECT COUNT(*) FROM notice_signage_items i WHERE i.notice_id = n.id) AS item_count "
        "FROM consolidated_notices n "
        "JOIN taxpayers t ON n.taxpayer_id = t.id "
        "WHERE n.agent_id = $1 "
        "ORDER BY n.issued_at DESC LIMIT 100;"
    )
    async with db.pool.acquire() as conn:
        rows = await conn.fetch(query, agent_code)
        return [dict(r) for r in rows]


@app.post("/api/v1/notices/{notice_id}/tausi-control")
async def save_tausi_control_number(
    notice_id: str,
    tausi_control_number: str = Form(...),
    mark_paid: bool = Form(False),
    user: dict = Depends(require_role(["FIELD_AGENT", "ADMIN_SUPERVISOR"])),
):
    new_status = "PAID" if mark_paid else "PENDING_7_DAYS"
    query = (
        "UPDATE consolidated_notices SET tausi_control_number = $2, status = $3 "
        "WHERE id = $1::uuid RETURNING id::text, reference_number, tausi_control_number, status;"
    )
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow(query, notice_id, tausi_control_number.strip(), new_status)
        if not row:
            raise HTTPException(status_code=404, detail="Notice not found.")
        return dict(row)


@app.get("/api/v1/signage/list")
async def list_all_consolidated_notices(
    region: str | None = None,
    status: str | None = None,
    agent_id: str | None = None,
    user: dict = Depends(require_role(
        ["ADMIN_SUPERVISOR", "ENFORCEMENT_OFFICER"])),
):
    effective_region = user.get("region") if user.get(
        "role") == "ENFORCEMENT_OFFICER" else region
    query = (
        "SELECT n.id::text, n.reference_number, n.agent_id, t.company_or_owner_name AS business_name, "
        "t.contact_person AS owner_name, t.phone_number, n.region, "
        "COALESCE((SELECT string_agg(i.location_name || COALESCE(' [' || i.plate_number || ']', ''), ', ') FROM notice_signage_items i WHERE i.notice_id = n.id), '') AS ward_street, "
        "COALESCE((SELECT i.latitude FROM notice_signage_items i WHERE i.notice_id = n.id LIMIT 1), -3.3685) AS latitude, "
        "COALESCE((SELECT i.longitude FROM notice_signage_items i WHERE i.notice_id = n.id LIMIT 1), 36.6945) AS longitude, "
        "n.total_payable_tzs AS total_tax_tzs, COALESCE(n.tausi_control_number, 'TAUSI-PENDING') AS control_number, "
        "n.status AS invoice_status, n.due_date, n.issued_at AS created_at, "
        "(SELECT COUNT(*) FROM notice_signage_items i WHERE i.notice_id = n.id) AS item_count "
        "FROM consolidated_notices n "
        "JOIN taxpayers t ON n.taxpayer_id = t.id "
        "WHERE ($1::text IS NULL OR LOWER(n.region) = LOWER($1)) "
        "AND ($2::text IS NULL OR UPPER(n.status) = UPPER($2)) "
        "AND ($3::text IS NULL OR LOWER(n.agent_id) = LOWER($3)) "
        "ORDER BY n.issued_at DESC LIMIT 200;"
    )
    async with db.pool.acquire() as conn:
        rows = await conn.fetch(query, effective_region, status, agent_id)
        return [dict(r) for r in rows]


@app.get("/api/v1/admin/agent-analytics")
async def get_agent_performance_analytics(
    user: dict = Depends(require_role(["ADMIN_SUPERVISOR"])),
):
    """Returns per-agent productivity metrics and monthly growth trends for management planning."""
    agent_query = (
        "SELECT u.agent_code, u.full_name, u.assigned_region, u.is_active, "
        "COUNT(DISTINCT n.id) AS notices_issued, "
        "COALESCE((SELECT COUNT(*) FROM notice_signage_items i WHERE i.agent_id = u.agent_code), 0) AS total_assets_captured, "
        "COALESCE(SUM(n.total_payable_tzs), 0) AS total_billed_tzs, "
        "COALESCE(SUM(CASE WHEN n.status = 'PAID' THEN n.total_payable_tzs ELSE 0 END), 0) AS collected_tzs, "
        "COALESCE(SUM(CASE WHEN n.status = 'OVERDUE' THEN 1 ELSE 0 END), 0) AS overdue_count "
        "FROM system_users u "
        "LEFT JOIN consolidated_notices n ON LOWER(n.agent_id) = LOWER(u.agent_code) "
        "WHERE u.role = 'FIELD_AGENT' "
        "GROUP BY u.agent_code, u.full_name, u.assigned_region, u.is_active "
        "ORDER BY total_billed_tzs DESC;"
    )

    trend_query = (
        "SELECT TO_CHAR(DATE_TRUNC('month', issued_at), 'YYYY-MM') AS month_label, "
        "COUNT(id) AS notice_count, "
        "COALESCE(SUM(total_payable_tzs), 0) AS billed_tzs, "
        "COALESCE(SUM(CASE WHEN status = 'PAID' THEN total_payable_tzs ELSE 0 END), 0) AS paid_tzs "
        "FROM consolidated_notices "
        "GROUP BY DATE_TRUNC('month', issued_at) "
        "ORDER BY DATE_TRUNC('month', issued_at) ASC LIMIT 12;"
    )

    async with db.pool.acquire() as conn:
        agents = [dict(r) for r in await conn.fetch(agent_query)]
        trends = [dict(r) for r in await conn.fetch(trend_query)]
        return {"agents": agents, "monthly_trends": trends}


@app.get("/api/v1/admin/tariffs")
async def list_tariffs(user: dict = Depends(require_role(["ADMIN_SUPERVISOR"]))):
    query = "SELECT id::text, region, zone_name, sign_type, rate_per_sqm_tzs FROM tariff_zones ORDER BY region ASC;"
    async with db.pool.acquire() as conn:
        rows = await conn.fetch(query)
        return [dict(r) for r in rows]


@app.post("/api/v1/admin/tariffs")
async def save_tariff_rate(
    region: str = Form(...),
    zone_name: str = Form(...),
    sign_type: str = Form(...),
    rate_per_sqm_tzs: float = Form(...),
    user: dict = Depends(require_role(["ADMIN_SUPERVISOR"])),
):
    async with db.pool.acquire() as conn:
        existing = await conn.fetchrow(
            "SELECT id FROM tariff_zones WHERE LOWER(region) = LOWER($1) AND LOWER(zone_name) = LOWER($2) AND UPPER(sign_type) = UPPER($3)",
            region.strip(),
            zone_name.strip(),
            sign_type.strip(),
        )
        if existing:
            await conn.execute(
                "UPDATE tariff_zones SET rate_per_sqm_tzs = $1 WHERE id = $2",
                rate_per_sqm_tzs,
                existing["id"],
            )
            return {"status": "TARIFF_UPDATED"}

        await conn.execute(
            "INSERT INTO tariff_zones (region, zone_name, sign_type, rate_per_sqm_tzs) VALUES ($1, $2, $3, $4)",
            region.strip(),
            zone_name.strip(),
            sign_type.strip().upper(),
            rate_per_sqm_tzs,
        )
        return {"status": "TARIFF_CREATED"}


@app.delete("/api/v1/admin/tariffs/{tariff_id}")
async def delete_tariff(tariff_id: int, user: dict = Depends(require_role(["ADMIN_SUPERVISOR"]))):
    async with db.pool.acquire() as conn:
        await conn.execute("DELETE FROM tariff_zones WHERE id = $1;", tariff_id)
        return {"status": "TARIFF_DELETED"}


@app.get("/api/v1/admin/users")
async def list_system_users(user: dict = Depends(require_role(["ADMIN_SUPERVISOR"]))):
    query = "SELECT id::text, agent_code, full_name, phone_number, role, assigned_region, is_active FROM system_users ORDER BY created_at DESC;"
    async with db.pool.acquire() as conn:
        rows = await conn.fetch(query)
        return [dict(r) for r in rows]


@app.patch("/api/v1/admin/users/{user_id}/toggle")
async def toggle_user_status(user_id: str, user: dict = Depends(require_role(["ADMIN_SUPERVISOR"]))):
    async with db.pool.acquire() as conn:
        row = await conn.fetchrow("UPDATE system_users SET is_active = NOT is_active WHERE id = $1::uuid RETURNING is_active;", user_id)
        return {"status": "UPDATED", "is_active": row["is_active"]}


@app.delete("/api/v1/admin/users/{user_id}")
async def delete_system_user(user_id: str, user: dict = Depends(require_role(["ADMIN_SUPERVISOR"]))):
    async with db.pool.acquire() as conn:
        await conn.execute("DELETE FROM system_users WHERE id = $1::uuid", user_id)
        return {"status": "USER_DELETED"}


@app.post("/api/v1/enforcement/mark-removed")
async def mark_signage_removed(
    record_id: str = Form(...),
    officer_id: str = Form(...),
    removal_notes: str = Form(...),
    evidence_photo: UploadFile = File(...),
    user: dict = Depends(require_role(
        ["ENFORCEMENT_OFFICER", "ADMIN_SUPERVISOR"])),
):
    evidence_path = os.path.join(UPLOAD_DIR, f"{record_id}_removed.jpg")
    with open(evidence_path, "wb") as buffer:
        shutil.copyfileobj(evidence_photo.file, buffer)

    query = "UPDATE consolidated_notices SET status = 'REMOVED_ENFORCED' WHERE id = $1::uuid RETURNING id::text, reference_number;"
    async with db.pool.acquire() as conn:
        updated = await conn.fetchrow(query, record_id)
        if not updated:
            raise HTTPException(
                status_code=404, detail="Notice record not found.")
        return {"status": "ENFORCEMENT_LOGGED", "record_id": updated["id"]}
