from django_tenants.utils import schema_context
from django.contrib.auth import get_user_model

User = get_user_model()
with schema_context('demo1'):
    users = User.objects.all()
    print("Users in demo1 schema:")
    for u in users:
        print(f"- {u.email} (Superuser: {u.is_superuser})")
