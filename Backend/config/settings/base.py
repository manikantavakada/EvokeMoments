# config/settings/base.py

import os
from pathlib import Path
from dotenv import load_dotenv
from datetime import timedelta
#load_dotenv()  # Load .env from project root

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")
from logging.handlers import TimedRotatingFileHandler
# ------------------------------------------------------------------
# Security
# ------------------------------------------------------------------
SECRET_KEY = os.getenv("SECRET_KEY")

# DEBUG = True  # Overridden in development.py / production.py

# ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

ALLOWED_HOSTS = ["*"]
# ALLOWED_HOSTS = [
#     "evokemements.in",
# ]

# ALLOWED_HOSTS = ["myapp.test", "demo1.myapp.test", "demo2.myapp.test", "localhost", "127.0.0.1"]

# ------------------------------------------------------------------
# Application definition
# ------------------------------------------------------------------

SHARED_APPS = [
    "django_tenants",                   # MUST be first
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.admin",
    "django.contrib.staticfiles",
    # Add humanize here
    "django.contrib.humanize",         # ← ← ← ADD THIS LINE

    # django-tenant-users
    "tenant_users.permissions",         # Required in SHARED for facade & backend
    "tenant_users.tenants",             # Tenant membership (global)
    
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'django_rest_passwordreset',
    # Your shared apps
    "apps.tenants",                     # Tenant & Domain models
    "apps.users",                       # Global custom User model
    "apps.utility",
    "apps.console",
    "public",                           # Public landing page, login, etc.
]

TENANT_APPS = [
    "django.contrib.contenttypes",      # Required for tenant permissions
    "django.contrib.auth",              # Optional but recommended
    "tenant_users.permissions",         # REQUIRED here to create UserTenantPermissions per tenant
    # Your tenant-specific apps
    "apps.tenantsidemenu",
    "apps.photos",
    "apps.dashboard",
    "apps.events",
    "apps.security",
    "apps.notifications"
]

# INSTALLED_APPS = SHARED_APPS + TENANT_APPS
INSTALLED_APPS = list(SHARED_APPS) + [
    app for app in TENANT_APPS if app not in SHARED_APPS
]

# ------------------------------------------------------------------
# Middleware
# ------------------------------------------------------------------
MIDDLEWARE = [
    "django_tenants.middleware.main.TenantMainMiddleware",  # must be first
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    
    "tenant_users.tenants.middleware.TenantAccessMiddleware",  # must be after 'AuthenticationMiddleware'
    "apps.utility.tenantstatusmiddleware.ActiveTenantMiddleware",
    # "tenant_users.tenants.middleware.TenantAccessMiddleware",  # must be after 'AuthenticationMiddleware'
    "apps.utility.middleware.CustomTenantAccessMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.utility.middleware.RequestLoggingMiddleware"
]


# MIDDLEWARE = [
#     "django_tenants.middleware.main.TenantMainMiddleware",  # must be first
#     "corsheaders.middleware.CorsMiddleware", 
#     "django.middleware.security.SecurityMiddleware",
#     "django.contrib.sessions.middleware.SessionMiddleware",
#     "django.middleware.common.CommonMiddleware",
#     "django.middleware.csrf.CsrfViewMiddleware",
#     "django.contrib.auth.middleware.AuthenticationMiddleware",
#     "tenant_users.tenants.middleware.TenantAccessMiddleware",  # must be after 'AuthenticationMiddleware'
#     "apps.utility.tenantstatusmiddleware.ActiveTenantMiddleware",
#     # "apps.utility.middleware.CustomTenantAccessMiddleware",
#     # "apps.utility.middleware.TenantAccessMiddleware",
#     "django.contrib.messages.middleware.MessageMiddleware",
#     "django.middleware.clickjacking.XFrameOptionsMiddleware",
#     'config.middleware.upload_limit.UploadSizeLimitMiddleware',
#     'apps.utility.middleware.Custom404Middleware',
#     # "apps.utility.middleware.RequestLoggingMiddleware"
# ]

# ------------------------------------------------------------------
# URLs
# ------------------------------------------------------------------
# ROOT_URLCONF = "config.urls_public"          
# PUBLIC_SCHEMA_URLCONF = "config.urls"       

ROOT_URLCONF = "config.urls" # Used for tenant subdomains
PUBLIC_SCHEMA_URLCONF = "config.urls_public"  # Used only for public schema (root domain)

# ------------------------------------------------------------------
# Django-Tenants Configuration
# ------------------------------------------------------------------
TENANT_MODEL = "tenants.Tenant"
TENANT_DOMAIN_MODEL = "tenants.Domain"

SHOW_PUBLIC_IF_NO_TENANT_FOUND = True

