# apps/users/signals.py

from django.dispatch import receiver
from django_rest_passwordreset.signals import reset_password_token_created
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
import logging

logger = logging.getLogger(__name__)

@receiver(reset_password_token_created)
def password_reset_token_created(sender, instance, reset_password_token, *args, **kwargs):
    
    
    base_url = f"https://{settings.BASE_DOMAIN}"  # Use https in production
    
    reset_url = f"{base_url}/password-reset/?token={reset_password_token.key}"

    # Render HTML template (create this file)
    subject = "Password Reset Request"
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [reset_password_token.user.email]
    
    html_message = render_to_string("emails/password_reset.html", {
        "user": reset_password_token.user,
        "reset_url": reset_url,
        "logo_url": f"{base_url}/static/images/logos/118_butterflt.jpg", # optional
    })

    try:
        result = send_mail(
            subject=subject,
            message="",  # Empty plain text — forces fallback to HTML
            from_email=from_email,
            recipient_list=recipient_list,
            html_message=html_message,  # ← This is the key!
            fail_silently=False,
        )
        
        if result == 1:
            logger.info(f"Password reset email SENT to {reset_password_token.user.email}")
            print(f"✅ Password reset email SENT to {reset_password_token.user.email}")
        else:
            logger.warning(f"Unexpected send_mail result: {result}")
            print(f"⚠️ Email sent but uncertain: {result}")

    except Exception as e:
        logger.error(f"Failed to send reset email: {str(e)}", exc_info=True)
        print(f"❌ Failed to send email: {str(e)}")
        