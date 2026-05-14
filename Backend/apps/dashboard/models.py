from django.db import models
from apps.events.models import *

class PhotoDownloadLog(models.Model):
    phdl_id = models.BigAutoField(primary_key=True)
    phdl_photo = models.ForeignKey(Photos, on_delete=models.CASCADE, db_index=True)
    phdl_event = models.ForeignKey(Events, on_delete=models.CASCADE, db_index=True)
    phdl_user = models.ForeignKey(EventUser, null=True, blank=True, on_delete=models.SET_NULL, db_index=True)
    phdl_downloaded_at = models.DateTimeField(auto_now_add=True, db_index=True)
    phdl_file_size = models.BigIntegerField(null=True, blank=True)

    class Meta:
        db_table = "analytics_photo_download_log"
        indexes = [
            models.Index(fields=["phdl_downloaded_at"]),
            models.Index(fields=["phdl_event", "phdl_downloaded_at"]),
            models.Index(fields=["phdl_photo", "phdl_downloaded_at"]),
        ]
        
class EventAnalytics(models.Model):
    
    enal_id = models.BigAutoField(primary_key=True)
    enal_event = models.OneToOneField(Events,on_delete=models.CASCADE)
    enal_total_photos = models.BigIntegerField(default=0)
    enal_total_downloads = models.BigIntegerField(default=0)
    enal_total_registered_users = models.BigIntegerField(default=0)
    enal_storage_used_bytes = models.BigIntegerField(default=0)
    enal_updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "analytics_event_stats"
        
class TenantDashboardStats(models.Model):
    tdbs_id = models.SmallAutoField(primary_key=True)
    tdbs_total_events = models.IntegerField(default=0)
    tdbs_total_photos = models.BigIntegerField(default=0)
    tdbs_total_admin_users = models.IntegerField(default=0)
    tdbs_total_registered_users = models.BigIntegerField(default=0)
    tdbs_total_storage_bytes = models.BigIntegerField(default=0)
    tdbs_total_downloads = models.BigIntegerField(default=0)
    tdbs_last_calculated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "analytics_tenant_dashboard"
            
class DailyDownloadStats(models.Model):
    ddls_id = models.BigAutoField(primary_key=True)
    ddls_date = models.DateField(db_index=True)
    ddls_event = models.ForeignKey(Events, on_delete=models.CASCADE, db_index=True)
    ddls_total_downloads = models.IntegerField(default=0)

    class Meta:
        db_table = "analytics_daily_downloads"
        unique_together = ("ddls_date", "ddls_event")
        indexes = [
            models.Index(fields=["ddls_date"]),
            models.Index(fields=["ddls_event", "ddls_date"]),
        ]