# ------------------------------------------------------------------
# Authentication
# ------------------------------------------------------------------
AUTH_USER_MODEL = "users.User"

AUTHENTICATION_BACKENDS = [
    "tenant_users.permissions.backend.UserBackend",
]

LOGIN_URL = "https://evomomentsframe.in/mainadmin/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/mainadmin/"

# ------------------------------------------------------------------
# Templates
# ------------------------------------------------------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ------------------------------------------------------------------
# Database
# ------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django_tenants.postgresql_backend",
        "NAME": os.getenv("DATABASE_NAME"),
        "USER": os.getenv("DATABASE_USER"),
        "PASSWORD": os.getenv("DATABASE_PASSWORD"),
        "HOST": os.getenv("DATABASE_HOST", "localhost"),
        "PORT": os.getenv("DATABASE_PORT", "5432"),
    }
}

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")

MICROSOFT_CLIENT_ID = os.getenv("MICROSOFT_CLIENT_ID")
MICROSOFT_CLIENT_SECRET = os.getenv("MICROSOFT_CLIENT_SECRET")
PAYMENTGATEWAT_REDIRECT_URL = os.getenv("PAYMENTGATEWAT_REDIRECT_URL")


LOGO_URL = os.getenv("LOGO_URL")

DATABASE_ROUTERS = (
    'django_tenants.routers.TenantSyncRouter',
)

# ------------------------------------------------------------------
# Static & Media
# ------------------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "static/root"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# ------------------------------------------------------------------
# Sessions & Cookies (important for centralized login across subdomains)
# ------------------------------------------------------------------

# SESSION_COOKIE_DOMAIN = os.getenv("SESSION_COOKIE_DOMAIN", ".lvh.me")
# CSRF_COOKIE_DOMAIN = os.getenv("SESSION_COOKIE_DOMAIN", ".lvh.me")

BASE_DOMAIN = os.getenv("BASE_DOMAIN", "evomomentsframe.in")
SITE_SCHEME = os.getenv("SITE_SCHEME", "https")
SESSION_COOKIE_DOMAIN = os.getenv("SESSION_COOKIE_DOMAIN", ".evomomentsframe.in")
CSRF_COOKIE_DOMAIN = os.getenv("CSRF_COOKIE_DOMAIN", ".evomomentsframe.in")

SESSION_COOKIE_SECURE = False  # Set True in production
CSRF_COOKIE_SECURE = False     # Set True in production

CSRF_TRUSTED_ORIGINS = [
    "https://evomomentsframe.in",
    "https://*.evomomentsframe.in",  # Allows all subdomains like demo1.skelite.in
]


# SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
# SECURE_SSL_REDIRECT = True  # Optional, to force HTTPS
# ------------------------------------------------------------------
# EMAIL CONFIGURATION
# ------------------------------------------------------------------
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.smtp.EmailBackend')

EMAIL_HOST = os.getenv('EMAIL_HOST', "smtpout.secureserver.net")
EMAIL_PORT = int(os.getenv('EMAIL_PORT', 465))
EMAIL_USE_SSL = str(os.getenv('EMAIL_USE_SSL', 'True')).lower() == 'true'
EMAIL_USE_TLS = str(os.getenv('EMAIL_USE_TLS', 'False')).lower() == 'true'

EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', "evokemoments")
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', "evokemoements1234$")
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True
SECURE_SSL_REDIRECT = False


# ------------------------------------------------------------------
# Default primary key field type
# ------------------------------------------------------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"



PUBLIC_SCHEMA_NAME = "public"

# django-tenant-users
# https://django-tenant-users.readthedocs.io/en/latest/index.html

TENANT_USERS_DOMAIN = BASE_DOMAIN


# Password Reset Settings
# DJANGO_REST_PASSWORDRESET_NO_INFORMATION_LEAKAGE = True          # Always return 200 even if email doesn't exist
DJANGO_REST_PASSWORDRESET_NO_INFORMATION_LEAKAGE = False
DJANGO_REST_MULTITOKENAUTH_RESET_TOKEN_EXPIRY_TIME = 1            # 1 hour expiry (in hours)
DJANGO_REST_MULTITOKENAUTH_REQUIRE_USABLE_PASSWORD = True

# Optional: Stronger tokens
DJANGO_REST_PASSWORDRESET_TOKEN_CONFIG = {
    "CLASS": "django_rest_passwordreset.tokens.RandomStringTokenGenerator",
    "OPTIONS": {
        "min_length": 32,
        "max_length": 40,
    }
}


REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',  # For admin/API browsable
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    # 'DEFAULT_THROTTLE_CLASSES': [
    #     'rest_framework.throttling.AnonRateThrottle',
    #     'rest_framework.throttling.UserRateThrottle'
    # ],
    # 'DEFAULT_THROTTLE_RATES': {
    #     'anon': '100/day',                    # Optional: for unauth users
    #     'user': '1000/day',                   # General user rate
    #     'high_concurrency_search': '30/minute',  # ← This matches the scope!
    # }
}

# REST_FRAMEWORK = {
#     'DEFAULT_AUTHENTICATION_CLASSES': [
#         'rest_framework.authentication.SessionAuthentication',  # For admin/browsable API/web
#         # 'rest_framework_simplejwt.authentication.JWTAuthentication',  # For mobile/API
#     ],
#     # 'DEFAULT_PERMISSION_CLASSES': [
#     #     'rest_framework.permissions.IsAuthenticated',
#     # ],
    
#     # 'DEFAULT_THROTTLE_CLASSES': [
#     #     'rest_framework.throttling.AnonRateThrottle',
#     #     'rest_framework.throttling.UserRateThrottle'
#     # ],
#     # 'DEFAULT_THROTTLE_RATES': {
#     #     'anon': '100/day',                    # Optional: for unauth users
#     #     'user': '1000/day',                   # General user rate
#     #     'high_concurrency_search': '30/minute',  # ← This matches the scope!
#     # }
# }


SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'ROTATE_REFRESH_TOKENS': False,           # Important
    'BLACKLIST_AFTER_ROTATION': False,        # Important
    'AUTH_HEADER_TYPES': ('Bearer',),
}


# ==============================
# AWS CONFIG (SAFE – NO CALLS)
# ==============================

AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION")
AWS_S3_BUCKET_NAME = os.getenv("AWS_S3_BUCKET_NAME")
FACE_CONFIDENCE_THRESHOLD = float(os.getenv("FACE_CONFIDENCE_THRESHOLD", "80.0"))
MAX_FACES_PER_IMAGE = int(os.getenv("MAX_FACES_PER_IMAGE", "25"))
PHOTO_INDEX_QUEUE_URL = os.getenv("PHOTO_INDEX_QUEUE_URL")

MAX_PHOTOS_PER_REQUEST = int(os.getenv("MAX_PHOTOS_PER_REQUEST", "20"))
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# ------------------------------------------------------------------
# Celery Configuration (Redis broker)
# ------------------------------------------------------------------
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "Asia/Kolkata"
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60   # 30 minutes hard limit per task


# ==============================
# FILE UPLOAD HANDLING (to fix "cannot pickle 'BufferedRandom'" error)
# ==============================

# settings.py
FILE_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024     # 20 MB — protects whole request body

# ==============================
# LOGING SYSTEM
# ==============================

LOGS_DIR = BASE_DIR / "logs"

for sub in ["django", "error", "requests", "security"]:
    (LOGS_DIR / sub).mkdir(parents=True, exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,

    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name} {message}",
            "style": "{",
        },
    },

    "handlers": {
        "django_file": {
            "class": "logging.handlers.TimedRotatingFileHandler",
            "level": "INFO",
            "filename": str(BASE_DIR / "logs/django/django.log"),
            "when": "midnight",
            "interval": 1,
            "backupCount": 30,
            "formatter": "verbose",
            "encoding": "utf-8",
        },

        "error_file": {
            "class": "logging.handlers.TimedRotatingFileHandler",
            "level": "ERROR",
            "filename": str(BASE_DIR / "logs/error/error.log"),
            "when": "midnight",
            "interval": 1,
            "backupCount": 60,
            "formatter": "verbose",
            "encoding": "utf-8",
        },

        "request_file": {
            "class": "logging.handlers.TimedRotatingFileHandler",
            "level": "INFO",
            "filename": str(BASE_DIR / "logs/requests/requests.log"),
            "when": "midnight",
            "interval": 1,
            "backupCount": 14,
            "formatter": "verbose",
            "encoding": "utf-8",
        },

        "security_file": {
            "class": "logging.handlers.TimedRotatingFileHandler",
            "level": "INFO",
            "filename": str(BASE_DIR / "logs/security/security.log"),
            "when": "midnight",
            "interval": 1,
            "backupCount": 90,
            "formatter": "verbose",
            "encoding": "utf-8",
        },
    },

    "loggers": {
        "django": {
            "handlers": ["django_file"],
            "level": "INFO",
        },
        "django.request": {
            "handlers": ["error_file"],
            "level": "ERROR",
            "propagate": False,
        },
        "requests": {
            "handlers": ["request_file"],
            "level": "INFO",
            "propagate": False,
        },
        "security": {
            "handlers": ["security_file"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
