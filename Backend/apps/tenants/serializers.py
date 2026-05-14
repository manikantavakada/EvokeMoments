# serializers.py

from rest_framework import serializers
from .models import *
from apps.users.serializers import UserListSerializer

class FeatureSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feature
        fields = ['fetr_id', 'fetr_name'] 

class PackageFeatureSerializer(serializers.ModelSerializer):
    feature = FeatureSerializer(read_only=True, source='pcft_fetr_id')
    class Meta:
        model = PackageFeature
        fields = '__all__' 

class TenantSubscriptionPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenantSignupPayment
        fields = '__all__' 

class SubscribedpackageSerializer(serializers.ModelSerializer):
    pckg_created_by = UserListSerializer(read_only=True)
    pckg_last_updated_by = UserListSerializer(read_only=True)
    features = PackageFeatureSerializer(source="packagefeature_set", many=True, read_only=True)
    
    class Meta:
        model = Package
        fields = '__all__' 
        
class TenantSubscriptionSnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenantSubscriptionSnapshot
        fields = '__all__'
        
class TenantSubscriptionSerializer(serializers.ModelSerializer):
    snapshot = TenantSubscriptionSnapshotSerializer(read_only=True)
    package = SubscribedpackageSerializer(read_only=True)
    payment = TenantSubscriptionPaymentSerializer(read_only=True)
    
    class Meta:
        model = TenantSubscription
        fields = '__all__'
        
class TenantSerializer(serializers.ModelSerializer):
    subscriptions = TenantSubscriptionSerializer(read_only=True, many=True)

    class Meta:
        model = Tenant
        fields = '__all__'

class DomainSerializer(serializers.ModelSerializer):
    tenant = TenantSerializer(read_only=True)  
    
    class Meta:
        model = Domain
        fields = '__all__'
              
class PackageLimitSerializer(serializers.ModelSerializer):
    class Meta:
        model = PackageLimit
        fields = '__all__'
        
class PackageSerializer(serializers.ModelSerializer):
    limits = PackageLimitSerializer(many=True, read_only=True)
    pckg_created_by = UserListSerializer(read_only=True)
    pckg_last_updated_by = UserListSerializer(read_only=True)
    features = PackageFeatureSerializer(source="packagefeature_set", many=True, read_only=True)
    class Meta:
        model = Package
        fields = '__all__'
        

class gePackageSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Package
        fields = ("pckg_id", "pckg_name")

class PaymentGatewayConfigSerializer(serializers.ModelSerializer):
    gateway_code = serializers.CharField(source="pgty_gateway.pygw_code")
    gateway_name = serializers.CharField(source="pgty_gateway.pygw_name")

    class Meta:
        model = PaymentGatewayConfig
        fields = (
            "gateway_code",
            "gateway_name",
            "pgty_mode",
        )

class TenantSignupPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenantSignupPayment
        fields = '__all__'
        
class TenantSignupSerializer(serializers.ModelSerializer):
    package = PackageSerializer(read_only=True)
    # tenant = TenantSerializer(read_only=True)
    class Meta:
        model = TenantSignup
        fields = '__all__'
        
