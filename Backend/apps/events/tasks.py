import logging
from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django_tenants.utils import schema_context
from apps.events.models import EventUser, Events
import requests
from apps.utility.whatsapp import *
import boto3
from apps.events.models import *
from django.db import transaction
from apps.photo_analysis.views import S3Service


rekognition = boto3.client(
    "rekognition",
    region_name="us-east-1"  # MUST match S3 bucket region
)
# sqs = boto3.client("sqs", region_name="us-east-1")
QUEUE_URL = settings.PHOTO_INDEX_QUEUE_URL

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 10},
)
def notify_event_users_photos_enabled(
    self,
    schema_name=None,
    event_id=None,
    event_photos_url=None,
):
    """
    Notify tenant-wise end users when photo access is enabled
    """
    
    logger.info(
        "📨 Email task STARTED | schema=%s | event_id=%s",
        schema_name,
        event_id,
    )

    with schema_context(schema_name):
        event = Events.objects.filter(evnt_id=event_id).first()
        if not event:
            logger.warning(
                "⚠️ Event not found | schema=%s | event_id=%s",
                schema_name,
                event_id,
            )
            return "Event not found"

        users = EventUser.objects.filter(is_active=True, id = 14)

        if not users.exists():
            logger.warning(
                "⚠️ No active users | schema=%s | event_id=%s",
                schema_name,
                event_id,
            )
            return "No event users found"

        event_name = event.evnt_name

        for user in users:
            
            if not user.email:
                logger.debug(
                        "Skipping user without email | user_id=%s",
                        user.id,
                    )
                continue

            context = {
                "logo_url": getattr(
                    settings,
                    "EMAIL_LOGO_URL",
                    "https://evomomentsframe.in/static/logo.png",
                ),
                "user_first_name": user.first_name or user.email or "there",
                "event_name": event_name,
                "event_photos_url": event_photos_url,
            }

            html_message = render_to_string(
                "emails/photo_access_enabled.html",
                context,
            )
            
            plain_message = strip_tags(html_message)

            email = EmailMultiAlternatives(
                subject=f"Photos are now available for: {event_name}",
                body=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[user.email],
            )

            email.attach_alternative(html_message, "text/html")
            email.send(fail_silently=False)
            
            logger.info(
                "✅ Email task COMPLETED | schema=%s | event=%s",
                schema_name,
                event_name
            )

        return f"Emails sent for event {event_name}"


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 10})
def notify_event_users_photos_enabled_whatsapp(self, schema_name, event_id, event_photos_url=None):

    logger.info("📨 WhatsApp task STARTED | schema=%s | event_id=%s", schema_name, event_id)

    with schema_context(schema_name):
        event = Events.objects.filter(evnt_id=event_id).first()
        if not event:
            return "Event not found"

        users = EventUser.objects.filter(is_active=True, id =14)

        for user in users:
            if not user.phone:
                continue

            body_params = [
                {"type": "text", "text": user.first_name or "there"},
                {"type": "text", "text": event.evnt_name},
                {"type": "text", "text": event_photos_url},
            ]

            # send_test_whatsapp_template(
            #     to_number=settings.WHATSAPP_TEST_NUMBER,  # test mode
            #     template_name="jaspers_market_order_confirmation_v1",
            #     body_params=body_params,
            # )
            
            send_test_whatsapp_template()

            logger.info("✅ WhatsApp sent | user=%s", user.id)

    return "WhatsApp notifications sent"


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 15},
)
def index_photo_task(
    self,
    bucket,
    key,
    event_id,
    tenant_id,
):
    """
    Index faces from a photo into Rekognition and store metadata.
    Triggered via SQS → Celery.
    """

    logger.info(
        "🧠 Index START | tenant=%s | event=%s | key=%s",
        tenant_id,
        event_id,
        key,
    )

    collection_id = f"{tenant_id}_event_{event_id}"

    with schema_context(tenant_id):

        # 1️⃣ Validate event
        event = Events.objects.filter(evnt_id=event_id).first()
        
        if not event:
            logger.warning("⚠️ Event not found | %s", event_id)
            return "Event not found"

        # 2️⃣ Get photo (idempotency anchor)
        photo = Photos.objects.filter(
            phot_evnt_id=event,
            phot_s3_bucket=bucket,
            phot_s3_key=key,
        ).first()

        if not photo:
            logger.warning("⚠️ Photo DB record missing | %s", key)
            return "Photo not found"

        # 3️⃣ Skip if already processed
        if photo.phot_status == "PROCESSED":
            logger.info("⏭️ Photo already processed | %s", photo.phot_id)
            return "Already processed"

        # 4️⃣ Ensure Rekognition collection exists
        try:
            rekognition.describe_collection(CollectionId=collection_id)
        except rekognition.exceptions.ResourceNotFoundException:
            rekognition.create_collection(CollectionId=collection_id)
            logger.info("📦 Collection created | %s", collection_id)

        # 5️⃣ Rekognition + DB write (atomic)
        try:
            with transaction.atomic():

                response = rekognition.index_faces(
                    CollectionId=collection_id,
                    Image={
                        "S3Object": {
                            "Bucket": photo.phot_s3_bucket,
                            "Name": photo.phot_s3_key,
                        }
                    },
                    MaxFaces=50,
                    ExternalImageId=str(photo.phot_id),  # ✅ dedup key
                    DetectionAttributes=["DEFAULT"],
                )

                records = response.get("FaceRecords", [])

                # 6️⃣ No faces detected → still mark processed
                if not records:
                    photo.phot_status = "PROCESSED"
                    photo.save(update_fields=["phot_status"])

                    logger.info("😐 No faces detected | %s", photo.phot_id)
                    return "No faces detected"

                # 7️⃣ Prepare face rows
                face_rows = []
                for rec in records:
                    face = rec["Face"]
                    bbox = face["BoundingBox"]

                    face_rows.append(
                        Faces(
                            face_phot_id=photo,
                            face_reko_id=face["FaceId"],
                            face_confidence=face["Confidence"],
                            face_bbox_left=bbox["Left"],
                            face_bbox_top=bbox["Top"],
                            face_bbox_width=bbox["Width"],
                            face_bbox_height=bbox["Height"],
                        )
                    )

                # 8️⃣ Bulk insert (idempotent)
                Faces.objects.bulk_create(
                    face_rows,
                    ignore_conflicts=True,  # ✅ prevents duplicates
                )

                # 9️⃣ Mark photo processed
                photo.phot_status = "PROCESSED"
                photo.save(update_fields=["phot_status"])
                
                
                # sqs.delete_message(
                #     QueueUrl=QUEUE_URL,
                #     ReceiptHandle=msg["ReceiptHandle"]
                # )

                logger.info(
                    "✅ Index COMPLETED | photo=%s | faces=%s",
                    photo.phot_id,
                    len(face_rows),
                )

                return f"{len(face_rows)} faces indexed"

        except Exception as exc:
            # 10️⃣ Failure handling
            photo.phot_status = "FAILED"
            photo.save(update_fields=["phot_status"])

            logger.exception(
                "❌ Index FAILED | photo=%s | error=%s",
                photo.phot_id,
                exc,
            )
            raise exc
        

