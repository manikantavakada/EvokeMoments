from rest_framework import serializers
from .models import *

class DashboardCardSerializer(serializers.Serializer):
    """
    Represents a single dashboard card with icon and count.
    Used in home dashboard response.
    """
    card_type = serializers.CharField()  # 'events', 'photos', 'admin_users', 'reg_users', 'storage'
    label = serializers.CharField()
    count = serializers.IntegerField()
    icon = serializers.CharField()  # Icon name or path
    unit = serializers.CharField(required=False, allow_blank=True)  # 'GB', 'MB', etc.

    def to_representation(self, instance):
        """Format the card data for frontend"""
        return {
            'card_type': instance['card_type'],
            'label': instance['label'],
            'count': instance['count'],
            'icon': instance['icon'],
            'unit': instance.get('unit', ''),
        }

class DailyDownloadDataSerializer(serializers.ModelSerializer):
    """
    Single day's download stats for "Photo Downloads Day Wise" chart.
    """
    date_str = serializers.SerializerMethodField()

    class Meta:
        model = DailyDownloadStats
        fields = ['date', 'date_str', 'total_downloads', 'event']

    def get_date_str(self, obj):
        """Format date as YYYY-MM-DD for frontend"""
        return obj.date.strftime('%Y-%m-%d')

class EventDownloadStatsSerializer(serializers.Serializer):
    """
    Event-wise download stats for "Photo Downloads Event Wise" chart.
    """
    event_id = serializers.IntegerField()
    event_name = serializers.CharField()
    total_downloads = serializers.IntegerField()
    total_photos = serializers.IntegerField()

class DashboardGraphDataSerializer(serializers.Serializer):
    """
    Complete graph data response structure.
    """
    daily_downloads = serializers.ListField(child=DailyDownloadDataSerializer())
    event_downloads = serializers.ListField(child=EventDownloadStatsSerializer())

class DashboardHomeSerializer(serializers.Serializer):
    """
    Complete dashboard home screen response.
    Contains all 5 cards and last update timestamp.
    """
    cards = serializers.ListField(child=DashboardCardSerializer())
    last_updated = serializers.DateTimeField()

class DashboardDetailSerializer(serializers.Serializer):
    """
    Detailed dashboard view - includes home cards + graph data.
    """
    cards = serializers.ListField(child=DashboardCardSerializer())
    daily_downloads = serializers.ListField(child=DailyDownloadDataSerializer())
    event_downloads = serializers.ListField(child=EventDownloadStatsSerializer())
    last_updated = serializers.DateTimeField()
