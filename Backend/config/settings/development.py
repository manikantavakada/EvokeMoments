# config/settings/development.py

from .base import *

# ------------------------------------------------------------------
# Development only settings
# ------------------------------------------------------------------
DEBUG = True

# Additional allowed hosts for dev
ALLOWED_HOSTS += [".localhost", "127.0.0.1", ".nip.io", "localhost"]

# Email backend – prints emails to console


# Detailed error pages
INTERNAL_IPS = ["127.0.0.1"]

# Django debug toolbar (optional – install if you want)
# INSTALLED_APPS += ["debug_toolbar"]
# MIDDLEWARE += ["debug_toolbar.middleware.DebugToolbarMiddleware"]

# Relaxed security for dev
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_DOMAIN = ".127.0.0.1.nip.io"
CSRF_COOKIE_DOMAIN = ".127.0.0.1.nip.io"
BASE_DOMAIN = "127.0.0.1.nip.io:8001"
SITE_SCHEME = "http"
CSRF_TRUSTED_ORIGINS = [
    "http://127.0.0.1:8001",
    "http://localhost:8001",
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1.nip.io:8001",
    "http://*.127.0.0.1.nip.io:8001",
    "http://127.0.0.1.nip.io:5173",
    "http://*.127.0.0.1.nip.io:5173",
]

# Show public schema even on invalid subdomains (helpful in dev)
SHOW_PUBLIC_IF_NO_TENANT_FOUND = False
