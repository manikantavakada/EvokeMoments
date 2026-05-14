import uuid
import json
import requests
import base64
import hashlib
from urllib.parse import urljoin
from django.conf import settings
from .base import BasePaymentGateway

class PhonePeGateway(BasePaymentGateway):
    def __init__(self, config):
      
        self.config = config
        
        self.merchant_id = config.pgty_api_key.strip()
        self.salt_key = config.pgty_salt_key.strip()
        self.salt_index = 1

        if config.pgty_mode == "LIVE":
            self.base_url = "https://api.phonepe.com/apis/hermes"
        else:
            # self.base_url = "https://api-preprod.phonepe.com/apis/pg-sandbox"
            self.base_url = "https://api-preprod.phonepe.com/apis/pg-sandbox"

        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    # ----------------------------------
    # Create Order (Initiate Payment)
    # ----------------------------------
    def create_order(self, amount, currency="INR", meta=None):
        
        merchant_txn_id = f"PP_{uuid.uuid4().hex[:18]}"
        
        # Get required URLs from meta or use defaults
        redirect_url = f"{settings.PAYMENTGATEWAT_REDIRECT_URL}?order_id={merchant_txn_id}"
        callback_url = f"{settings.PAYMENTGATEWAT_REDIRECT_URL}?order_id={merchant_txn_id}"
        
        # Required payload fields
        payload = {
            "merchantId": self.merchant_id,
            "merchantTransactionId": merchant_txn_id,
            "merchantUserId": meta.get("user_id", "MUID123") if meta else "MUID123",
            "amount": int(float(amount) * 100),  # in paise
            "redirectUrl": redirect_url,  # REQUIRED
            "redirectMode": "POST",
            "callbackUrl": callback_url,  # REQUIRED for webhook
            "paymentInstrument": {
                "type": "PAY_PAGE"
            }
        }
        
        # Optional: add mobile number if available
        if meta and meta.get("phone"):
            payload["mobileNumber"] = meta["phone"]

        # Base64 encode the payload
        base64_payload = base64.b64encode(json.dumps(payload).encode('utf-8')).decode('utf-8')

        # Compute X-VERIFY for /pg/v1/pay
        api_path = "/pg/v1/pay"
        string_to_hash = base64_payload + api_path + self.salt_key
        sha256_hash = hashlib.sha256(string_to_hash.encode('utf-8')).hexdigest()
        x_verify = f"{sha256_hash}###{self.salt_index}"

        url = urljoin(self.base_url.rstrip('/') + '/', api_path.lstrip('/'))
        
        # DEBUG: Print the URL being called
        print(f"DEBUG - Full URL: {url}")
        print(f"DEBUG - Merchant ID: {self.merchant_id}")
        print(f"DEBUG - Payload: {json.dumps(payload, indent=2)}")

        headers = self.headers.copy()
        headers["X-VERIFY"] = x_verify

        response = requests.post(url, headers=headers, json={"request": base64_payload})
        
        # DEBUG: Print response details
        print(f"DEBUG - Response Status: {response.status_code}")
        print(f"DEBUG - Response Body: {response.text}")

        if response.status_code != 200:
            raise Exception(f"PhonePe order creation failed: {response.text}")

        resp_data = response.json()
        if resp_data.get("success") != True:
            raise Exception(f"PhonePe init failed: {resp_data}")

        instrument_response = resp_data.get("data", {}).get("instrumentResponse", {})
        redirect_url = instrument_response.get("redirectInfo", {}).get("url")

        if not redirect_url:
            raise Exception("No redirect URL from PhonePe")

        return {
            "order_id": merchant_txn_id,
            "redirect_url": redirect_url,
            "public_key": self.merchant_id,
            "raw": resp_data
        }
    
    # def create_order(self, amount, currency="INR", meta=None):

    #     merchant_txn_id = f"PP_{uuid.uuid4().hex[:18]}"

    #     # Required payload fields (minimal + recommended)
    #     payload = {
    #         "merchantId": self.merchant_id,
    #         "merchantTransactionId": merchant_txn_id,
    #         # "merchantUserId": meta.get("user_id", "user_default") if meta else "user_default",
    #         "amount": int(float(amount) * 100),  # in paise
    #         # "redirectUrl": meta.get("redirect_url", "https://yourdomain.com/payment/success"),  # Where user returns after payment
    #         "redirectMode": "POST",  # or "GET" – POST is safer for sending data
    #         # "callbackUrl": meta.get("callback_url", "https://yourdomain.com/webhook/phonepe"),  # S2S webhook
    #         # "mobileNumber": meta.get("phone", None),
    #         "paymentInstrument": {
    #             "type": "PAY_PAGE"  # For standard redirect to PhonePe pay page
    #         }
    #     }

    #     # Base64 encode the payload
    #     base64_payload = base64.b64encode(json.dumps(payload).encode('utf-8')).decode('utf-8')

    #     # Compute X-VERIFY for /pg/v1/pay
    #     api_path = "/pg/v1/pay"
    #     string_to_hash = base64_payload + api_path + self.salt_key
    #     sha256_hash = hashlib.sha256(string_to_hash.encode('utf-8')).hexdigest()
    #     x_verify = f"{sha256_hash}###{self.salt_index}"

    #     url = urljoin(self.base_url, api_path)

    #     headers = self.headers.copy()
    #     headers["X-VERIFY"] = x_verify

    #     response = requests.post(url, headers=headers, json={"request": base64_payload})

    #     if response.status_code != 200:
    #         raise Exception(f"PhonePe order creation failed: {response.text}")

    #     resp_data = response.json()
    #     if resp_data.get("success") != True:
    #         raise Exception(f"PhonePe init failed: {resp_data}")

    #     instrument_response = resp_data.get("data", {}).get("instrumentResponse", {})
    #     redirect_url = instrument_response.get("redirectInfo", {}).get("url")

    #     if not redirect_url:
    #         raise Exception("No redirect URL from PhonePe")

    #     return {
    #         "order_id": merchant_txn_id,
    #         "redirect_url": redirect_url,               # Frontend should redirect user here
    #         "public_key": self.merchant_id,             # Or self.api_key if needed
    #         "raw": resp_data
    #     }

    # ----------------------------------
    # Verify Payment (Recommended: Server-to-Server Status Check)
    # ----------------------------------
    def verify_payment(self, order_id, payload=None):
        """
        order_id = merchantTransactionId (stored in DB)
        payload = unused for PhonePe (kept for interface consistency)
        """
        api_path = f"/pg/v1/status/{self.merchant_id}/{order_id}"

        string_to_hash = api_path + self.salt_key
        sha256_hash = hashlib.sha256(string_to_hash.encode("utf-8")).hexdigest()
        x_verify = f"{sha256_hash}###{self.salt_index}"

        # url = urljoin(self.base_url, api_path)
        
        url = urljoin(self.base_url.rstrip('/') + '/', api_path.lstrip('/'))
        headers = {
            "X-VERIFY": x_verify,
            "X-MERCHANT-ID": self.merchant_id,
            "Content-Type": "application/json"
        }

        response = requests.get(url, headers=headers)

        if response.status_code != 200:
            return {
                "success": False,
                "status": "HTTP_ERROR",
                "raw": response.text
            }

        resp_data = response.json()

        if not resp_data.get("success"):
            return {
                "success": False,
                "status": resp_data.get("code", "FAILED"),
                "raw": resp_data
            }

        data = resp_data.get("data", {})

        # ✅ PhonePe success condition
        if data.get("state") != "COMPLETED":
            return {
                "success": False,
                "status": data.get("state"),
                "raw": resp_data
            }

        return {
            "success": True,
            "status": "SUCCESS",
            "order_id": data.get("merchantTransactionId"),
            "payment_id": data.get("transactionId"),
            "raw": resp_data
        }
    
    # def verify_payment(self, merchant_txn_id):
    #     """
    #     Call PhonePe /pg/v1/status to verify payment (most reliable).
    #     Use this in your /verify-payment endpoint after redirect or webhook.
    #     """
    #     api_path = f"/pg/v1/status/{self.merchant_id}/{merchant_txn_id}"

    #     string_to_hash = api_path + self.salt_key
    #     sha256_hash = hashlib.sha256(string_to_hash.encode('utf-8')).hexdigest()
    #     x_verify = f"{sha256_hash}###{self.salt_index}"

    #     url = urljoin(self.base_url, api_path)

    #     headers = self.headers.copy()
    #     headers["X-VERIFY"] = x_verify
    #     headers["X-MERCHANT-ID"] = self.merchant_id  # Sometimes required

    #     response = requests.get(url, headers=headers)

    #     if response.status_code != 200:
    #         raise Exception(f"PhonePe status check failed: {response.text}")

    #     resp_data = response.json()
    #     if not resp_data.get("success"):
    #         return {
    #             "success": False,
    #             "status": resp_data.get("code", "UNKNOWN"),
    #             "raw": resp_data
    #         }

    #     result = resp_data.get("data", {})
    #     code = result.get("responseCode") or resp_data.get("code")

    #     if code != "SUCCESS":
    #         return {
    #             "success": False,
    #             "status": code,
    #             "raw": resp_data
    #         }

    #     return {
    #         "success": True,
    #         "status": "SUCCESS",
    #         "order_id": result.get("merchantTransactionId"),
    #         "payment_id": result.get("transactionId"),
    #         "raw": resp_data
    #     }

    # ----------------------------------
    # Webhook / S2S Callback Handler (PhonePe calls this on payment completion)
    # ----------------------------------
    def handle_webhook(self, headers, body):
        """
        PhonePe S2S callback validation using X-VERIFY.
        Body is usually {"response": "base64_encoded_json"}
        """
        received_x_verify = headers.get("X-VERIFY")

        if not received_x_verify:
            raise Exception("Missing X-VERIFY header in PhonePe webhook")

        # For callbacks, X-VERIFY = SHA256(base64_encoded_response + salt_key) + "###" + salt_index
        # body is raw bytes/string from request.body
        if isinstance(body, bytes):
            body_str = body.decode('utf-8')
        else:
            body_str = body

        # Parse to get the "response" field (base64 string)
        try:
            payload = json.loads(body_str)
            encoded_response = payload.get("response")
            if not encoded_response:
                raise Exception("Missing 'response' in PhonePe webhook payload")
        except Exception as e:
            raise Exception(f"Invalid PhonePe webhook body: {e}")

        # Compute expected signature
        string_to_hash = encoded_response + self.salt_key
        computed_hash = hashlib.sha256(string_to_hash.encode('utf-8')).hexdigest()
        expected_x_verify = f"{computed_hash}###{self.salt_index}"

        if received_x_verify != expected_x_verify:
            raise Exception("Invalid PhonePe webhook X-VERIFY signature")

        # Decode the actual response
        decoded_bytes = base64.b64decode(encoded_response)
        decoded = json.loads(decoded_bytes.decode('utf-8'))

        return {
            "order_id": decoded.get("merchantTransactionId"),
            "payment_id": decoded.get("transactionId"),
            "status": decoded.get("responseCode"),  # SUCCESS, FAILED, etc.
            "raw": decoded
        }