@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 15},
)
def generate_thumbnail_task(
    self,
    bucket,
    key,
    event_id,
    tenant_id,
):
    """
    Generate and upload thumbnail for a photo.
    Triggered via SQS → Celery (same queue as indexing).
    """

    logger.info(
        "🖼️ Thumbnail START | tenant=%s | event=%s | key=%s",
        tenant_id,
        event_id,
        key,
    )

    s3_client = boto3.client("s3", region_name="us-east-1")

    with schema_context(tenant_id):

        # 1️⃣ Validate event
        event = Events.objects.filter(evnt_id=event_id).first()
        
        if not event:
            logger.warning("⚠️ Event not found | %s", event_id)
            return "Event not found"

        # 2️⃣ Get photo (idempotency anchor)
        photo = Photos.objects.filter(
            phot_evnt_id=event,
            phot_s3_bucket=bucket,
            phot_s3_key=key,
        ).first()

        if not photo:
            logger.warning("⚠️ Photo DB record missing | %s", key)
            return "Photo not found"

        # 3️⃣ Skip if already has thumbnail
        if photo.phot_thumbnail_s3_key:
            logger.info("⏭️ Thumbnail already exists | %s", photo.phot_id)
            return "Thumbnail already exists"

        # 4️⃣ Fetch original file from S3
        try:
            response = s3_client.get_object(Bucket=bucket, Key=key)
            file_bytes = response['Body'].read()
            logger.info("✅ Original fetched from S3 | %s", key)
        except Exception as e:
            logger.error(f"❌ Failed to fetch original from S3: {str(e)}")
            return "Failed to fetch original"

        # 5️⃣ Generate thumbnail
        try:
            thumb_bytes = (S3Service).generate_thumbnail(file_bytes)
            if not thumb_bytes:
                logger.warning("⚠️ Thumbnail generation returned None | %s", photo.phot_id)
                return "Thumbnail generation failed"
            logger.info("✅ Thumbnail generated | %s", photo.phot_id)
        except Exception as e:
            logger.error(f"❌ Thumbnail generation failed: {str(e)}")
            return "Thumbnail generation failed"

        # 6️⃣ Build thumbnail S3 key
        tenant_schema = tenant_id
        thumbnail_s3_key = f"{tenant_schema}/events/{event_id}/photos/thumbs/{uuid.uuid4()}_{photo.phot_orig_filename}"

        # 7️⃣ Upload thumbnail to S3
        try:
            s3_client.put_object(
                Bucket=bucket,
                Key=thumbnail_s3_key,
                Body=thumb_bytes.getvalue(),
                ContentType="image/jpeg"
            )
            logger.info("✅ Thumbnail uploaded to S3 | %s", thumbnail_s3_key)
        except Exception as e:
            logger.error(f"❌ Failed to upload thumbnail: {str(e)}")
            return "Failed to upload thumbnail"

        # 8️⃣ Update photo record
        try:
            with transaction.atomic():
                photo.phot_thumbnail_s3_key = thumbnail_s3_key
                photo.save(update_fields=["phot_thumbnail_s3_key"])
                logger.info("✅ Thumbnail COMPLETED | photo=%s | key=%s", photo.phot_id, thumbnail_s3_key)
                return f"Thumbnail created: {thumbnail_s3_key}"
        except Exception as e:
            logger.error(f"❌ Failed to update photo record: {str(e)}")
            raise e


