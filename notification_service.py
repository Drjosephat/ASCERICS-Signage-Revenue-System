import os
import httpx


def _normalize_tz_phone(phone: str) -> str:
    clean = phone.strip().replace(" ", "").replace("-", "").replace("+", "")
    if clean.startswith("0") and len(clean) == 10:
        return "255" + clean[1:]
    return clean


async def send_consolidated_demand_sms(
    phone_number: str,
    company_name: str,
    item_count: int,
    total_payable_tzs: float,
    reference_number: str,
    due_date: str,
    pdf_download_url: str,
):
    """
    Sends an automated 7-Day Demand Notice SMS using NextSMS API v2
    with Sender ID 'ASCERICS' and direct link to TAUSI welcome portal.
    """
    formatted_phone = _normalize_tz_phone(phone_number)
    sender_id = os.getenv("SMS_SENDER_ID", "ASCERICS").strip()
    nextsms_token = os.getenv("NEXTSMS_AUTH_TOKEN", "").strip()

    tausi_welcome_link = ""

    sms_text = (
        f"NOTISI YA SIKU 7 ({reference_number}): {company_name}, unadaiwa "
        f"TSH {total_payable_tzs:,.0f}/= kwa mabango/matangazo ({item_count}). "
        f"Lipa kabla ya {due_date} kupitia mfumo wa TAUSI ({tausi_welcome_link}). "
        f"Pakua barua yako: {pdf_download_url}"
    )

    if nextsms_token:
        nextsms_v2_url = ""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                nextsms_v2_url,
                headers={
                    "Authorization": f"Bearer {nextsms_token}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": sender_id,
                    "to": formatted_phone,
                    "text": sms_text,
                },
                timeout=15.0,
            )
            print(
                f"[NEXTSMS v2 | SENDER: {sender_id}] Status {resp.status_code}: {resp.text}")
            return

    print("\n" + "=" * 68)
    print(
        f"[SMS SIMULATION | SENDER ID: {sender_id} | TO: +{formatted_phone}]")
    print(sms_text)
    print("=" * 68 + "\n")
