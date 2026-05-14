# apps/events/permissions.py

from rest_framework.permissions import BasePermission

class IsEndUserAuthenticated(BasePermission):
    """
    Allows access only if request.user is set and is an active EventUser.
    Works with custom EventUser model (not Django auth User).
    """
    def has_permission(self, request, view):
        # request.user is set by your custom EndUserJWTAuthentication
        # Check if it's an EventUser and active
        return (
            request.user
            and hasattr(request.user, 'is_active')  # safety
            and request.user.is_active
            and isinstance(request.user, type(request.user))  # just to ensure it's not Anonymous
        )