import uuid
import json
import requests
import hmac
import hashlib
from django.conf import settings
from .base import BasePaymentGateway


class CashfreeGateway(BasePaymentGateway):

    def __init__(self, config):
        self.config = config
        self.public_key = config.pgty_api_key
        self.secret_key = config.pgty_api_secret

        self.headers = {
            "accept": "application/json",
            "content-type": "application/json",
            "x-api-version": "2022-09-01",
            "x-client-id": self.public_key,
            "x-client-secret": self.secret_key,
        }

        if config.pgty_mode == "LIVE":
            self.base_url = "https://api.cashfree.com/pg"
        else:
            self.base_url = "https://sandbox.cashfree.com/pg"

    # ----------------------------------
    # Create Order (OLD createCashfreeOrder)
    # ----------------------------------
    def create_order(self, amount, currency="INR", meta=None):
        order_id = f"order_{uuid.uuid4().hex[:12]}"

        payload = {
            "order_id": order_id,
            "order_amount": round(float(amount), 2),
            "order_currency": currency,
            "customer_details": {
                "customer_id": meta.get("customer_id", "cust_001") if meta else "cust_001",
                "customer_email": meta.get("email", "test@example.com") if meta else "test@example.com",
                "customer_phone": meta.get("phone", "9999999999") if meta else "9999999999",
                "customer_name": meta.get("name", "Test User") if meta else "Test User"
            },
            "order_meta": {
                "return_url": settings.PAYMENTGATEWAT_REDIRECT_URL + "?order_id={order_id}",
            }
        }

        url = f"{self.base_url}/orders"

        response = requests.post(url, headers=self.headers, data=json.dumps(payload))
        data = response.json()

        if response.status_code != 200 or data.get("order_status") != "ACTIVE":
            raise Exception(f"Cashfree order creation failed: {data}")

        return {
            "order_id": data["order_id"],
            "payment_session_id": data["payment_session_id"],  # 🔑 REQUIRED for frontend
            "public_key": self.public_key,
            "raw": data
        }

    # ----------------------------------
    # Verify Payment (OLD updateCashfreePayment)
    # ----------------------------------
    def verify_payment(self, order_id, payload=None):
        """
        Called from frontend after payment success
        """
        url = f"{self.base_url}/orders/{order_id}/payments"

        response = requests.get(url, headers=self.headers)
        response.raise_for_status()

        payments = response.json()

        # if not payments:
        #     raise Exception("No payment found for this order")
        
        if not payments:
            return {
                "success": False,
                "payment_id": None,
                "raw": payments
            }

        payment = payments[0]

        if payment.get("payment_status") != "SUCCESS":
            return {
                "success": False,
                "payment_id": payment.get("cf_payment_id"),
                "raw": payment
            }

        return {
            "success": True,
            "payment_id": payment.get("cf_payment_id"),
            "raw": payment
        }

    # ----------------------------------
    # Webhook Handler (Recommended)
    # ----------------------------------
    def handle_webhook(self, headers, body):
        
        received_signature = headers.get("x-webhook-signature")
        timestamp = headers.get("x-webhook-timestamp")

        expected_signature = hmac.new(
            self.secret_key.encode(),
            f"{timestamp}.{body}".encode(),
            hashlib.sha256
        ).hexdigest()

        if received_signature != expected_signature:
            raise Exception("Invalid Cashfree webhook signature")

        payload = json.loads(body)

        return {
            "order_id": payload.get("order_id"),
            "payment_id": payload.get("cf_payment_id"),
            "status": payload.get("payment_status"),
            "raw": payload
        }
