# serializers.py
from tenant_users.permissions.models import UserTenantPermissions
from rest_framework import serializers
from django.contrib.auth import get_user_model
User = get_user_model()

class UserListSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = '__all__'
        
class mainAdminUserTenantPermissionsSerializer(serializers.ModelSerializer):
    user = UserListSerializer(read_only=True, source='profile')
    class Meta:
        model = UserTenantPermissions
        fields = '__all__'
    