import firebase_admin
from firebase_admin import credentials, messaging
import os
import logging
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


class FirebaseService:
    """Firebase Cloud Messaging Service"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(FirebaseService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        try:
            if not firebase_admin._apps:
                cred_path = os.path.join(settings.BASE_DIR, "firebase", "firebase-credentials.json")
                
                if not os.path.exists(cred_path):
                    logger.warning(f"Firebase credentials not found at {cred_path}")
                    self._initialized = False
                    return
                
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred)
                logger.info("✓ Firebase Admin SDK initialized")
            
            self._initialized = True
        except Exception as e:
            logger.error(f"✗ Failed to initialize Firebase: {str(e)}")
            self._initialized = False
    
    def is_initialized(self):
        return self._initialized
    
    def send_notification(self, user, title, body, notification_type='system', 
                      data=None, tokens=None, tenant=None, 
                      related_object_id=None, related_object_type=None):
        """
        Send notification to user with proper webpush configuration
        Uses DATA-ONLY message for reliable custom click handling on web.
        
        Args:
            user: User instance
            title: Notification title
            body: Notification body
            notification_type: Type of notification
            data: Custom data dict (must include 'action_url' for redirection)
            tokens: Optional specific tokens
            tenant: Optional tenant context
            related_object_id: Optional related object ID
            related_object_type: Optional related object type
        
        Returns:
            dict: Results with success/failed counts
        """
        
        if not self._initialized:
            logger.warning("Firebase not initialized")
            return {
                'success': 0,
                'failed': 0,
                'message_ids': [],
                'errors': ['Firebase not initialized'],
                'tokens_sent': 0
            }
        
        from apps.users.models import FCMToken
        
        if not user or not title or not body:
            logger.error("Missing required parameters")
            return {
                'success': 0,
                'failed': 0,
                'message_ids': [],
                'errors': ['Missing required parameters'],
                'tokens_sent': 0
            }
        
        # Get tokens
        if tokens is None:
            tokens = list(FCMToken.objects.filter(
                user=user,
                is_active=True
            ).values_list('token', flat=True).distinct())
        else:
            tokens = list(set([t for t in tokens if t]))
        
        if not tokens:
            logger.info(f"No active FCM tokens for user {user.email}")
            return {
                'success': 0,
                'failed': 0,
                'message_ids': [],
                'errors': ['No active tokens'],
                'tokens_sent': 0
            }
        
        result = {
            'success': 0,
            'failed': 0,
            'message_ids': [],
            'errors': [],
            'tokens_sent': len(tokens)
        }
        
        # Prepare data payload (title/body moved here)
        if data is None:
            data = {}
        
        # Convert all to strings
        data_str = {str(k): str(v) for k, v in data.items()}
        data_str['title'] = f"✨ {title}"
        data_str['body'] = f"{body} 🔥 Tap to explore!"
        data_str['notification_type'] = notification_type
        data_str['badge'] = "/static/images/logos/evomomentsframe_logo.png"
        
        # Ensure action_url / click_action
        action_url = data.get('action_url')
        if not action_url:
            try:
                action_url = f"{settings.SITE_URL}/mainadmin/"
            except AttributeError:
                action_url = "/mainadmin/"
        
        # Make absolute URL
        if action_url.startswith('/'):
            site = getattr(settings, 'SITE_URL', None)
            if site and site.startswith(('http://', 'https://')):
                action_url = site.rstrip('/') + action_url
            elif getattr(settings, 'DEBUG', False):
                action_url = f"http://localhost:8000{action_url}"
        elif not action_url.startswith(('http://', 'https://')):
            action_url = f"{getattr(settings, 'SITE_URL', 'http://localhost:8000')}/{action_url.lstrip('/')}"
        
        data_str['click_action'] = action_url  # legacy name + SW fallback
        data_str['action_url'] = action_url    # preferred name in your new SW
        
        data_str['icon'] = "/static/images/logos/evomomentsframe_logo.png"
        
        logger.info(f"Sending notification to {user.email} ({len(tokens)} tokens): {title}")
        logger.debug(f"Notification action URL: {action_url}")
        
        # Optional: add icon if you want (SW can use it)
        # data_str['icon'] = "/static/images/logos/evomomentsframe_logo.png"  # ← customize
        
        # Send to each token
        for idx, token in enumerate(tokens, 1):
            try:
                webpush_config = messaging.WebpushConfig(
                    fcm_options=messaging.WebpushFCMOptions(link=action_url),
                    headers={'TTL': '3600'}
                )
                
                message = messaging.Message(
                    data=data_str,                  # ← data-only!
                    token=token,
                    webpush=webpush_config
                )
                
                response = messaging.send(message)
                result['success'] += 1
                result['message_ids'].append(response)
                
                logger.debug(f"  [{idx}/{len(tokens)}] ✓ Sent")
                
                # Optional NotificationLog creation...
            
            except messaging.UnregisteredError:
                result['failed'] += 1
                result['errors'].append(f"Unregistered: {token[:20]}...")
                self._deactivate_token(token)
                logger.warning(f"  [{idx}/{len(tokens)}] ✗ Token deactivated")
            
            except Exception as e:
                result['failed'] += 1
                result['errors'].append(str(e)[:50])
                logger.error(f"  [{idx}/{len(tokens)}] ✗ Error: {str(e)}")
        
        logger.info(f"Notification sent: {result['success']}/{result['tokens_sent']} success")
        
        return result

    
    def _deactivate_token(self, token):
        """Deactivate invalid token"""
        try:
            from apps.users.models import FCMToken
            FCMToken.objects.filter(token=token).update(is_active=False)
        except Exception as e:
            logger.error(f"Failed to deactivate token: {str(e)}")


# Singleton instance
firebase_service = FirebaseService()