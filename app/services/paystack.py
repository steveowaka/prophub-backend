import os
import secrets

import requests
from urllib.parse import quote
from dotenv import load_dotenv

load_dotenv()

PAYSTACK_BASE_URL = "https://api.paystack.co"
PAYSTACK_CURRENCY = "KES"
REQUEST_TIMEOUT = 20

class PaystackError(Exception):
    """Raised when Paystack configuration or API requests fail."""

def _get_headers():
    secret_key = os.getenv("PAYSTACK_SECRET_KEY")

    if not secret_key:
        raise PaystackError("PAYSTACK_SECRET_KEY is not configured")

    return {
        "Authorization": f"Bearer {secret_key}",
        "Content-Type": "application/json",
    }

def initialize_transaction(
    email: str,
    amount_kes: int,
    reference: str,
    callback_url: str | None = None,
) -> dict:
    """Initialize a Paystack checkout using an amount in whole KES."""

    if not email or not email.strip():
        raise ValueError("A valid customer email is required")

    if not isinstance(amount_kes, int) or isinstance(amount_kes, bool) or amount_kes <= 0:
        raise ValueError("Payment amount must be a positive whole number of KES")

    if not reference or not reference.strip():
        raise ValueError("A payment reference is required")

    payload = {
        "email": email.strip(),
        "amount": amount_kes * 100,
        "currency": PAYSTACK_CURRENCY,
        "reference": reference,
    }

    if callback_url:
        payload["callback_url"] = callback_url

    try:
        response = requests.post(
            f"{PAYSTACK_BASE_URL}/transaction/initialize",
            json=payload,
            headers=_get_headers(),
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()

    except requests.RequestException as exc:
        raise PaystackError("Could not connect to Paystack") from exc
    except ValueError as exc:
        raise PaystackError("Paystack returned an invalid response") from exc

    if not result.get("status") or not isinstance(result.get("data"), dict):
        raise PaystackError(result.get("message", "Paystack initialization failed"))

    return result["data"]

def verify_transaction(reference: str) -> dict:
    """Verify a Paystack transaction using its reference."""

    if not reference or not reference.strip():
        raise ValueError("A payment reference is required")

    try:
        response = requests.get(
            f"{PAYSTACK_BASE_URL}/transaction/verify/{quote(reference, safe="")}",
            headers=_get_headers(),
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()

    except requests.RequestException as exc:
        raise PaystackError("Could not connect to Paystack") from exc
    except ValueError as exc:
        raise PaystackError("Paystack returned an invalid response") from exc

    if not result.get("status") or not isinstance(result.get("data"), dict):
        raise PaystackError(result.get("message", "Paystack verification failed"))

    return result["data"]

def validate_transaction(data: dict, reference: str, amount_kes: int) -> bool:
    if data.get("status") != "success":
        raise PaystackError("Payment was not successful")

    if data.get("reference") != reference:
        raise PaystackError("Payment reference does not match")

    if data.get("amount") != amount_kes * 100:
        raise PaystackError("Payment amount does not match")

    if data.get("currency") != "KES":
        raise PaystackError("Payment currency does not match")

    return True

def generate_payment_reference() -> str:
    return "rent_" + secrets.token_hex(16)

def create_rent_checkout(email: str, amount_kes: int) -> dict:
    reference = generate_payment_reference()
    callback_url = os.getenv("PAYSTACK_CALLBACK_URL")

    payment_data = initialize_transaction(
        email=email,
        amount_kes=amount_kes,
        reference=reference,
        callback_url=callback_url
    )

    return {
        "reference": reference,
        "authorization_url": payment_data.get("authorization_url"),
        "access_code": payment_data.get("access_code")
    }

def verify_rent_payment(reference: str, amount_kes: int) -> dict:
    payment_data = verify_transaction(reference)

    validate_transaction(
        data=payment_data,
        reference=reference,
        amount_kes=amount_kes
    )

    return payment_data
