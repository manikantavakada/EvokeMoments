# config/settings/__init__.py

# This file tells Django to use the correct settings module based on environment
from .development import *  # Default to development when running locally

# In production, override with:
# from .production import *