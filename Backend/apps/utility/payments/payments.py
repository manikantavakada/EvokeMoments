import hmac
import hashlib

def verify_razorpay_signature(order_id, payment_id, signature, secret):
    """
    Verifies Razorpay payment signature
    """
    payload = f"{order_id}|{payment_id}"
    generated_signature = hmac.new(
        bytes(secret, "utf-8"),
        bytes(payload, "utf-8"),
        hashlib.sha256
    ).hexdigest()

    return generated_signature == signature
