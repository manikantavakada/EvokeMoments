import requests
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

# def send_whatsapp_template(
#     *,
#     to_number: str,
#     template_name: str,
#     language_code="en_US",
#     components=None,
# ):
#     url = (
#         f"https://graph.facebook.com/"
#         f"{settings.WHATSAPP_API_VERSION}/"
#         f"{settings.WHATSAPP_PHONE_NUMBER_ID}/messages"
#     )

#     payload = {
#         "messaging_product": "whatsapp",
#         "to": to_number,
#         "type": "template",
#         "template": {
#             "name": template_name,
#             "language": {"code": language_code},
#         },
#     }

#     if components:
#         payload["template"]["components"] = components

#     headers = {
#         "Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}",
#         "Content-Type": "application/json",
#     }

#     response = requests.post(url, json=payload, headers=headers, timeout=10)

#     logger.info(
#         "📤 WhatsApp sent | to=%s | status=%s",
#         to_number,
#         response.status_code,
#     )

#     response.raise_for_status()
#     return response.json()

def send_test_whatsapp_template():
    
    url = "https://graph.facebook.com/v22.0/902348502969966/messages"

    payload = {
        "messaging_product": "whatsapp",
        "to": "916281548581",  # test number only
        "type": "template",
        "template": {
            "name": "jaspers_market_order_confirmation_v1",
            "language": {"code": "en_US"},
            "components": [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": "John Doe"},
                        {"type": "text", "text": "123456"},
                        {"type": "text", "text": "Jan 28, 2026"},
                    ],
                }
            ],
        },
    }

    headers = {
        "Authorization": f"Bearer EAAMkSxgD3FEBQuKo4WpZCLspAKoFksqaML6D0zi1dGzKOWnCVvcrOa0HlJyVZBTkUecRH4Al46h0NnTI7Jg0JfDnN1BZAxC3cpur0sNluClFfoxDDsnWDeO4D9QUcEbQBs1p6Cf9wLL3Qid42fuWekeSEZBjkOdxEx2NfEEjVootvr1jgZCbQyzzuKIXOfaAZBpp963jeXjDz6HUR71tJaJ3JnYCwlA8zeDB5dNmhrlP3nQImQflyMZB7A6aR0Mt2pJ9GD1VHsQDZCHTZBhiK4xOSFi6k",
        "Content-Type": "application/json",
    }

    response = requests.post(url, json=payload, headers=headers, timeout=10)
    response.raise_for_status()
    return response.json()