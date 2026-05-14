# apps/public/api_views.py  (or in a new app like apps/api)

from django.contrib.auth import authenticate, login
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

@csrf_exempt
@require_POST
def login_api(request):

    
    username = request.POST.get('username')
    password = request.POST.get('password')

    if not username or not password:
        return JsonResponse({
            "status": "error",
            "message": "Username and password are required."
        }, status=400)

    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({
            "status": "error",
            "message": "Invalid credentials."
        }, status=401)

    # Log the user in (creates session cookie)
    login(request, user)

    # Determine redirect URL based on user type
    if user.is_superuser or user.is_staff:
        redirect_url = "/admin/"  # Will be on the current tenant subdomain
    else:
        redirect_url = "/tenantdashboard/"  # Your tenant dashboard

    return JsonResponse({
        "status": "success",
        "message": "Login successful",
        "user": {
            "username": user.username,
            "email": user.email,
            "is_staff": user.is_staff,
            "is_superuser": user.is_superuser,
        },
        "redirect_url": redirect_url
    })