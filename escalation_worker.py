import asyncio
import os
import asyncpg
import httpx
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
BASE_URL = os.getenv("BASE_URL", "https://ascerics.com")
SENDER_ID = os.getenv("SMS_SENDER_ID", "ASCERICS").strip()


def _normalize_tz_phone(phone: str) -> str:
    clean = phone.strip().replace(" ", "").replace("-", "").replace("+", "")
    if clean.startswith("0") and len(clean) == 10:
        return "255" + clean[1:]
    return clean


async def dispatch_sms(phone_number: str, message_text: str):
    """Sends SMS via NextSMS API v2 under Sender ID 'ASCERICS'."""
    formatted_phone = _normalize_tz_phone(phone_number)
    nextsms_token = os.getenv("NEXTSMS_AUTH_TOKEN", "").strip()

    if nextsms_token:
        nextsms_v2_url = "https://messaging-service.co.tz"
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                nextsms_v2_url,
                headers={
                    "Authorization": f"Bearer {nextsms_token}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": SENDER_ID,
                    "to": formatted_phone,
                    "text": message_text,
                },
                timeout=15.0,
            )
            print(
                f"[NEXTSMS v2 ESCALATION | {SENDER_ID}] Status {resp.status_code}: {resp.text}")
            return

    print(
        f"[ESCALATION SMS SIMULATION | SENDER: {SENDER_ID} | TO: +{formatted_phone}] {message_text}")


async def process_7day_demand_escalations():
    conn = await asyncpg.connect(DATABASE_URL)
    tausi_welcome_link = "https://tamisemi.go.tz"

    try:
        # 1. Day 5 Warning (48 hours remaining before 7-day statutory deadline)
        reminder_query = """
            SELECT n.id, n.reference_number, n.total_payable_tzs, n.due_date,
                   t.company_or_owner_name AS company_name, t.phone_number
            FROM consolidated_notices n
            JOIN taxpayers t ON n.taxpayer_id = t.id
            WHERE n.status = 'PENDING_7_DAYS'
              AND n.due_date BETWEEN NOW() AND NOW() + INTERVAL '48 hours';
        """
        reminders = await conn.fetch(reminder_query)
        for row in reminders:
            due_str = row["due_date"].strftime("%d/%m/%Y")
            safe_ref = row["reference_number"].replace("/", "_")
            pdf_url = f"{BASE_URL}/static/notices/Demand_Notice_{safe_ref}.pdf"
            msg = (
                f"KUMBUSHO LA SIKU 2 ({row['reference_number']}): {row['company_name']}, "
                f"imesalia saa 48 kulipa TSH {float(row['total_payable_tzs']):,.0f}/= kabla ya "
                f"{due_str} kupitia mfumo wa TAUSI ({tausi_welcome_link}). Pakua barua: {pdf_url}"
            )
            await dispatch_sms(row["phone_number"], msg)

        # 2. Day 8 Escalation: Flag expired 7-day notices as OVERDUE for Field Enforcement
        overdue_query = """
            UPDATE consolidated_notices n
            SET status = 'OVERDUE'
            FROM taxpayers t
            WHERE n.taxpayer_id = t.id
              AND n.status = 'PENDING_7_DAYS'
              AND n.due_date < NOW()
            RETURNING n.id, n.reference_number, n.total_payable_tzs,
                      t.company_or_owner_name AS company_name, t.phone_number;
        """
        overdue_rows = await conn.fetch(overdue_query)
        for row in overdue_rows:
            msg = (
                f"NOTISI IMEISHA MUDA ({row['reference_number']}): {row['company_name']}, "
                f"siku 7 za kulipa TSH {float(row['total_payable_tzs']):,.0f}/= zimepita. "
                f"Timu ya ukaguzi itachukua hatua za kisheria na kuondoa mabango husika."
            )
            await dispatch_sms(row["phone_number"], msg)

        print(
            f"Escalation check complete: {len(reminders)} reminders sent, {len(overdue_rows)} flagged OVERDUE.")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(process_7day_demand_escalations())
