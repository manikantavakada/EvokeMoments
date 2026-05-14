class BasePaymentGateway:

    def create_order(self, amount, currency, meta=None):
        raise NotImplementedError

    def verify_payment(self, payload):
        raise NotImplementedError
    
    def verify_payment(self, order_id, payload):
        """
        Must return:
        {
            "success": True / False,
            "payment_id": "...",   # optional
            "raw": {...}           # full gateway response
        }
        """
        raise NotImplementedError
    
    def handle_webhook(self, headers, body):
        """
        Must return:
        {
            "success": True / False,
            "data": {
                "order_id": "...",
                "payment_id": "...",
                "status": "SUCCESS" / "FAILED",
                "raw": {...}
            }
        }
        """
        raise NotImplementedError