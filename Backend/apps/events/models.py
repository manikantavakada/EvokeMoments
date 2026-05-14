from django.db import models
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone
from datetime import timedelta
import uuid
from apps.users.models import User

class EventUser(models.Model):
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    first_name = models.CharField(max_length=100, blank=True, null=True)
    last_name = models.CharField(max_length=100, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True,null=True)
    
    # feature implementation
    # profile_image = models.CharField(max_length=250, blank=True, null=True)
    
    # Password reset fields
    reset_token = models.UUIDField(null=True, blank=True, unique=True)
    reset_token_expiry = models.DateTimeField(null=True, blank=True)

    user_img = models.CharField(max_length=500, blank=True, null=True)
    
    # face recognization
    user_ref_photo_s3_key = models.CharField( max_length=500, blank=True, null=True)
    user_consent_given_at = models.DateTimeField(blank=True, null=True)
    
    user_reko_face_id = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        db_table = 'event_users'

    def set_password(self, raw_password):
        self.password = make_password(raw_password)
        self.save(update_fields=['password'])

    def check_password(self, raw_password):
        return check_password(raw_password, self.password)

    def generate_reset_token(self):
        """Generate a new reset token valid for 1 hour"""
        self.reset_token = uuid.uuid4()
        self.reset_token_expiry = timezone.now() + timedelta(hours=1)
        self.save(update_fields=['reset_token', 'reset_token_expiry'])
        return self.reset_token

    def is_reset_token_valid(self, token):
        """Check if token is valid and not expired"""
        return (
            self.reset_token == token and
            self.reset_token_expiry and
            timezone.now() < self.reset_token_expiry
        )

    def clear_reset_token(self):
        """Clear token after use"""
        self.reset_token = None
        self.reset_token_expiry = None
        self.save(update_fields=['reset_token', 'reset_token_expiry'])
    
    @property
    def is_authenticated(self):
        """
        Always return True for authenticated EventUser instances.
        This is required by DRF throttling, permissions, etc.
        """
        return True
    
    def __str__(self):
        return self.email
    
class Events(models.Model):
    evnt_id = models.AutoField(primary_key=True)
    evnt_name = models.CharField(max_length=255)
    evnt_ref_id = models.IntegerField(null=True, blank=True)
    evnt_desc = models.TextField(blank=True, null=True)
    evnt_start = models.DateTimeField()
    evnt_end = models.DateTimeField()
    evnt_created = models.DateTimeField(auto_now_add=True)

    #new fields
    evnt_status = models.CharField(max_length=20, blank=True, null=True)
    evnt_banner = models.CharField(max_length=500, blank=True, null=True)
    
    reko_collection_id = models.CharField(max_length=255, blank=True, null=True)
    indexing_status = models.CharField(max_length=20, default='PENDING')  # PENDING, INDEXING, READY, FAILED
    
    # 🔹 PHOTO ACCESS WINDOW
    photo_access_enabled = models.BooleanField(
        default=False,
        help_text="Enable this to allow users to search for their photos"
    )
    
    photo_access_enabled_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text="Timestamp when photo search was enabled (for audit/logic)"
    )
    
    photo_access_start = models.DateTimeField(blank=True, null=True)
    photo_access_end = models.DateTimeField(blank=True, null=True)

    evnt_photo_count = models.PositiveIntegerField(default=0)
    evnt_storage_used_gb = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    
    class Meta:
        db_table = 'events'
        unique_together = ('evnt_name', 'evnt_start')

class EventTags(models.Model):
    etag_id = models.AutoField(primary_key=True)  # Auto-increment ID
    etag_evnt = models.ForeignKey(Events, on_delete=models.CASCADE, db_index=True)
    etag_created_by = models.ForeignKey(EventUser, on_delete=models.CASCADE, db_index=True)
    etag_name = models.CharField(max_length=100)
    etag_slug = models.SlugField(max_length=120)
    etag_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "event_tags"
        unique_together = ("etag_evnt", "etag_created_by", "etag_slug")
        
        indexes = [
            models.Index(fields=["etag_evnt", "etag_slug"]),
            models.Index(fields=["etag_evnt", "etag_created_by"]),
        ]

class Photo_Categories(models.Model):
    pcat_id = models.AutoField(primary_key=True)
    pcat_name = models.CharField(max_length=100)
    pcat_lupdated = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    pcat_created_at = models.DateTimeField(auto_now_add=True)
   
    class Meta:
        db_table = 'photo_categories'

