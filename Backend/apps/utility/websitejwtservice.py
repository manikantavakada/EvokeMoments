import logging
from datetime import timedelta
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.utils import timezone
from django.contrib.auth.models import User

logger = logging.getLogger(__name__)


class TenantJWTService:
    """
    Service to handle JWT token generation and management for TenantSignup
    
    IMPORTANT: This version uses TenantSignup table directly for authentication.
    No separate User table needed for tenant authentication.
    """
    
    @staticmethod
    def generate_tokens_for_signup(signup):
        """
        Generate JWT access and refresh tokens for a TenantSignup instance
        
        Works directly with TenantSignup table (no User table involvement).
        
        Args:
            signup: TenantSignup instance
            
        Returns:
            dict: Contains access_token, refresh_token, expires_in
        """
        try:
            # Create a simple system user for token generation (backend use only)
            # OR use the signup.id as the user_id in JWT
            # We'll generate tokens without User model dependency
            
            # Generate refresh token with custom payload
            refresh = RefreshToken()
            
            # Add custom claims (no user_id from User table)
            refresh['signup_id'] = signup.id
            refresh['email'] = signup.email
            refresh['token_type'] = 'refresh'
            
            # Access token inherits custom claims from refresh
            access_token = refresh.access_token
            
            # Add additional custom claims to access token
            access_token['signup_id'] = signup.id
            access_token['email'] = signup.email
            access_token['token_type'] = 'access'
            
            # Get token lifetime
            access_lifetime = timedelta(hours=1)  # Default 1 hour
            
            token_data = {
                'access': str(access_token),
                'refresh': str(refresh),
                'expires_in': int(access_lifetime.total_seconds()),
                'token_type': 'Bearer',
                'signup_id': signup.id,
                'email': signup.email
            }
            
            logger.info(f"JWT tokens generated successfully for signup {signup.id} ({signup.email})")
            return token_data
        
        except Exception as e:
            logger.error(f"Error generating JWT tokens for signup: {str(e)}", exc_info=True)
            return None
    
    @staticmethod
    def verify_token(token_string):
        
        """
        Verify and decode a JWT token using TenantSignup data
        
        Args:
            token_string: JWT token string
            
        Returns:
            dict: Decoded token data or error
        """
        try:
            from rest_framework_simplejwt.authentication import JWTAuthentication
            
            # Verify token signature and expiry
            auth = JWTAuthentication()
            validated_token = auth.get_validated_token(token_string)
            
            # Extract custom claims
            signup_id = validated_token.get('signup_id')
            email = validated_token.get('email')
            
            # Verify TenantSignup still exists and is valid
            from apps.tenants.models import TenantSignup
            
            try:
                signup = TenantSignup.objects.get(id=signup_id)
                
                # Check if OTP is verified
                if not signup.is_otp_verified:
                    return {
                        'valid': False,
                        'error': 'Email/OTP not verified'
                    }
                
                return {
                    'valid': True,
                    'signup_id': signup_id,
                    'email': email,
                    'signup': signup  # Return signup object for further use
                }
            
            except TenantSignup.DoesNotExist:
                return {
                    'valid': False,
                    'error': 'TenantSignup not found'
                }
        
        except TokenError as e:
            logger.warning(f"Invalid token: {str(e)}")
            return {'valid': False, 'error': str(e)}
        
        except Exception as e:
            logger.error(f"Error verifying token: {str(e)}")
            return {'valid': False, 'error': str(e)}
    
    @staticmethod
    def refresh_token(refresh_token_string):
        """
        Refresh an access token using refresh token
        
        Args:
            refresh_token_string: Refresh token string
            
        Returns:
            dict: New access token or error
        """
        try:
            refresh = RefreshToken(refresh_token_string)
            
            # Verify the refresh token is still valid
            signup_id = refresh.get('signup_id')
            
            if not signup_id:
                return {'error': 'Invalid refresh token - missing signup_id'}
            
            # Verify TenantSignup still exists
            from apps.tenants.models import TenantSignup
            
            try:
                signup = TenantSignup.objects.get(id=signup_id)
                
                if signup.status != 'ACTIVE':
                    return {'error': 'Signup is no longer active'}
                
                # Generate new access token
                access_token = refresh.access_token
                
                # Ensure custom claims are in access token
                access_token['signup_id'] = signup_id
                access_token['email'] = refresh.get('email')
                access_token['company_name'] = refresh.get('company_name')
                access_token['subdomain'] = refresh.get('subdomain')
                access_token['is_otp_verified'] = refresh.get('is_otp_verified')
                
                return {
                    'access': str(access_token),
                    'refresh': refresh_token_string,
                    'token_type': 'Bearer',
                    'expires_in': 3600,  # 1 hour
                    'signup_id': signup_id
                }
            
            except TenantSignup.DoesNotExist:
                return {'error': 'TenantSignup not found'}
        
        except TokenError as e:
            logger.warning(f"Failed to refresh token: {str(e)}")
            return {'error': 'Invalid refresh token'}
        
        except Exception as e:
            logger.error(f"Error refreshing token: {str(e)}")
            return {'error': 'Failed to refresh token'}
    
    @staticmethod
    def revoke_token(refresh_token_string):
        """
        Revoke (logout) a token by adding it to blacklist
        
        Note: Requires token blacklist to be enabled in settings.py
        
        Args:
            refresh_token_string: Refresh token to revoke
            
        Returns:
            dict: Success or error
        """
        try:
            from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
            
            token = RefreshToken(refresh_token_string)
            
            # Get the outstanding token
            outstanding_token = OutstandingToken.objects.get(token=refresh_token_string)
            
            # Blacklist the token
            BlacklistedToken.objects.get_or_create(token=outstanding_token)
            
            logger.info(f"Token revoked for refresh token")
            
            return {
                'success': True,
                'message': 'Token revoked successfully'
            }
        
        except Exception as e:
            logger.error(f"Error revoking token: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    @staticmethod
    def get_token_info(token_string):
        """
        Get detailed information about a token without full verification
        
        Args:
            token_string: JWT token string
            
        Returns:
            dict: Token information
        """
        try:
            from rest_framework_simplejwt.authentication import JWTAuthentication
            
            auth = JWTAuthentication()
            validated_token = auth.get_validated_token(token_string)
            
            return {
                'valid': True,
                'signup_id': validated_token.get('signup_id'),
                'email': validated_token.get('email'),
                'company_name': validated_token.get('company_name'),
                'subdomain': validated_token.get('subdomain'),
                'status': validated_token.get('status'),
                'token_type': validated_token.get('token_type'),
                'expires_at': validated_token.get('exp')
            }
        
        except Exception as e:
            logger.error(f"Error getting token info: {str(e)}")
            return {
                'valid': False,
                'error': str(e)
            }


class TenantTokenPayload:
    """
    Helper class to create detailed token payload for TenantSignup
    
    Works directly with TenantSignup model
    """
    
    @staticmethod
    def create_payload(signup):
        """
        Create a comprehensive payload from TenantSignup
        
        Args:
            signup: TenantSignup instance
            
        Returns:
            dict: Token payload
        """
        return {
            'signup_id': signup.id,
            'email': signup.email,
            'phone': signup.phone,
            'company_name': signup.company_name,
            'subdomain': signup.subdomain,
            'package_id': signup.package_id,
            'package_name': signup.package.pckg_name if signup.package else None,
            'amount': str(signup.amount),
            'currency': signup.currency,
            'status': signup.status,
            'is_otp_verified': signup.is_otp_verified,
            'email_verified_at': signup.email_verified_at.isoformat() if signup.email_verified_at else None,
            'tenant_id': signup.tenant_id,
            'created_at': signup.created_at.isoformat() if signup.created_at else None,
        }
    
    @staticmethod
    def create_minimal_payload(signup):
        """
        Create a minimal payload (only essential fields)
        
        Args:
            signup: TenantSignup instance
            
        Returns:
            dict: Minimal payload
        """
        return {
            'signup_id': signup.id,
            'email': signup.email,
            'company_name': signup.company_name,
            'subdomain': signup.subdomain,
            'is_otp_verified': signup.is_otp_verified,
            'status': signup.status,
        }
    
    @staticmethod
    def create_public_payload(signup):
        """
        Create a payload suitable for returning to client
        
        Args:
            signup: TenantSignup instance
            
        Returns:
            dict: Public payload (no sensitive data)
        """
        return {
            'signup_id': signup.id,
            'email': signup.email,
            'company_name': signup.company_name,
            'subdomain': signup.subdomain,
            'is_otp_verified': signup.is_otp_verified,
            'status': signup.get_status_display(),
            'package_name': signup.package.pckg_name if signup.package else None,
            'created_at': signup.created_at.isoformat() if signup.created_at else None,
        }


class TenantAuthenticationBackend:
    """
    Custom authentication backend for TenantSignup
    
    Can be used with Django's authentication system
    """
    
    @staticmethod
    def authenticate_signup(email, password=None):
        """
        Authenticate a TenantSignup by email
        
        Note: Since TenantSignup doesn't have passwords,
        this is used for verification purposes only
        
        Args:
            email: TenantSignup email
            password: Not used (kept for interface compatibility)
            
        Returns:
            TenantSignup instance or None
        """
        from apps.tenants.models import TenantSignup
        
        try:
            signup = TenantSignup.objects.get(email__iexact=email, status='ACTIVE')
            
            if not signup.is_otp_verified:
                logger.warning(f"Authentication failed: OTP not verified for {email}")
                return None
            
            return signup
        
        except TenantSignup.DoesNotExist:
            logger.warning(f"Authentication failed: TenantSignup not found for {email}")
            return None
        
        except Exception as e:
            logger.error(f"Authentication error: {str(e)}")
            return None
    
    @staticmethod
    def get_user_from_token(token_string):
        """
        Get TenantSignup instance from token
        
        Args:
            token_string: JWT token
            
        Returns:
            TenantSignup instance or None
        """
        token_info = TenantJWTService.verify_token(token_string)
        
        if token_info.get('valid'):
            return token_info.get('signup')
        
        return None