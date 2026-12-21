import os
import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
pool: asyncpg.Pool | None = None


async def connect_db():
    global pool
    pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)


async def close_db():
    if pool:
        await pool.close()


async def check_duplicate_signage(lat: float, lon: float, radius_meters: float = 5.0):
    """
    Uses PostGIS ST_DWithin to check if another poster was already registered
    within 5 meters of this GPS coordinate in the last 365 days.
    """
    query = """
        SELECT id, business_name, control_number, invoice_status, created_at
        FROM signage_records
        WHERE ST_DWithin(
            gps_location,
            ST_SetSRID(ST_MakePoint($1, $2), 4326)::geography,
            $3
        )
        AND created_at > NOW() - INTERVAL '365 days'
        LIMIT 1;
    """
    async with pool.acquire() as conn:
        return await conn.fetchrow(query, lon, lat, radius_meters)


async def get_tariff_rate(region: str, zone_name: str, sign_type: str) -> float:
    """Fetches the exact per-sqm tax rate from the database."""
    query = """
        SELECT rate_per_sqm_tzs
        FROM tariff_zones
        WHERE LOWER(region) = LOWER($1)
          AND LOWER(zone_name) = LOWER($2)
          AND UPPER(sign_type) = UPPER($3)
        LIMIT 1;
    """
    async with pool.acquire() as conn:
        row = await conn.fetchrow(query, region, zone_name, sign_type)
        if row:
            return float(row["rate_per_sqm_tzs"])
        return 25000.00


async def generate_municipal_reference() -> str:
    """Generates sequential Arusha City Council style reference: BC.9/42/01A/0682"""
    query = "SELECT COUNT(*) FROM consolidated_notices;"
    async with pool.acquire() as conn:
        count = await conn.fetchval(query)
        next_seq = 682 + int(count or 0)
        return f"BC.9/42/01A/{next_seq:04d}"


async def check_duplicate_item_gps(lat: float, lon: float, radius_meters: float = 4.0):
    """Prevents double-billing the same stationary building bango within ~4 meters."""
    deg_tol = radius_meters / 111320.0
    query = """
        SELECT i.location_name, n.reference_number, n.status
        FROM notice_signage_items i
        JOIN consolidated_notices n ON i.notice_id = n.id
        WHERE i.asset_category = 'BUILDING_SIGN'
          AND ABS(i.latitude - $1) < $3
          AND ABS(i.longitude - $2) < $3
          AND i.created_at > NOW() - INTERVAL '300 days'
        LIMIT 1;
    """
    async with pool.acquire() as conn:
        return await conn.fetchrow(query, lat, lon, deg_tol)
