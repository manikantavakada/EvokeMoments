# your_app/throttles.py

from rest_framework.throttling import UserRateThrottle

class HighConcurrencyThrottle(UserRateThrottle):
    """
    High-concurrency throttle for face search API.
    Limits how often a user can perform expensive Rekognition searches.
    """
    scope = 'high_concurrency_search'  # This scope name is important!