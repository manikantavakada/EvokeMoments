import uuid
import boto3
import logging
from django.conf import settings
from io import BytesIO
from PIL import Image
from PIL.Image import Resampling  # For thumbnail resampling (LANCZOS is now Resampling.LANCZOS in newer PIL)
import botocore.exceptions  # ← ADD this import at top if missing
logger = logging.getLogger(__name__)
from botocore.exceptions import ClientError
import os
import psycopg2
from django.db import connection
from apps.events.models import Photos, Faces
import json
import urllib.parse
from django_tenants.utils import schema_context

# ======================================================
# S3 SERVICE (UPDATED FOR FAST PUBLIC THUMB + SIGNED ORIGINALS)
# ======================================================

sqs = boto3.client("sqs", region_name="us-east-1")

# ======================================================
# S3 SERVICE (UPDATED FOR FAST PUBLIC THUMB + SIGNED ORIGINALS)
# ======================================================
class S3Service:
    """
    Service responsible only for S3 operations.
    - Thumbnails: Public-read, unsigned URLs for instant gallery loading.
    - Originals: Private, signed URLs for full view/download (long exp for caching).
    """

    def __init__(self):
        self.client = boto3.client(
            "s3",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        self.bucket = settings.AWS_S3_BUCKET_NAME
        self.region = settings.AWS_REGION



    def build_event_photo_key(self, tenant_schema, event_id, original_filename):
        return f"{tenant_schema}/events/{event_id}/photos/{uuid.uuid4()}_{original_filename}"

    def build_event_photo_thumbnail_key(self, tenant_schema, event_id, original_filename):
        return f"{tenant_schema}/events/{event_id}/photos/thumbs/{uuid.uuid4()}_{original_filename}"
    

    
    @staticmethod
    def generate_thumbnail(file_bytes, max_width=300, max_height=300, quality=85):
        """Generate JPEG thumbnail from image bytes."""
        try:
            from PIL import ImageOps  # ← Move to top of file in production, but ok here too
            
            img = Image.open(BytesIO(file_bytes))
            
            # ← NEW: Fix EXIF orientation (this is the real fix)
            img = ImageOps.exif_transpose(img)
            
            # Convert RGBA to RGB if needed (JPEG compat) – your existing code
            if img.mode in ('RGBA', 'LA', 'P'):
                rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                rgb_img.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = rgb_img

            # Generate thumbnail – unchanged
            img.thumbnail((max_width, max_height), Resampling.LANCZOS)

            # Save to BytesIO – unchanged
            thumb_bytes = BytesIO()
            img.save(thumb_bytes, format='JPEG', quality=quality, optimize=True)
            thumb_bytes.seek(0)

            return thumb_bytes

        except Exception as e:
            logger.error(f"Thumbnail generation failed: {str(e)}", exc_info=True)
            return None 


    


    # --------------------------------------------------
    # STREAMING UPLOAD (CRITICAL)
    # --------------------------------------------------

    def upload_fileobj(
        self,
        file_obj,
        key: str,
        content_type: str = None,
        acl: str = "private",
    ) -> None:
        """
        Stream upload to S3.

        - Uses constant memory
        - Handles large files safely
        - File object MUST be seekable
        """

        if not file_obj:
            raise ValueError("file_obj is required")

        extra_args = {}
        if content_type:
            extra_args["ContentType"] = content_type
        if acl:
            extra_args["ACL"] = acl

        try:
            # IMPORTANT: rewind file in case Django touched it
            if hasattr(file_obj, "seek"):
                file_obj.seek(0)

            self.client.upload_fileobj(
                Fileobj=file_obj,
                Bucket=self.bucket,
                Key=key,
                ExtraArgs=extra_args
            )

            logger.info(f"S3 upload successful: {key}")

        except ClientError as e:
            logger.error(f"S3 upload failed for {key}: {e}", exc_info=True)
            raise





    def generate_signed_url(
        self,
        key: str,
        expires_in: int = 3600,
        download_filename: str = None,
    ) -> str:
        """
        Generate signed URL for viewing/downloading.
        Call ONLY when user explicitly requests image.
        """

        params = {
            "Bucket": self.bucket,
            "Key": key,
        }

        if download_filename:
            params["ResponseContentDisposition"] = (
                f'attachment; filename="{download_filename}"'
            )

        try:
            url = self.client.generate_presigned_url(
                ClientMethod="get_object",
                Params=params,
                ExpiresIn=expires_in,
            )
            return url

        except ClientError as e:
            logger.error(f"Signed URL generation failed for {key}: {e}", exc_info=True)
            raise


    # --------------------------------------------------
    # DELETE
    # --------------------------------------------------

    # def delete_file(self, key: str) -> None:
    #     try:
    #         self.client.delete_object(
    #             Bucket=self.bucket,
    #             Key=key
    #         )
    #         logger.info(f"S3 delete successful: {key}")

    #     except ClientError as e:
    #         logger.error(f"S3 delete failed for {key}: {e}", exc_info=True)
    #         raise
    
    def delete_file(self, key: str) -> None:
        try:
            self.client.delete_object(
                Bucket=self.bucket,
                Key=key
            )
            logger.info(f"S3 delete successful: {key}")
        except ClientError as e:
            logger.error(f"S3 delete failed for {key}: {e}", exc_info=True)
            raise



    def delete_multiple_files(self, bucket, keys):
        """
        keys = list of S3 object keys
        AWS allows max 1000 keys per request
        """
        if not keys:
            return

        objects = [{"Key": key} for key in keys if key]

        # AWS hard limit = 1000
        for i in range(0, len(objects), 1000):
            chunk = objects[i:i + 1000]

            self.client.delete_objects(
                Bucket=bucket,
                Delete={
                    "Objects": chunk,
                    "Quiet": True
                }
            )



    #########################################
    def upload_file(self, file_bytes, bucket, key, content_type=None, acl=None):
        if not file_bytes:
            raise ValueError("Empty file bytes")

        if not bucket:
            raise ValueError("Bucket name missing")

        extra_args = {}
        if content_type:
            extra_args["ContentType"] = content_type

        if acl:
            extra_args["ACL"] = acl

        def _upload_with_args(args):
            return self.client.put_object(
                Bucket=bucket,
                Key=key,
                Body=file_bytes,
                **args
            )

        try:
            _upload_with_args(extra_args)
            return key
        except botocore.exceptions.ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = e.response['Error']['Message']
            logger.error(f"S3 ClientError for {key}: Code={error_code}, Msg={error_msg}, Response={e.response}")

            if error_code in ['AccessControlListNotSupported', 'InvalidAccessControlList']:
                if 'ACL' in extra_args:
                    del extra_args['ACL']
                    logger.warning(f"ACL skipped for {key} (error: {error_code}); retrying without ACL")
                    try:
                        _upload_with_args(extra_args)
                        return key
                    except botocore.exceptions.ClientError as retry_e:
                        retry_code = retry_e.response['Error']['Code']
                        logger.error(f"Retry failed for {key}: Code={retry_code}, Msg={retry_e.response['Error']['Message']}")
                        raise

            raise
        except Exception as e:
            logger.error(f"Unexpected upload error for {key}: {str(e)}")
            raise


    def get_signed_url(self, bucket, key, expiration=3600, disposition=None, filename=None):
        if not bucket or not key:
            raise ValueError("Bucket and key are required")

        try:
            params = {'Bucket': bucket, 'Key': key}
            if disposition:
                filename = filename or key.split('/')[-1]
                params['ResponseContentDisposition'] = f'attachment; filename="{filename}"'
            
            signed_url = self.client.generate_presigned_url(
                'get_object',
                Params=params,
                ExpiresIn=expiration
            )
            logger.info(f"Signed URL generated for {key} (expires in {expiration}s)")
            return signed_url
        except Exception as e:
            logger.error(f"Signed URL generation failed for {key}: {str(e)}")
            raise


    def build_user_face_key(self, tenant_schema, user_uuid):
        return f"tenant/{tenant_schema}/users/{user_uuid}/reference.jpg"

    def send_photo_to_queue(self, bucket, key, event_id, tenant_id):
        try:
            sqs.send_message(
                QueueUrl=settings.PHOTO_INDEX_QUEUE_URL,
                MessageBody=json.dumps({
                    "bucket": bucket,
                    "key": key,
                    "event_id": event_id,
                    "tenant_id": tenant_id
                })
            )

        except Exception as e:
            logger.error(f"SQS send failed for {key}: {str(e)}")
            # IMPORTANT: don't break upload flow if queue fails

# ======================================================
# REKOGNITION SERVICE
# ======================================================
class RekognitionService:
    """
    Phase-3 usage:
    - Create collection per tenant
    - Index faces from event photos
    - Search user faces

    NOTE: No changes needed here for image optimization.
    Rekognition always uses the original S3 key (private is fine, as AWS services can access).
    """

    def __init__(self):
        self.client = boto3.client(
            "rekognition",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )

    def get_collection_id(self, tenant_schema):
        return f"demo1_event_2"

    def create_collection_if_not_exists(self, collection_id):
        try:
            self.client.create_collection(CollectionId=collection_id)
            logger.info(f"Rekognition collection created: {collection_id}")
        except self.client.exceptions.ResourceAlreadyExistsException:
            pass

    # --------------------------------------------------
    # 🔥 UPDATED: INDEX FACES (SAFE + ACCURATE)
    # --------------------------------------------------
    def index_faces(
        self,
        bucket,
        s3_key,
        collection_id,
        max_faces=10,
        external_image_id=None  # ← ADD THIS
    ):
        """
        Index faces from an S3 image.
 
        Improvements:
        - MaxFaces increased (avoid missing background faces)
        - QualityFilter=LOW (event photos are messy)
        - ExternalImageId for deduplication + tracking source photo
        - Defensive logging
        """
 
        if not bucket or not s3_key or not collection_id:
            raise ValueError("bucket, s3_key and collection_id are required")
 
        try:
            params = {
                "CollectionId": collection_id,
                "Image": {
                    "S3Object": {
                        "Bucket": bucket,
                        "Name": s3_key,
                    }
                },
                "MaxFaces": max_faces,
                "QualityFilter": "LOW",
                "DetectionAttributes": ["DEFAULT"]  # ← Better: get age, gender, emotions if needed later
            }
 
            # Only add ExternalImageId if provided
            if external_image_id is not None:
                params["ExternalImageId"] = str(external_image_id)  # Rekognition expects string
 
            response = self.client.index_faces(**params)
 
            faces_indexed = len(response.get("FaceRecords", []))
            unindexed = response.get("UnindexedFaces", [])
 
            logger.info(
                f"[REKOGNITION][INDEX] {s3_key} → "
                f"faces_indexed={faces_indexed} unindexed={len(unindexed)} "
                f"external_id={external_image_id}"
            )
 
            return response
 
        except self.client.exceptions.InvalidImageFormatException:
            logger.error(f"Invalid image format: {s3_key}")
            raise
        except self.client.exceptions.ImageTooLargeException:
            logger.error(f"Image too large: {s3_key}")
            raise
        except self.client.exceptions.InvalidParameterException as e:
            logger.error(f"Invalid parameter for {s3_key}: {str(e)} (check ExternalImageId format?)")
            raise
        except Exception as e:
            logger.error(f"index_faces failed for {s3_key}: {str(e)}")
            raise
    
    # --------------------------------------------------
    # 🔥 UPDATED: SEARCH FACES (TUNED FOR EVENTS)
    # --------------------------------------------------
    def search_faces_by_image(
        self,
        bucket,
        s3_key,
        collection_id,
        threshold=70
    ):
        """
        Search faces using a reference image.

        Improvements:
        - Threshold lowered (real-world events need it)
        """

        if not bucket or not s3_key or not collection_id:
            raise ValueError("bucket, s3_key and collection_id are required")

        try:
            response = self.client.search_faces_by_image(
                CollectionId=collection_id,
                Image={
                    "S3Object": {
                        "Bucket": bucket,
                        "Name": s3_key,
                    }
                },
                FaceMatchThreshold=threshold,
                MaxFaces=20
            )

            matches = len(response.get("FaceMatches", []))
            logger.info(
                f"[REKOGNITION][SEARCH] {s3_key} → matches={matches}"
            )

            return response

        except Exception as e:
            logger.error(f"search_faces_by_image failed for {s3_key}: {str(e)}")
            raise

    def index_user_face(self, bucket, s3_key, collection_id, external_id=None):
        """
        Index a SINGLE user reference face.
        Returns Rekognition FaceId.
        """

        response = self.client.index_faces(
            CollectionId=collection_id,
            Image={
                "S3Object": {
                    "Bucket": bucket,
                    "Name": s3_key
                }
            },
            MaxFaces=1,                 # 🔥 ONLY ONE FACE
            QualityFilter="LOW",
            ExternalImageId=external_id,
            DetectionAttributes=[]
        )

        records = response.get("FaceRecords", [])
        if not records:
            return None

        return records[0]["Face"]["FaceId"]

    def search_faces_by_face_id(
        self,
        collection_id,
        face_id,
        threshold=60,
        max_faces=100
    ):
        """
        Strong face-to-face search using FaceId.
        Much more reliable than image search.
        """
        response = self.client.search_faces(
            CollectionId=collection_id,
            FaceId=face_id,
            FaceMatchThreshold=threshold,
            MaxFaces=max_faces
        )
        return response

    def compare_faces_s3(
        self,
        source_bucket,
        source_key,
        target_bucket,
        target_key,
        threshold=85
    ):
        """
        Image-to-image face comparison using S3 objects.
        Used as a fallback when collection search misses faces.
        """
        response = self.client.compare_faces(
            SourceImage={
                "S3Object": {
                    "Bucket": source_bucket,
                    "Name": source_key
                }
            },
            TargetImage={
                "S3Object": {
                    "Bucket": target_bucket,
                    "Name": target_key
                }
            },
            SimilarityThreshold=threshold
        )
        return response