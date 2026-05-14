# apps/utility/payments/factory.py

from apps.utility.payments.razorpay import RazorpayGateway
from apps.utility.payments.phonepe import PhonePeGateway
from apps.utility.payments.cashfree import CashfreeGateway


def get_payment_gateway(gateway_code, config):

    if gateway_code == "RAZORPAY":
        return RazorpayGateway(config)

    elif gateway_code == "PHONEPE":
        return PhonePeGateway(config)
    
    elif gateway_code == "CASHFREE":
        return CashfreeGateway(config)

    raise ValueError("Unsupported payment gateway")