import os
import re
import httpx


async def verify_tin_number(tin_number: str) -> dict:
    """
    Validates 9-digit Tanzanian TIN format and queries TRA / e-GA API if configured.
    """
    clean_tin = re.sub(r"[\s\-]", "", tin_number.strip())
    if not re.match(r"^\d{9}$", clean_tin):
        return {"valid": False, "error": "TIN must be exactly 9 digits."}

    tra_api_url = os.getenv("TRA_TIN_API_URL", "")
    tra_api_key = os.getenv("TRA_TIN_API_KEY", "")

    if tra_api_url and tra_api_key:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{tra_api_url}/{clean_tin}",
                headers={"Authorization": f"Bearer {tra_api_key}"},
                timeout=10.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "valid": True,
                    "tin": clean_tin,
                    "registered_name": data.get("taxpayer_name"),
                    "source": "TRA_LIVE_API",
                }

    # Format-validated fallback when external government API key is pending
    return {
        "valid": True,
        "tin": clean_tin,
        "registered_name": None,
        "source": "FORMAT_VERIFIED",
    }


async def verify_nida_number(nida_number: str) -> dict:
    """
    Validates 20-digit Tanzanian NIDA NIN format and queries NIDA gateway if configured.
    """
    clean_nida = re.sub(r"[\s\-]", "", nida_number.strip())
    if not re.match(r"^\d{20}$", clean_nida):
        return {"valid": False, "error": "NIDA NIN must be exactly 20 digits."}

    nida_api_url = os.getenv("NIDA_API_URL", "")
    nida_api_key = os.getenv("NIDA_API_KEY", "")

    if nida_api_url and nida_api_key:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                nida_api_url,
                headers={"Authorization": f"Bearer {nida_api_key}"},
                json={"nin": clean_nida},
                timeout=10.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                full_name = f"{data.get('first_name', '')} {data.get('last_name', '')}".strip(
                )
                return {
                    "valid": True,
                    "nida": clean_nida,
                    "full_name": full_name,
                    "source": "NIDA_LIVE_API",
                }

    return {
        "valid": True,
        "nida": clean_nida,
        "full_name": None,
        "source": "FORMAT_VERIFIED",
    }
