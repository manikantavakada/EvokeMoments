from django.http import Http404
from django.shortcuts import render
from django_tenants.middleware.main import TenantMainMiddleware
from django_tenants.utils import get_public_schema_name

class ActiveTenantMiddleware(TenantMainMiddleware):
    """
    Sets the tenant and checks if it is active.
    If inactive → shows tenant_suspended.html
    """

    def get_tenant(self, *args, **kwargs):
        # Get tenant normally
        tenant = super().get_tenant(*args, **kwargs)

        # Skip check for public schema (main admin area)
        public_schema = get_public_schema_name()
        if tenant.schema_name == public_schema or tenant.schema_name == 'public':
            return tenant

        # If tenant is inactive → show suspended page
        if not getattr(tenant, 'is_active', True):
            request = kwargs.get('request') or (args[-1] if len(args) > 2 else None)
            
            if request:
                return render(request, 'tenant_suspended.html', {
                    'tenant': tenant,
                    'message': f"{tenant.name} has been temporarily suspended by the administrator."
                }, status=403)
            
            # Fallback if request not found
            raise Http404("This tenant is currently inactive.")

        return tenant