class Photos(models.Model):
    phot_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phot_evnt_id = models.ForeignKey(Events, on_delete=models.CASCADE, db_column='evnt_id')

    phot_s3_bucket = models.CharField(max_length=255)
    phot_s3_key = models.CharField(max_length=500)

    # NEW: For thumbnail support (minimal addition - blank=True/null=True for backward compatibility with old photos)
    phot_thumbnail_s3_key = models.CharField(max_length=500, blank=True, null=True)

    phot_orig_filename = models.CharField(max_length=255, blank=True, null=True)
    phot_filesize = models.BigIntegerField(blank=True, null=True)

    phot_reko_image_id = models.CharField(max_length=255, blank=True, null=True)
    phot_status = models.CharField(
        max_length=20,
        choices=[
            ("CREATED", "Created"),
            ("UPLOADED", "Uploaded"),
            ("INDEXED", "Indexed"),
            ("FAILED", "Failed"),
        ],
        default="CREATED"
    )
    phot_category = models.ForeignKey(Photo_Categories, on_delete=models.SET_NULL, null=True, blank=True)
    phot_uploaded_at = models.DateTimeField(auto_now_add=True)
    phot_create_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'photos'
        unique_together = ('phot_s3_bucket', 'phot_s3_key')

class PhotoTagMappings(models.Model):
    phtg_id = models.AutoField(primary_key=True)
    phtg_photo = models.ForeignKey(Photos, on_delete=models.CASCADE, db_index=True, related_name='photo_tag_mappings')
    phtg_tag = models.ForeignKey(EventTags, on_delete=models.CASCADE, db_index=True)

    class Meta:
        db_table = "photo_tag_mappings"
        unique_together = ("phtg_photo", "phtg_tag")
        indexes = [
            models.Index(fields=["phtg_photo", "phtg_tag"]),
            models.Index(fields=["phtg_tag", "phtg_photo"]),
        ]

class Faces(models.Model):
    face_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    face_phot_id = models.ForeignKey(Photos, on_delete=models.CASCADE, db_column='phot_id')

    face_reko_id = models.CharField(max_length=255)
    face_confidence = models.FloatField(blank=True, null=True)

    face_bbox_left = models.FloatField(blank=True, null=True)
    face_bbox_top = models.FloatField(blank=True, null=True)
    face_bbox_width = models.FloatField(blank=True, null=True)
    face_bbox_height = models.FloatField(blank=True, null=True)

    face_detected_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'faces'

class UserFaceMappings(models.Model):
    ufmp_id = models.AutoField(primary_key=True)
    ufmp_user_id = models.ForeignKey(EventUser, on_delete=models.CASCADE, db_column='user_id')
    ufmp_face_id = models.ForeignKey(Faces, on_delete=models.CASCADE, db_column='face_id')

    ufmp_source = models.CharField(max_length=100)
    ufmp_confidence = models.FloatField(blank=True, null=True)
    ufmp_mapped_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_face_mappings'
        unique_together = ('ufmp_user_id', 'ufmp_face_id')

class EventCommonPhotos(models.Model):
    ecom_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ecom_evnt_id = models.ForeignKey(Events, on_delete=models.CASCADE, db_column='evnt_id')
    ecom_phot_id = models.ForeignKey(Photos, on_delete=models.CASCADE, db_column='phot_id')
    
    ecom_rank = models.PositiveIntegerField(  # For manual sorting (e.g., display order)
        default=0,
        help_text="Lower = higher priority (e.g., 1 = first in gallery)"
    )
    ecom_category = models.CharField(  # Optional: "Group", "Stage", "Highlights"
        max_length=50,
        blank=True,
        null=True,
        choices=[('group', 'Group Shots'), ('stage', 'Stage'), ('highlights', 'Highlights')]
    )
    ecom_approved_at = models.DateTimeField(  # For workflows
        auto_now_add=True,
        help_text="When marked as common"
    )
    
    class Meta:
        db_table = 'event_common_photos'
        unique_together = ('ecom_evnt_id', 'ecom_phot_id')  # No duplicates per event
        indexes = [
            models.Index(fields=['ecom_evnt_id', 'ecom_rank'], name='idx_ecom_rank'),
            models.Index(fields=['ecom_evnt_id', 'ecom_category'], name='idx_ecom_category'),
        ]
        ordering = ['ecom_rank']
