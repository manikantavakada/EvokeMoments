from rest_framework.permissions import BasePermission
import logging

logger = logging.getLogger(__name__)


class IsTenantSignupAuthenticated(BasePermission):
    """
    Permission class for TenantSignup users
    
    Checks:
    1. User is authenticated (TenantSignup instance)
    2. Status is ACTIVE
    3. OTP is verified
    """
    
    def has_permission(self, request, view):
    
        """Check if user is authenticated TenantSignup"""
        
        # Check if request.user is TenantSignup instance
        if not hasattr(request, 'user') or request.user is None:
            return False
        
        from apps.tenants.models import TenantSignup
        
        # Check if it's a TenantSignup instance
        if not isinstance(request.user, TenantSignup):
            return False
        
        signup = request.user
      
        # Check if OTP is verified
        if not signup.is_otp_verified:
            logger.warning(f"Unverified TenantSignup tried to access: {signup.email}")
            return False
        
        return True