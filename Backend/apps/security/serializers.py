from tenant_users.permissions.models import UserTenantPermissions
from rest_framework import serializers
from .models import *
from apps.users.serializers import *

class UserTenantPermissionsSerializer(serializers.ModelSerializer):
    user = UserListSerializer(read_only=True, source='profile')
    class Meta:
        model = UserTenantPermissions
        fields = '__all__'