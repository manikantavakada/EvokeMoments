# # emailservice.py (updated version)
# from threading import Thread
# from django.core.mail import send_mass_mail
# from django.conf import settings
# from django.template.loader import render_to_string
# from django.utils.html import strip_tags
# from apps.events.models import *

# def _send_photo_access_enabled_emails_async(event_obj):
#     # try:
#     #     users = EventUser.objects.filter(photo__event=event_obj).distinct()
#     # except:
#         # users = EventUser.objects.all()
        
#     users = EventUser.objects.all()

#     if not users.exists():
#         return

#     event_name = getattr(event_obj, 'name', getattr(event_obj, 'title', 'the event'))
#     event_photos_url = f"{getattr(settings, 'FRONTEND_BASE_URL', 'https://evomomentsframe.in')}/eventuser/login/"

#     messages = []
    
#     for user in users:
#         if not user.email:
#             continue

#         context = {
#             'logo_url': getattr(settings, 'EMAIL_LOGO_URL', 'https://evomomentsframe.in/static/logo.png'),  # Add this in settings
#             'user_first_name': user.first_name or 'there',
#             'event_name': event_name,
#             'event_photos_url': event_photos_url,
#         }

#         html_message = render_to_string('emails/photo_access_enabled.html', context)
#         plain_message = strip_tags(html_message)

#         messages.append((
#             f"Photos are now available for: {event_name}",
#             plain_message,
#             settings.DEFAULT_FROM_EMAIL,
#             [user.email],
#             html_message,  # This enables HTML email
#         ))

#     if messages:
#         try:
#             send_mass_mail(messages, fail_silently=False)
            
#             if user.user_consent_given_at is None:
#                 user.user_consent_given_at = timezone.now()
#                 user.save(update_fields=["user_consent_given_at"])
#         except Exception as e:
#             print(f"Email sending failed: {e}")

# def send_photo_access_enabled_notification(event_obj):
#     thread = Thread(target=_send_photo_access_enabled_emails_async, args=(event_obj,))
#     thread.daemon = True
#     thread.start()



from threading import Thread
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.utils import timezone
from django.core.mail import EmailMultiAlternatives
from apps.events.models import EventUser,Events


def _send_photo_access_enabled_emails_async(event_obj):
    users = EventUser.objects.filter(is_active=True, id = 16)
    if not users.exists():
        return
   
    event_name = getattr(event_obj, 'name', getattr(event_obj, 'title', 'the event'))
    event_photos_url = (
        f"{getattr(settings, 'FRONTEND_BASE_URL', 'https://evomomentsframe.in')}"
        "/eventuser/login/"
    )

    for user in users:
        if not user.email:
            continue

        context = {
            "logo_url": getattr(
                settings,
                "EMAIL_LOGO_URL",
                "https://evomomentsframe.in/static/logo.png",
            ),
            "user_first_name": user.email or "there",
            "event_name": event_name,
            "event_photos_url": event_photos_url,
        }

        html_message = render_to_string("emails/photo_access_enabled.html", context)
        plain_message = strip_tags(html_message)

        try:
            email = EmailMultiAlternatives(
                subject=f"Photos are now available for: {event_name}",
                body=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[user.email],
            )
           
            email.attach_alternative(html_message, "text/html")
            email.send(fail_silently=False)

            # ✅ SET DATE ONLY ONCE
            if user.user_consent_given_at is None:
                user.user_consent_given_at = timezone.now()
                user.save(update_fields=["user_consent_given_at"])

        except Exception as e:
            # You should log this
            print(f"Email sending failed for {user.email}: {e}")


# def emails():
#     obj = Events.objects.filter(evnt_id = 37).first()
#     _send_photo_access_enabled_emails_async(obj)
    

def send_photo_access_enabled_notification(event_obj):
    # _send_photo_access_enabled_emails_async(event_obj)
    thread = Thread(
        target=_send_photo_access_enabled_emails_async,
        args=(event_obj,),
        daemon=True,
    )
    thread.start()
