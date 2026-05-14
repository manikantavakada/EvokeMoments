# apps/events/authentication.py
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, AuthenticationFailed
from apps.events.models import EventUser


class EndUserJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        raw_token = self.get_raw_token(self.get_header(request))
        if raw_token is None:
            return None

        try:
            validated_token = self.get_validated_token(raw_token)

            user_id = validated_token.get("user_id")
            if not user_id:
                raise InvalidToken("Invalid authentication token.")

            try:
                user = EventUser.objects.get(pk=user_id)
            except EventUser.DoesNotExist:
                raise AuthenticationFailed(
                    "Account not found or removed.",
                    code="user_not_found"
                )

            if not user.is_active:
                raise AuthenticationFailed(
                    "Your access to this event has been disabled. Please contact the event administrator.",
                    code="user_inactive"
                )

            return (user, validated_token)

        except InvalidToken:
            raise InvalidToken("Invalid or expired authentication token.")

        except AuthenticationFailed:
            raise

        except Exception:
            raise AuthenticationFailed(
                "Authentication failed. Please login again.",
                code="authentication_error"
            )