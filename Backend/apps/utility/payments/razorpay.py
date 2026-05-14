import razorpay
from .base import BasePaymentGateway
import hmac
import hashlib
import json

class RazorpayGateway(BasePaymentGateway):

    def __init__(self, config):
        self.client = razorpay.Client(
            auth=(config.pgty_api_key, config.pgty_api_secret)
        )
        self.public_key = config.pgty_api_key

    def create_order(self, amount, currency="INR", meta=None):
        order = self.client.order.create({
            "amount": int(amount * 100),
            "currency": currency,
            "payment_capture": 1,
        })

        return {
            "order_id": order["id"],
            "raw": order,
            "public_key": self.public_key
        }
        
    def verify_payment(self, order_id, payload):
        try:
            self.client.utility.verify_payment_signature(payload)

            return {
                "success": True,
                "payment_id": payload.get("razorpay_payment_id"),
                "raw": payload
            }

        except Exception as e:
            return {
                "success": False,
                "raw": {"error": str(e), "payload": payload}
            }
            
    def handle_webhook(self, headers, body):
        try:
            signature = headers.get("X-Razorpay-Signature")
            secret = self.config.pgty_webhook_secret

            generated_signature = hmac.new(
                bytes(secret, "utf-8"),
                body,
                hashlib.sha256
            ).hexdigest()

            if generated_signature != signature:
                return {"success": False}

            payload = json.loads(body)

            event = payload.get("event")
            entity = payload["payload"]["payment"]["entity"]

            status_map = {
                "captured": "SUCCESS",
                "failed": "FAILED"
            }

            return {
                "success": True,
                "data": {
                    "order_id": entity["order_id"],
                    "payment_id": entity["id"],
                    "status": status_map.get(entity["status"], "FAILED"),
                    "raw": payload
                }
            }

        except Exception as e:
            return {"success": False, "error": str(e)}