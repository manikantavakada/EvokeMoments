from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from apps.utility.websitejwtservice import TenantJWTService

class TenantSignupJWTAuthentication(BaseAuthentication):

    keyword = "Bearer"

    def authenticate(self, request):
        auth = get_authorization_header(request).split()
  
        if not auth:
            return None

        if len(auth) != 2:
            raise AuthenticationFailed("Invalid Authorization header")

        keyword, token = auth

        if keyword.decode().lower() != self.keyword.lower():
            return None

        token_string = token.decode()

        token_info = TenantJWTService.verify_token(token_string)

        if not token_info.get("valid"):
            raise AuthenticationFailed("Invalid token")

        from apps.tenants.models import TenantSignup

        signup = TenantSignup.objects.filter(
            id=token_info["signup_id"]
        ).first()

        if not signup:
            raise AuthenticationFailed("User not found")

        return (signup, token_string)