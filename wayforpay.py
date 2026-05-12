import hashlib
import hmac as hmac_module
import time
import httpx
from config import (
    WFP_MERCHANT_ACCOUNT, WFP_MERCHANT_SECRET,
    WFP_CURRENCY, WFP_AMOUNT, WFP_PRODUCT_NAME, WFP_DOMAIN
)

WFP_API_URL = "https://api.wayforpay.com/api"


def _sign(params: list) -> str:
    """Підпис через HMAC-MD5."""
    data = ";".join(str(p) for p in params)
    return hmac_module.new(
        WFP_MERCHANT_SECRET.encode("utf-8"),
        data.encode("utf-8"),
        hashlib.md5
    ).hexdigest()


def generate_order_ref(user_id: int) -> str:
    return f"dashafit_{user_id}_{int(time.time())}"


def create_payment_link(user_id: int) -> tuple[str, str]:
    """
    Повертає (url, order_ref) для першої оплати.
    Після успішної оплати Wayforpay збереже токен картки для recurring.
    """
    order_ref   = generate_order_ref(user_id)
    order_date  = int(time.time())
    return_url  = f"{WFP_DOMAIN}/payment-success"
    service_url = f"{WFP_DOMAIN}/wayforpay-webhook"   # замінити на реальний вебхук

    sign_params = [
        WFP_MERCHANT_ACCOUNT,
        WFP_DOMAIN,
        order_ref,
        order_date,
        WFP_AMOUNT,
        WFP_CURRENCY,
        WFP_PRODUCT_NAME,
        1,          # кількість
        WFP_AMOUNT, # ціна
    ]

    payload = {
        "transactionType": "CREATE_INVOICE",
        "merchantAccount":  WFP_MERCHANT_ACCOUNT,
        "merchantDomainName": WFP_DOMAIN,
        "merchantSignature": _sign(sign_params),
        "apiVersion": 1,
        "language": "UA",
        "returnUrl": return_url,
        "serviceUrl": service_url,
        "orderReference": order_ref,
        "orderDate": order_date,
        "amount": WFP_AMOUNT,
        "currency": WFP_CURRENCY,
        "productName": [WFP_PRODUCT_NAME],
        "productCount": [1],
        "productPrice": [WFP_AMOUNT],
        "recurrentByToken": 1,   # ← зберігаємо токен для auto-charge
        "recurrentLifetime": 365,
    }

    resp = httpx.post(WFP_API_URL, json=payload, timeout=15)
    data = resp.json()

    invoice_url = data.get("invoiceUrl", "")
    return invoice_url, order_ref


def charge_recurring(user_id: int, wfp_token: str) -> dict:
    """Списання по збереженому токену (щомісячний платіж)."""
    order_ref  = generate_order_ref(user_id)
    order_date = int(time.time())

    sign_params = [
        WFP_MERCHANT_ACCOUNT,
        WFP_DOMAIN,
        order_ref,
        order_date,
        WFP_AMOUNT,
        WFP_CURRENCY,
        WFP_PRODUCT_NAME,
        1,
        WFP_AMOUNT,
    ]

    payload = {
        "transactionType": "CHARGE",
        "merchantAccount":  WFP_MERCHANT_ACCOUNT,
        "merchantDomainName": WFP_DOMAIN,
        "merchantSignature": _sign(sign_params),
        "apiVersion": 1,
        "orderReference": order_ref,
        "orderDate": order_date,
        "amount": WFP_AMOUNT,
        "currency": WFP_CURRENCY,
        "productName": [WFP_PRODUCT_NAME],
        "productCount": [1],
        "productPrice": [WFP_AMOUNT],
        "recurrentByToken": 1,
        "token": wfp_token,
    }

    resp = httpx.post(WFP_API_URL, json=payload, timeout=15)
    return resp.json()


def verify_webhook_signature(data: dict) -> bool:
    """Перевіряє підпис вебхука від Wayforpay."""
    sign_params = [
        data.get("merchantAccount", ""),
        data.get("orderReference", ""),
        data.get("amount", ""),
        data.get("currency", ""),
        data.get("authCode", ""),
        data.get("cardPan", ""),
        data.get("transactionStatus", ""),
        data.get("reasonCode", ""),
    ]
    expected = _sign(sign_params)
    return expected == data.get("merchantSignature", "")


def build_response_signature(order_ref: str, status: str, message: str) -> dict:
    """Відповідь на вебхук яку вимагає Wayforpay."""
    t = int(time.time())
    sign = _sign([order_ref, status, t])
    return {
        "orderReference": order_ref,
        "status": status,
        "time": t,
        "signature": sign,
    }
