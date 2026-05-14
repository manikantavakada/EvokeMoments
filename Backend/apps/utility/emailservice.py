from django.core.mail import send_mail
from django.conf import settings
import logging
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
logger = logging.getLogger("apps.email")


class EmailService:
    
    """
    Centralized email utility
    Safe for sync now, async (Celery) later
    """
    
    @staticmethod
    def send_welcome_email(*, email: str, password: str, subdomain: str):
        
        """
        Sends tenant onboarding email with credentials using HTML template
        """

        site_origin = f"{settings.SITE_SCHEME}://{settings.BASE_DOMAIN}"
        login_url = f"{site_origin}/mainadmin/"

        subject = "🎉 Your Tenant Account is Ready – EvomomentsFrame"

        # Context data for template rendering
        context = {
            'logo_url': f"{site_origin}{settings.LOGO_URL}",
            'login_url': login_url,
            'email': email,
            'password': password,
        }

        try:
            # Render HTML template
            html_message = render_to_string(
                'emails/tenant_onboarding_email_template.html',
                context
            )

            # Create email with both text and HTML versions
            email_message = EmailMultiAlternatives(
                subject=subject,
                body=f"Login URL: {login_url}\nUsername: {email}\nPassword: {password}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[email]
            )

            # Attach HTML version
            email_message.attach_alternative(html_message, "text/html")

            # Send email
            email_message.send(fail_silently=False)

            logger.info("Welcome email sent to %s", email)

        except Exception as exc:
            logger.error(
                "Failed to send welcome email to %s",
                email,
                exc_info=True
            )
            
            # Do NOT raise – tenant is already created
            
            
    @staticmethod
    def send_tenant_otp_email(*, email: str, otp: int, user_name: str = None, validity_minutes: int = 10):
        """
        Sends tenant OTP verification email
        
        Args:
            email: Recipient email address
            otp: One-time password code
            user_name: User's name for personalization (optional)
            validity_minutes: How long OTP is valid (default 10 minutes)
        
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        
        subject = "🔐 Your EvomomentsFrame Verification Code"
        
        # Set default user name if not provided
        if not user_name:
            user_name = email.split('@')[0]
        
        # Construct logo URL properly
        site_origin = f"{settings.SITE_SCHEME}://{settings.BASE_DOMAIN}"
        logo_url = f"{site_origin}{settings.LOGO_URL}" \
            if hasattr(settings, 'LOGO_URL') \
            else f"{site_origin}/static/images/logos/evomomentsframe.png"
        
        # Support email
        support_email = getattr(settings, 'SUPPORT_EMAIL', settings.DEFAULT_FROM_EMAIL)
        
        # Context data for template rendering
        context = {
            'user_name': user_name,
            'otp_code': str(otp).zfill(6),  # Format OTP as 6 digits with leading zeros
            'validity_minutes': validity_minutes,
            'logo_url': logo_url,
            'support_email': support_email,
            'terms_url': f"{site_origin}/terms/",
            'privacy_url': f"{site_origin}/privacy/",
        }

        try:
            # Render HTML template
            html_message = render_to_string(
                'emails/otp_email_template.html',
                context
            )
            
            # Create plain text version
            plain_message = strip_tags(html_message)

            # Create email with both text and HTML versions
            email_message = EmailMultiAlternatives(
                subject=subject,
                body=plain_message,  # Plain text fallback
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[email]
            )

            # Attach HTML version
            email_message.attach_alternative(html_message, "text/html")

            # Send email
            email_message.send(fail_silently=False)

            logger.info(f"OTP email sent successfully to {email}")
            return True

        except Exception as exc:
            logger.error(
                f"Failed to send OTP email to {email}",
                exc_info=True
            )
            return False
    
    
