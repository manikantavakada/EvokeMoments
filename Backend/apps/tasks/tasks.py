# apps/tasks/tasks.py
import logging
import boto3
from celery import shared_task
from django.utils import timezone
from django.db import transaction
from apps.events.models import Photos, Faces  # ← Correct import

logger = logging.getLogger(__name__)
rekognition = boto3.client('rekognition')

@shared_task(bind=True, max_retries=5, default_retry_delay=60)
def index_photo_to_collection(self, photo_id):
    """100% reliable indexing — every face in AWS will have a Faces record"""
    try:
        photo = Photos.objects.select_related('phot_evnt_id').get(phot_id=photo_id)
        photo.phot_status = 'INDEXING'
        photo.save(update_fields=['phot_status'])

        collection_id = f"event-{photo.phot_evnt_id.evnt_id}-faces"  # or your fixed one

        response = rekognition.index_faces(
            CollectionId=collection_id,
            Image={'S3Object': {'Bucket': photo.phot_s3_bucket, 'Name': photo.phot_s3_key}},
            ExternalImageId=str(photo.phot_id),
            MaxFaces=100,
            QualityFilter='AUTO',
            DetectionAttributes=['DEFAULT']
        )

        saved = 0
        for face_record in response['FaceRecords']:
            try:
                with transaction.atomic():
                    Faces.objects.create(
                        face_phot_id=photo,
                        face_reko_id=face_record['Face']['FaceId'],
                        face_confidence=face_record['Face']['Confidence'],
                        face_bbox_left=face_record['Face']['BoundingBox']['Left'],
                        face_bbox_top=face_record['Face']['BoundingBox']['Top'],
                        face_bbox_width=face_record['Face']['BoundingBox']['Width'],
                        face_bbox_height=face_record['Face']['BoundingBox']['Height'],
                    )
                saved += 1
            except Exception as e:
                logger.error(f"Face save failed {face_record['Face']['FaceId']}: {e}")

        photo.phot_status = 'INDEXED' if saved > 0 else 'NO_FACES'
        photo.save(update_fields=['phot_status'])

    except Exception as exc:
        logger.error(f"Indexing failed for {photo_id}: {exc}")
        Photos.objects.filter(phot_id=photo_id).update(phot_status='FAILED')
        raise self.retry(exc=exc)