import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
django.setup()

from apps.tenants.models import Tenant, Domain

# Add 127.0.0.1.nip.io as the public domain so the login page works via nip.io
public_tenant = Tenant.objects.get(schema_name='public')

domain, created = Domain.objects.get_or_create(
    domain='127.0.0.1.nip.io',
    defaults={'tenant': public_tenant, 'is_primary': False}
)
if created:
    print("Created domain: 127.0.0.1.nip.io -> public")
else:
    print("Domain already exists: 127.0.0.1.nip.io -> ", domain.tenant.schema_name)

# List all domains now
print("\n=== All domains ===")
for d in Domain.objects.all():
    print(f"  {d.domain} -> {d.tenant.schema_name}")
