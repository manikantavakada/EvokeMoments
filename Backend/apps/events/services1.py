# apps/public/services.py

import logging
from django.contrib.auth import authenticate, login
from rest_framework import status
from rest_framework.response import Response
from apps.utility.utility import *
from .models import *
from .serializers import *
from django.conf import settings
from apps.tenants.models import Tenant
from django_tenants.utils import schema_context
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from django.contrib.auth import authenticate
from openpyxl import Workbook
from django.http import HttpResponse
from django.utils.timezone import localtime
from django.http import HttpResponse
from uuid import UUID
import mimetypes
from django.http import FileResponse, JsonResponse, Http404
from contextlib import nullcontext
from django.db import transaction
from apps.photo_analysis.views import S3Service, RekognitionService
from datetime import datetime
from django.utils import timezone
import os
from django.db.models import Count
from django.core.cache import cache
import re
import base64
from botocore.exceptions import ClientError
from django.utils.text import slugify
from django.shortcuts import get_object_or_404
import boto3
from apps.tenants.models import TenantSubscription
from django.db.models import Sum
from concurrent.futures import ThreadPoolExecutor, as_completed

s3_client = boto3.client('s3')

logger = logging.getLogger(__name__)

def get_tenant_from_subdomain(request):
    """Extracts tenant name from the subdomain (e.g., apdti from apdti.localhost:8000)."""
    host = request.get_host().split(":")[0]  # Remove port number if present
    tenant = host.split(".")[0]  # Extract first part before the dot
    return tenant

class EventsServices(object):

    def __init__(self):
        self.log = logging.getLogger(__name__)

    def events_tabledata(self, request):
        """
        Read-optimized events table API.

        - NO photo payloads
        - NO signed URLs
        - DB-only work
        - Extremely fast
        """

        try:
            tenant = request.query_params.get("tenant")

            with (schema_context(tenant) if tenant else nullcontext()):

                # --------------------------------------------------
                # DATATABLE PARAMS
                # --------------------------------------------------
                draw = int(request.data.get("draw", 1))
                start = int(request.data.get("start", 0))
                length = int(request.data.get("length", 10))

                ordering_idx = int(request.data.get("order[0][column]", 0))
                ordering_col = request.data.get(
                    f"columns[{ordering_idx}][data]",
                    "evnt_id"
                )
                ordering_dir = request.data.get("order[0][dir]", "asc")

                # --------------------------------------------------
                # FILTERS
                # --------------------------------------------------
                ser_evnt_name = request.data.get("columns[1][search][value]")
                ser_start_date = request.data.get("columns[2][search][value]")
                ser_end_date = request.data.get("columns[3][search][value]")
                ser_status = request.data.get("columns[4][search][value]")

                # --------------------------------------------------
                # BASE QUERYSET
                # --------------------------------------------------
                queryset = (
                    Events.objects
                    .annotate(photo_count=Count("photos"))
                    .all()
                )

                if ser_evnt_name:
                    queryset = queryset.filter(evnt_name__icontains=ser_evnt_name)

                if ser_start_date:
                    start_date = datetime.strptime(ser_start_date, "%d-%m-%Y").date()
                    queryset = queryset.filter(evnt_start__date__gte=start_date)

                if ser_end_date:
                    end_date = datetime.strptime(ser_end_date, "%d-%m-%Y").date()
                    queryset = queryset.filter(evnt_end__date__lte=end_date)

                if ser_status:
                    queryset = queryset.filter(evnt_status__iexact=ser_status)

                records_filtered = queryset.count()
                records_total = Events.objects.count()

                # --------------------------------------------------
                # ORDERING
                # --------------------------------------------------
                if ordering_dir == "desc":
                    ordering_col = f"-{ordering_col}"

                queryset = queryset.order_by(ordering_col)

                # --------------------------------------------------
                # PAGINATION
                # --------------------------------------------------
                queryset = queryset[start:start + length]

                # --------------------------------------------------
                # SERIALIZE MANUALLY (FAST)
                # --------------------------------------------------
                data = []
                for event in queryset:
                    data.append({
                        "evnt_id": event.evnt_id,
                        "evnt_name": event.evnt_name,
                        "evnt_ref_id": event.evnt_ref_id,
                        "evnt_desc": event.evnt_desc,
                        "evnt_start": event.evnt_start,
                        "evnt_end": event.evnt_end,
                        "evnt_status": event.evnt_status,
                        "evnt_banner": event.evnt_banner,
                        "photo_count": event.photo_count,
                        "evnt_created": event.evnt_created,
                        "photo_access_enabled": event.photo_access_enabled,
                        "photo_access_start": event.photo_access_start,
                        "photo_access_end": event.photo_access_end,
                    })

                return Response(
                    {
                        "draw": draw,
                        "recordsTotal": records_total,
                        "recordsFiltered": records_filtered,
                        "data": data,
                    },
                    status=status.HTTP_200_OK
                )

        except Exception as e:
            logger.error(f"events_tabledata failed: {e}", exc_info=True)
            return Response(
                {"status": "error", "message": "Unable to fetch events"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        


    @transaction.atomic
    def add_event(self, request):
        """
        Production-grade add_event
        - Banner → LOCAL STORAGE (sync)
        - File validation (size + format) added
        """

        try:
            # --------------------------------------------------
            # PAYLOAD & FILES
            # --------------------------------------------------
            payload = request.data.dict()

            # --------------------------------------------------
            # TENANT RESOLUTION
            # --------------------------------------------------
            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")

            if not tenant:
                return Response(
                    {"status": "error", "message": "Tenant not identified"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # --------------------------------------------------
            # CHECK SUBSCRIPTION LIMITS (IN PUBLIC SCHEMA)
            # --------------------------------------------------
            with schema_context('public'):
                tenant_obj = Tenant.objects.get(schema_name=tenant)
                active_sub = TenantSubscription.objects.filter(
                    tenant=tenant_obj,
                    status="ACTIVE",
                    start_date__lte=timezone.now(),
                    end_date__gte=timezone.now()
                ).order_by('-start_date').first()

            if not active_sub:
                return Response(
                    {"status": "error", "message": "No active subscription found"},
                    status=status.HTTP_403_FORBIDDEN
                )

            snapshot = active_sub.snapshot
            max_events = snapshot.max_events

            if max_events is not None:
                with schema_context(tenant):
                    current_events = Events.objects.count()
                if current_events >= max_events:
                    return Response(
                        {"status": "error", "message": "Event limit exceeded. Please upgrade to get extra events."},
                        status=status.HTTP_403_FORBIDDEN
                    )

            # --------------------------------------------------
            # PARSE EVENT DATES
            # --------------------------------------------------
            evnt_start = None
            evnt_end = None

            if payload.get("evnt_start"):
                naive_start = datetime.strptime(payload["evnt_start"], "%d-%m-%Y")
                evnt_start = timezone.make_aware(naive_start)

            if payload.get("evnt_end"):
                naive_end = datetime.strptime(payload["evnt_end"], "%d-%m-%Y")
                evnt_end = timezone.make_aware(
                    naive_end.replace(hour=23, minute=59, second=59)
                )

            # --------------------------------------------------
            # HANDLE BANNER (LOCAL STORAGE)
            # --------------------------------------------------
            uploaded_banner = request.FILES.get("evnt_banner")
            banner_path = None

            if uploaded_banner:
                if not uploaded_banner.name:
                    transaction.set_rollback(True)
                    return Response(
                        {"status": "error", "message": "Please add a valid banner image."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # ✅ FILE VALIDATION (Fast checks before saving)
                max_file_size = 5 * 1024 * 1024  # 5MB
                allowed_formats = ['image/jpeg', 'image/png', 'image/gif', 'image/webp', 'image/svg+xml']

                if uploaded_banner.size > max_file_size:
                    transaction.set_rollback(True)
                    return Response(
                        {"status": "error", "message": "File size must be under 5MB"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                if uploaded_banner.content_type not in allowed_formats:
                    transaction.set_rollback(True)
                    return Response(
                        {"status": "error", "message": "Only JPG, PNG, GIF, WebP, SVG formats allowed"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                image_filename = Utility().generateSecureFileNameAndSave(
                    tenant,
                    uploaded_banner
                )
                banner_path = f"/media/{tenant}/{image_filename}"

            # --------------------------------------------------
            # CREATE EVENT (ATOMIC)
            # --------------------------------------------------
            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                event = Events.objects.create(
                    evnt_name=payload.get("evnt_name"),
                    evnt_ref_id=payload.get("evnt_ref_id") or None,
                    evnt_desc=payload.get("evnt_desc"),
                    evnt_start=evnt_start,
                    evnt_end=evnt_end,
                    evnt_status=payload.get("evnt_status", "UP"),
                    evnt_banner=banner_path,  # ✅ CORRECT
                )

            logger.info(f"Event created successfully: {event.evnt_id}")

        except Exception as e:
            logger.error(f"Event creation failed: {e}", exc_info=True)
            transaction.set_rollback(True)
            return Response(
                {"status": "error", "message": "Event creation failed", "dev":str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        # --------------------------------------------------
        # FINAL RESPONSE
        # --------------------------------------------------
        return Response(
            {
                "status": "success",
                "message": "Event created successfully",
                "evnt_id": event.evnt_id,
            },
            status=status.HTTP_201_CREATED
        )





    @transaction.atomic
    def events_excel_download(self, request):
        try:
            tenant_param = request.query_params.get("tenant")
            tenant = tenant_param or get_tenant_from_subdomain(request)

            with (schema_context(tenant) if tenant else nullcontext()):

                queryset = Events.objects.all()

                # ------------------------------
                # APPLY FILTERS (same as table)
                # ------------------------------
                evnt_name = request.query_params.get("evnt_name")
                start_date = request.query_params.get("start_date")
                end_date = request.query_params.get("end_date")
                status = request.query_params.get("status")

                if evnt_name:
                    queryset = queryset.filter(evnt_name__icontains=evnt_name)

                if start_date:
                    start = datetime.strptime(start_date, "%d-%m-%Y").date()
                    queryset = queryset.filter(evnt_start__date__gte=start)

                if end_date:
                    end = datetime.strptime(end_date, "%d-%m-%Y").date()
                    queryset = queryset.filter(evnt_end__date__lte=end)

                if status:
                    queryset = queryset.filter(evnt_status__iexact=status)

                queryset = queryset.order_by("-evnt_id")

                # ------------------------------
                # CREATE EXCEL
                # ------------------------------
                wb = Workbook()
                ws = wb.active
                ws.title = "Events"

                headers = [
                    "Event ID",
                    "Event Name",
                    "Reference ID",
                    "Description",
                    "Start Date",
                    "End Date",
                    "Status",
                    "Photos Count",
                ]
                ws.append(headers)

                for ev in queryset:
                    ws.append([
                        ev.evnt_id,
                        ev.evnt_name,
                        ev.evnt_ref_id or "",
                        ev.evnt_desc or "",
                        ev.evnt_start.strftime("%d-%m-%Y") if ev.evnt_start else "",
                        ev.evnt_end.strftime("%d-%m-%Y") if ev.evnt_end else "",
                        ev.evnt_status,
                        Photos.objects.filter(phot_evnt_id=ev).count(),
                    ])

                response = HttpResponse(
                    content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
                file_name = f"events_export_{localtime().strftime('%Y%m%d_%H%M%S')}.xlsx"
                response["Content-Disposition"] = f'attachment; filename="{file_name}"'

                wb.save(response)
                return response

        except Exception as err:
            transaction.set_rollback(True)
            return Response(
                {
                    "status": "error",
                    "message": "Unable to generate Excel",
                    "devMsg": str(err),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )



    def update_event(self, request):
        """
        Production-grade update_event
        - Metadata update (optional)
        - Banner update → LOCAL STORAGE
        - File validation (size + format) added
        """

        try:
            payload = request.data

            # --------------------------------------------------
            # TENANT
            # --------------------------------------------------
            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")

            if not tenant:
                logger.warning("Tenant not identified")
                return Response(
                    {"status": "error", "message": "Tenant not identified"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # --------------------------------------------------
            # EVENT ID
            # --------------------------------------------------
            evnt_id = payload.get("evnt_id")
            if not evnt_id:
                logger.warning("Event ID missing in update_event")
                return Response(
                    {"status": "error", "message": "Event ID required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # ==================================================
            # FETCH EVENT
            # ==================================================
            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                event = Events.objects.get(evnt_id=evnt_id)

            logger.info(f"Updating event {event.evnt_id}")

            # ==================================================
            # METADATA + BANNER UPDATE
            # ==================================================
            with transaction.atomic():
                with (schema_context(tenant_param) if tenant_param else nullcontext()):

                    if payload.get("evnt_name"):
                        event.evnt_name = payload.get("evnt_name")

                    event.evnt_ref_id = payload.get("evnt_ref_id") or None

                    if "evnt_desc" in payload:
                        event.evnt_desc = payload.get("evnt_desc") or None

                    if "evnt_status" in payload:
                        event.evnt_status = payload.get("evnt_status")

                    if payload.get("evnt_start"):
                        naive_start = datetime.strptime(payload["evnt_start"], "%d-%m-%Y")
                        event.evnt_start = timezone.make_aware(naive_start)

                    if payload.get("evnt_end"):
                        naive_end = datetime.strptime(payload["evnt_end"], "%d-%m-%Y")
                        event.evnt_end = timezone.make_aware(naive_end)

                    # ==================================================
                    # PHOTO ACCESS SETTINGS
                    # ==================================================

                    if "photo_access_enabled" in payload:

                        enabled = payload.get("photo_access_enabled") in ["1", "true", "True", True]

                        # Toggle access
                        event.photo_access_enabled = enabled

                        if enabled:
                            # set enabled timestamp ONLY first time or when re-enabled
                            if not event.photo_access_enabled_at:
                                event.photo_access_enabled_at = timezone.now()
                        else:
                            # clear everything when disabled
                            event.photo_access_enabled_at = None
                            event.photo_access_start = None
                            event.photo_access_end = None


                    # -----------------------------
                    # ACCESS WINDOW START
                    # -----------------------------
                    if payload.get("photo_access_start"):
                        naive_start = datetime.strptime(
                            payload["photo_access_start"],
                            "%d-%m-%Y"   # adjust format if needed
                        )
                        event.photo_access_start = timezone.make_aware(naive_start)


                    # -----------------------------
                    # ACCESS WINDOW END
                    # -----------------------------
                    if payload.get("photo_access_end"):
                        naive_end = datetime.strptime(
                            payload["photo_access_end"],
                            "%d-%m-%Y"
                        )
                        event.photo_access_end = timezone.make_aware(naive_end)

                    # ==================================================
                    # ✅ VALIDATION (PUT IT HERE)
                    # ==================================================

                    if event.photo_access_start and event.photo_access_end:
                        if event.photo_access_start >= event.photo_access_end:
                            transaction.set_rollback(True)
                            return Response(
                                {
                                    "status": "error",
                                    "message": "Photo access end must be after start"
                                },
                                status=status.HTTP_400_BAD_REQUEST
                            )


                    # ----------------------------
                    # BANNER UPDATE (LOCAL STORAGE)
                    # ----------------------------
                    uploaded_banner = request.FILES.get("evnt_banner")
                    if uploaded_banner:
                        if not uploaded_banner.name:
                            transaction.set_rollback(True)
                            return Response(
                                {"status": "error", "message": "Invalid banner image"},
                                status=status.HTTP_400_BAD_REQUEST
                            )

                        # ✅ FILE VALIDATION (Fast checks before saving)
                        max_file_size = 5 * 1024 * 1024  # 5MB
                        allowed_formats = ['image/jpeg', 'image/png', 'image/gif', 'image/webp', 'image/svg+xml']

                        if uploaded_banner.size > max_file_size:
                            transaction.set_rollback(True)
                            return Response(
                                {"status": "error", "message": "File size must be under 5MB"},
                                status=status.HTTP_400_BAD_REQUEST
                            )

                        if uploaded_banner.content_type not in allowed_formats:
                            transaction.set_rollback(True)
                            return Response(
                                {"status": "error", "message": "Only JPG, PNG, GIF, WebP, SVG formats allowed"},
                                status=status.HTTP_400_BAD_REQUEST
                            )

                        # 🔥 DELETE OLD BANNER (CLEANUP)
                        if event.evnt_banner:
                            old_path = os.path.join(
                                settings.BASE_DIR,
                                event.evnt_banner.lstrip("/")
                            )
                            try:
                                if os.path.exists(old_path):
                                    os.remove(old_path)
                            except Exception as e:
                                logger.warning(
                                    f"Failed to delete old banner {old_path}: {str(e)}"
                                )

                        # SAVE NEW BANNER
                        image_filename = Utility().generateSecureFileNameAndSave(
                            tenant,
                            uploaded_banner
                        )
                        event.evnt_banner = f"/media/{tenant}/{image_filename}"

                    event.save()

            logger.info(f"Metadata updated for event {event.evnt_id}")

        except Events.DoesNotExist:
            logger.warning(f"Event not found: {evnt_id}")
            return Response(
                {"status": "error", "message": "Event not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception as e:
            logger.error("Metadata update failed", exc_info=True)
            return Response(
                {"status": "error", "message": "Failed to update event"},
                status=status.HTTP_400_BAD_REQUEST
            )

        logger.info(f"Event update completed: {event.evnt_id}")

        return Response(
            {
                "status": "success",
                "message": "Event updated successfully",
                "updated_event_id": evnt_id,
            },
            status=status.HTTP_200_OK
        )



    def get_event_photos(self, request):
        """
        FAST photo fetch API
        - DB → Photos
        - Generate signed URLs
        - Called only when gallery is opened
        """

        try:
            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")
            evnt_id = request.query_params.get("evnt_id")

            if not tenant or not evnt_id:
                return Response(
                    {"status": "error", "message": "Tenant and event ID required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            s3_service = S3Service()

            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                photos = (
                    Photos.objects
                    .filter(phot_evnt_id=evnt_id)
                    .only(
                        "phot_id",
                        "phot_s3_key",
                        "phot_orig_filename"
                    )
                    .order_by("phot_uploaded_at")
                )

            data = []
            for photo in photos:
                data.append({
                    "phot_id": str(photo.phot_id),
                    "image_url": s3_service.generate_signed_url(
                        key=photo.phot_s3_key,
                        expires_in=86400  # 24h (cache-friendly)
                    ),
                    "filename": photo.phot_orig_filename,
                })

            return Response(
                {
                    "status": "success",
                    "event_id": evnt_id,
                    "photos": data,
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            logger.error(f"get_event_photos failed: {e}", exc_info=True)
            return Response(
                {"status": "error", "message": "Unable to fetch photos"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def add_user_with_face(self, request):
        try:
            id = request.data.get('id')
            face_file = request.FILES.get("face_photo")

            if not face_file:
                return Response({"status": "error", "message": "face_photo is required"}, status=400)

            user = EventUser.objects.filter(id = id).first()
            
            if not user:
                return Response(
                    {"status": "error", "message": "User not found"},
                    status=status.HTTP_404_NOT_FOUND
                )
                
            
            file_bytes = face_file.read()
            if not file_bytes:
                return Response({"status": "error", "message": "Empty image"}, status=400)

            tenant_name = get_tenant_from_subdomain(request)

            s3_service = S3Service()
            
            s3_key = s3_service.build_user_face_key(
                tenant_schema=tenant_name,
                user_uuid=str(user.id)
            )

            s3_service.upload_file(
                file_bytes=file_bytes,
                bucket=settings.AWS_S3_BUCKET_NAME,
                key=s3_key,
                content_type=face_file.content_type
            )

            user.user_ref_photo_s3_key = s3_key

            rekog = RekognitionService()

            collection_id = rekog.get_collection_id(tenant_name)
            rekog.create_collection_if_not_exists(collection_id)

            # 🔥 Index user face ONCE
            face_id = rekog.index_user_face(
                bucket=settings.AWS_S3_BUCKET_NAME,
                s3_key=s3_key,
                collection_id="demo1_event_3",
                external_id=f"user_{user.id}"
            )

            if face_id:
                user.user_reko_face_id = face_id

            user.user_consent_given_at = timezone.now()

            # ================================
            # 2. NEW: Save SAME image locally for profile display (user_img)
            # ================================
            # Reset file pointer so we can read again if needed (but we already have file_bytes)
            face_file.seek(0)  # Important: reset pointer in case Django needs it later

            # Use your existing Utility to save securely in media folder
            image_filename = Utility().generateSecureFileNameAndSave(tenant_name, face_file)
            local_profile_path = '/media/' + tenant_name + '/' + image_filename

            user.user_img = local_profile_path  # Save local path to new field

            user.save(update_fields=["user_ref_photo_s3_key", "user_consent_given_at", "user_reko_face_id", "user_img"])

            return Response({
                "status": "success",
                "message": "User face uploaded",
                "user_id": user.id,
                "s3_key": s3_key
            }, status=201)

        except Exception as ex:
            return Response({
                "status": "error",
                "message": "Unable to upload user face",
                "devMsg": str(ex)
            }, status=400)
    
    # =============================================================================================
    # CHANGES(PAWAN)
    # =============================================================================================
    def index_event_faces(self, request):
        try:
            
            event_id = request.data.get("event_id")
            
            if not event_id:
                return Response({"status": "error", "message": "event_id required"}, status=400)

            tenant_name = get_tenant_from_subdomain(request)
            rekog = RekognitionService()

            event = Events.objects.get(evnt_id=event_id)

            photos = Photos.objects.filter(
                phot_evnt_id=event,
                phot_status="UPLOADED"
            )

            if not photos.exists():
                return Response({"status": "success", "message": "No photos to index"}, status=200)

            collection_id = rekog.get_collection_id(tenant_name)
            rekog.create_collection_if_not_exists(collection_id)

            indexed_faces = 0

            for photo in photos:
                
                if not photo.phot_s3_bucket or not photo.phot_s3_key:
                    continue

                try:
                    # with transaction.atomic():  # ← Critical: all or nothing
                    response = rekog.index_faces(
                        bucket=photo.phot_s3_bucket,
                        s3_key=photo.phot_s3_key,
                        collection_id=collection_id,
                        max_faces=50,
                        external_image_id=str(photo.phot_id)  # ← Key for deduplication
                    )

                    records = response.get("FaceRecords", [])

                    if not records:
                        # No faces detected → still mark as processed
                        photo.phot_status = "PROCESSED"
                        photo.save(update_fields=["phot_status"])
                        continue

                    face_rows = []
                    for rec in records:
                        face = rec["Face"]
                        bbox = face["BoundingBox"]

                        face_rows.append(Faces(
                            face_phot_id=photo,
                            face_reko_id=face["FaceId"],
                            face_confidence=face["Confidence"],
                            face_bbox_left=bbox["Left"],
                            face_bbox_top=bbox["Top"],
                            face_bbox_width=bbox["Width"],
                            face_bbox_height=bbox["Height"],
                        ))

                    # ← This prevents DB duplicates even if same FaceId comes again
                    Faces.objects.bulk_create(face_rows, ignore_conflicts=True)

                    indexed_faces += len(face_rows)

                    # Only update status if everything succeeded
                    photo.phot_status = "PROCESSED"
                    photo.save(update_fields=["phot_status"])

                except Exception as e:
                    logger.error(f"Failed to index photo {photo.phot_id}: {str(e)}")
                    continue

            return Response({
                "status": "success",
                "message": "Event photos indexed successfully",
                "faces_indexed": indexed_faces
            }, status=200)

        except Exception as ex:
            logger.exception("Face indexing failed completely")
            return Response({
                "status": "error",
                "message": "Face indexing failed",
                "devMsg": str(ex)
            }, status=400) 
   
    @transaction.atomic
    def search_user_faces(self, request):
        try:
            user_email = request.data.get("user_email")
            event_id = request.data.get("event_id")

            offset = int(request.data.get("offset", 0))
            limit = int(request.data.get("limit", 20))

            cache_only = (
                request.data.get("cache_only", False)
                or request.query_params.get("cache_only", False)
            )
            cache_only = cache_only in [True, "true", "1", 1]

            if not user_email or not event_id:
                return Response(
                    {"status": "error", "message": "user_email & event_id required"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user = EventUser.objects.select_related().get(email=user_email)
            if not user.user_consent_given_at:
                return Response(
                    {"status": "error", "message": "User consent required for face search"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            event = Events.objects.get(evnt_id=event_id)

            if not user.user_ref_photo_s3_key and not cache_only:
                return Response(
                    {"status": "error", "message": "User face not uploaded"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            tenant_name = get_tenant_from_subdomain(request)
            s3_service = S3Service()

            # Cache-only mode: Pure DB query, no AI
            if cache_only:
                count_qs = UserFaceMappings.objects.filter(
                    ufmp_user_id=user,
                    ufmp_face_id__face_phot_id__phot_evnt_id=event
                )
                total = count_qs.count()

                fetch_qs = UserFaceMappings.objects.filter(
                    ufmp_user_id=user,
                    ufmp_face_id__face_phot_id__phot_evnt_id=event
                ).select_related('ufmp_face_id__face_phot_id').order_by('-ufmp_confidence')

                mappings = list(fetch_qs[offset:offset + limit + 1])

                has_more = len(mappings) > limit
                mappings = mappings[:limit]

                results = []
                for mapping in mappings:
                    photo = mapping.ufmp_face_id.face_phot_id
                    confidence = mapping.ufmp_confidence
                    source = mapping.ufmp_source

                    bucket_label = (
                        "HIGH" if confidence >= 90 else
                        "MEDIUM" if confidence >= 75 else
                        "LOW"
                    )

                    view_url = s3_service.get_signed_url(
                        bucket=photo.phot_s3_bucket,
                        key=photo.phot_thumbnail_s3_key or photo.phot_s3_key,
                        expiration=86400,
                    )
                    if not view_url:
                        continue

                    download_url = s3_service.get_signed_url(
                        bucket=photo.phot_s3_bucket,
                        key=photo.phot_s3_key,
                        expiration=3600,
                        disposition="attachment",
                        filename=photo.phot_orig_filename or f"event_photo_{photo.phot_id}.jpg",
                    )

                    results.append({
                        "photo_id": str(photo.phot_id),
                        "confidence": round(confidence, 2),
                        "bucket": bucket_label,
                        "source": source,
                        "from_cache": True,
                        "view_url": view_url,
                        "download_url": download_url,
                    })

                return Response({
                    "status": "success",
                    "total": total,
                    "offset": offset,
                    "limit": limit,
                    "has_more": has_more,
                    "next_offset": offset + limit if has_more else None,
                    "cache_mode": True,
                    "message": f"Loaded {total} cached matches" if total > 0 else "No cached matches yet—try full search!",
                    "matches": results
                }, status=status.HTTP_200_OK)

            # Full mode: Hybrid cache + AI
            rekog = RekognitionService()
            collection_id = rekog.get_collection_id(tenant_name)
            rekog.create_collection_if_not_exists(collection_id)

            # Load cached mappings
            existing_mappings = UserFaceMappings.objects.filter(
                ufmp_user_id=user,
                ufmp_face_id__face_phot_id__phot_evnt_id=event,
            ).select_related("ufmp_face_id__face_phot_id").order_by("-ufmp_confidence")

            photo_best = {}
            matched_photo_ids = set()
            cached_count = 0

            for mapping in existing_mappings:
                photo = mapping.ufmp_face_id.face_phot_id
                confidence = mapping.ufmp_confidence

                photo_best[photo.phot_id] = {
                    "photo": photo,
                    "confidence": confidence,
                    "from_cache": True,
                }
                matched_photo_ids.add(photo.phot_id)
                cached_count += 1

            self.log.info(
                f"Loaded {cached_count} cached mappings for user {user.id} in event {event_id}"
            )

            # Index user reference if missing
            if not user.user_reko_face_id:
                face_id = rekog.index_user_face(
                    bucket=settings.AWS_S3_BUCKET_NAME,
                    s3_key=user.user_ref_photo_s3_key,
                    collection_id=collection_id,
                    external_id=str(user.id),
                )

                if not face_id:
                    return Response(
                        {"status": "error", "message": "No face detected in user photo"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                user.user_reko_face_id = face_id
                user.save(update_fields=["user_reko_face_id"])

            # Step 1: Collection search
            response = rekog.search_faces_by_face_id(
                collection_id=collection_id,
                face_id=user.user_reko_face_id,
                threshold=60,
                max_faces=100,
            )

            face_matches = response.get("FaceMatches", [])
            face_map = {m["Face"]["FaceId"]: m["Similarity"] for m in face_matches}

            faces = Faces.objects.filter(
                face_reko_id__in=face_map.keys(),
                face_phot_id__phot_evnt_id=event,
            ).select_related("face_phot_id")

            new_mappings = []
            updates = []

            for face in faces:
                photo = face.face_phot_id
                confidence = face_map.get(face.face_reko_id)

                if confidence is None or confidence < 60:
                    continue

                existing_mapping = UserFaceMappings.objects.filter(
                    ufmp_user_id=user, ufmp_face_id=face
                ).first()

                if existing_mapping:
                    if confidence > existing_mapping.ufmp_confidence:
                        existing_mapping.ufmp_confidence = confidence
                        updates.append(existing_mapping)
                    continue

                current_best_conf = photo_best.get(photo.phot_id, {}).get("confidence", 0)
                if confidence > current_best_conf:
                    photo_best[photo.phot_id] = {
                        "photo": photo,
                        "confidence": confidence,
                        "from_cache": False,
                    }
                    matched_photo_ids.add(photo.phot_id)

                if confidence >= settings.FACE_CONFIDENCE_THRESHOLD:
                    new_mappings.append(
                        UserFaceMappings(
                            ufmp_user_id=user,
                            ufmp_face_id=face,
                            ufmp_source="AUTO_MATCH",
                            ufmp_confidence=confidence,
                        )
                    )

            # Step 2: Fallback compare (20 most recent unmapped photos)
            remaining_qs = Photos.objects.filter(
                phot_evnt_id=event
            ).exclude(
                phot_id__in=matched_photo_ids
            ).order_by("-phot_uploaded_at")[:20]

            for photo in remaining_qs:
                try:
                    compare_resp = rekog.compare_faces_s3(
                        source_bucket=settings.AWS_S3_BUCKET_NAME,
                        source_key=user.user_ref_photo_s3_key,
                        target_bucket=photo.phot_s3_bucket,
                        target_key=photo.phot_s3_key,
                        threshold=70,
                    )

                    matches = compare_resp.get("FaceMatches", [])
                    if not matches:
                        continue

                    best_conf = max(m["Similarity"] for m in matches)
                    if best_conf < 70:
                        continue

                    current_best_conf = photo_best.get(photo.phot_id, {}).get("confidence", 0)
                    if best_conf > current_best_conf:
                        photo_best[photo.phot_id] = {
                            "photo": photo,
                            "confidence": best_conf,
                            "from_cache": False,
                        }

                    if best_conf >= settings.FACE_CONFIDENCE_THRESHOLD:
                        detect_resp = rekog.client.detect_faces(
                            Image={
                                "S3Object": {
                                    "Bucket": photo.phot_s3_bucket,
                                    "Name": photo.phot_s3_key,
                                }
                            },
                            Attributes=[],
                        )

                        detected_faces = detect_resp.get("FaceDetails", [])
                        if detected_faces:
                            best_detected = max(detected_faces, key=lambda f: f.get("Confidence", 0))
                            bbox = best_detected.get("BoundingBox", {})

                            fallback_face, _ = Faces.objects.get_or_create(
                                face_phot_id=photo,
                                face_reko_id=best_detected.get("FaceId", f"fallback_{uuid.uuid4()}"),
                                defaults={
                                    "face_confidence": best_detected.get("Confidence", best_conf),
                                    "face_bbox_left": bbox.get("Left", 0),
                                    "face_bbox_top": bbox.get("Top", 0),
                                    "face_bbox_width": bbox.get("Width", 0),
                                    "face_bbox_height": bbox.get("Height", 0),
                                    "face_detected_at": timezone.now(),
                                },
                            )

                            existing_mapping = UserFaceMappings.objects.filter(
                                ufmp_user_id=user, ufmp_face_id=fallback_face
                            ).first()

                            if not existing_mapping:
                                new_mappings.append(
                                    UserFaceMappings(
                                        ufmp_user_id=user,
                                        ufmp_face_id=fallback_face,
                                        ufmp_source="FALLBACK_COMPARE",
                                        ufmp_confidence=best_conf,
                                    )
                                )

                except Exception as e:
                    self.log.warning(f"Fallback compare failed for photo {photo.phot_id}: {str(e)}")

            # Bulk persist mappings
            if new_mappings:
                UserFaceMappings.objects.bulk_create(new_mappings)
                self.log.info(f"Created {len(new_mappings)} new mappings for user {user.id} in event {event_id}")

            if updates:
                UserFaceMappings.objects.bulk_update(updates, ["ufmp_confidence"])
                self.log.info(f"Updated {len(updates)} mappings for user {user.id} in event {event_id}")

            # Build response
            results = []
            for item in photo_best.values():
                photo = item["photo"]
                confidence = item["confidence"]

                bucket_label = "HIGH" if confidence >= 90 else "MEDIUM" if confidence >= 75 else "LOW"

                view_url = s3_service.get_signed_url(
                    bucket=photo.phot_s3_bucket,
                    key=photo.phot_thumbnail_s3_key or photo.phot_s3_key,
                    expiration=86400,
                )
                if not view_url:
                    continue

                download_url = s3_service.get_signed_url(
                    bucket=photo.phot_s3_bucket,
                    key=photo.phot_s3_key,
                    expiration=3600,
                    disposition="attachment",
                    filename=photo.phot_orig_filename or f"event_photo_{photo.phot_id}.jpg",
                )

                results.append({
                    "photo_id": str(photo.phot_id),
                    "confidence": round(confidence, 2),
                    "bucket": bucket_label,
                    "from_cache": item.get("from_cache", False),
                    "view_url": view_url,
                    "download_url": download_url,
                })

            results.sort(key=lambda x: x["confidence"], reverse=True)
            total = len(results)
            paginated = results[offset:offset + limit]

            return Response({
                "status": "success",
                "total": total,
                "offset": offset,
                "limit": limit,
                "has_more": offset + limit < total,
                "next_offset": offset + limit if offset + limit < total else None,
                "cache_mode": False,
                "matches": paginated,
            }, status=status.HTTP_200_OK)

        except EventUser.DoesNotExist:
            return Response({"status": "error", "message": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        except Events.DoesNotExist:
            return Response({"status": "error", "message": "Event not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as ex:
            self.log.error(f"search_user_faces error for user {user_email}: {str(ex)}")
            return Response({"status": "error", "message": "Face search failed"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def update_user(self, request):
        try:
            user_id = request.data.get("user_id")
            uploaded_file = request.FILES.get("user_photo")
            
            if not user_id:
                return Response(
                    {"status": "error", "message": "user_id is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if not uploaded_file:
                return Response(
                    {"status": "error", "message": "user_photo file is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if uploaded_file.size == 0:
                return Response(
                    {"status": "error", "message": "Empty file uploaded"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            try:
                user = EventUser.objects.get(id=user_id)
            except EventUser.DoesNotExist:
                return Response(
                    {"status": "error", "message": "User not found"},
                    status=status.HTTP_404_NOT_FOUND
                )
                
            tenant_name = request.tenant.schema_name
            
            # REMOVE THE CACHE
            cache_key = (
                            f"search_user_photos_"
                            f"t_{tenant_name}_"
                            f"u_{user.id}_"
                            f"e_8_"                     # if 8 is some fixed event/version/type
                            f"ref_{user.user_ref_photo_s3_key or 'none'}"
                        )
            cache.delete(cache_key)
            
            
            s3_service = S3Service()
            rekog = RekognitionService()

            file_content = uploaded_file.read()
            if not file_content:
                return Response(
                    {"status": "error", "message": "Failed to read file content"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # --- Delete old local image ---
            if user.user_img:
                old_local_path = os.path.join(settings.MEDIA_ROOT, tenant_name, os.path.basename(user.user_img))
                if os.path.exists(old_local_path):
                    try:
                        os.remove(old_local_path)
                    except OSError as e:
                        logger.warning(f"Failed to delete old local image: {e}")

            # --- Save new local image ---
            secure_filename = Utility().generateSecureFileNameAndSave(tenant_name, uploaded_file)
            new_local_path = f"/media/{tenant_name}/{secure_filename}"
            
            # --- Delete old S3 reference photo ---
            if user.user_ref_photo_s3_key:
                try:
                    s3_service.delete_file(key=user.user_ref_photo_s3_key)
                except Exception as e:
                    logger.warning(f"Failed to delete old S3 reference: {e}")

            # --- Upload to S3 as face reference ---
            s3_key = s3_service.build_user_face_key(
                tenant_schema=tenant_name,
                user_uuid=str(user.id)
            )
            s3_service.upload_file(
                file_bytes=file_content,
                bucket=settings.AWS_S3_BUCKET_NAME,
                key=s3_key,
                content_type=uploaded_file.content_type or "image/jpeg"
            )

            # --- Re-index face in Rekognition ---
            collection_id = rekog.get_collection_id(tenant_name)
            rekog.create_collection_if_not_exists(collection_id)

            new_face_id = rekog.index_user_face(
                bucket=settings.AWS_S3_BUCKET_NAME,
                s3_key=s3_key,
                collection_id=collection_id,
                external_id=f"user_{user.id}"
            )

            face_updated = False
            if new_face_id:
                user.user_reko_face_id = new_face_id
                face_updated = True
            else:
                logger.warning(f"No face detected in uploaded photo for user {user.id}")

            # Update consent timestamp
            user.user_consent_given_at = timezone.now()

            # Save only photo-related fields
            user.user_img = new_local_path
            user.user_ref_photo_s3_key = s3_key
            
            user.save(update_fields=[
                "user_img",
                "user_ref_photo_s3_key",
                "user_reko_face_id",
                "user_consent_given_at"
            ])

            return Response({
                "status": "success",
                "message": "Profile photo uploaded and face re-indexed successfully",
                "user_id": user.id,
                "profile_image": new_local_path,
                "face_updated": face_updated
            }, status=status.HTTP_200_OK)

        except Exception as ex:
            logger.error(f"Photo upload failed for user_id {user_id}: {str(ex)}", exc_info=True)
            return Response({
                "status": "error",
                "message": "Photo upload failed",
                "devMsg": str(ex) if settings.DEBUG else "Internal server error"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def profile_user(self, request):
        try:
            # Get user_id from query params
            user_id = request.query_params.get('user_id')
            if not user_id:
                return Response(
                    {
                        'success': False,
                        'message': 'user_id is required'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get tenant for schema context
            tenant_param = request.query_params.get('tenant')  # if passed explicitly
            tenant_name = get_tenant_from_subdomain(request)    # your existing helper

            # Fetch user in correct tenant schema
            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                try:
                    user = EventUser.objects.get(id=user_id)
                except EventUser.DoesNotExist:
                    return Response(
                        {
                            'success': False,
                            'message': 'User not found'
                        },
                        status=status.HTTP_404_NOT_FOUND
                    )

            # Serialize user data (includes user_img - your local profile photo)
            serializer = UsersSerializer(user)

            # Optional: Add full URL for profile photo (recommended)
            profile_data = serializer.data
            if profile_data.get('user_img'):
                profile_data['profile_photo_url'] = request.build_absolute_uri(profile_data['user_img'])
            else:
                profile_data['profile_photo_url'] = None

            return Response(
                {
                    'success': True,
                    'message': 'User profile fetched successfully',
                    'data': profile_data
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            self.logger.error(f"Error fetching user profile: {str(e)}", exc_info=True)
            return Response(
                {
                    'success': False,
                    'message': 'Failed to fetch user profile'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def get_all_events(self):
        try:
            event_types = Events.objects.all()
            serializer = EventsSerializer(event_types, many=True)
            return Response({'status': 'success', 'data': serializer.data}, status=status.HTTP_200_OK)
        except Exception as err:
            return Response({'status': 'error', 'message': 'Error in fetching all events', 'devMsg': str(err)}, status=status.HTTP_400_BAD_REQUEST)

    def get_event_categories(self, request):
        try:
            evnt_id = request.query_params.get("evnt_id")
            
            if not evnt_id:
                return Response(
                    {"status": "error", "message": "Event ID is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")
            
            if not tenant:
                return Response(
                    {"status": "error", "message": "Tenant not identified"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                event = Events.objects.get(evnt_id=evnt_id)
                
                categories = Photo_Categories.objects.all().values('pcat_id', 'pcat_name')
                
                return Response(
                    {
                        "status": "success",
                        "categories": list(categories)
                    },
                    status=status.HTTP_200_OK
                )
        
        except Events.DoesNotExist:
            return Response(
                {"status": "error", "message": "Event not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        except Exception:
            logger.error("Get categories API failed", exc_info=True)
            return Response(
                {"status": "error", "message": "Unable to fetch categories"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        

    def presign_event_photos(self, request):
        try:
            self.PRESIGN_EXPIRY = 600
            self.s3 = S3Service()
            
            payload = request.data or {}
            evnt_id = payload.get("evnt_id")
            files = payload.get("files", [])
            category_name = payload.get("category_name", "") or ""
            is_common = payload.get("is_common", False)
            ecom_category = payload.get("ecom_category")

            # Validation
            if not evnt_id or not isinstance(files, list) or not files:
                return Response({"status": "error", "message": "Event ID and files list are required"}, status=400)
            
            max_files = int(getattr(settings, "MAX_PHOTOS_PER_REQUEST", 20))
            if len(files) > max_files:
                return Response({"status": "error", "message": f"Maximum {max_files} photos allowed"}, status=400)

            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")
            if not tenant:
                return Response({"status": "error", "message": "Tenant not identified"}, status=400)

            # --------------------------------------------------
            # CHECK SUBSCRIPTION LIMITS (IN PUBLIC SCHEMA)
            # --------------------------------------------------
            with schema_context('public'):
                tenant_obj = Tenant.objects.get(schema_name=tenant)
                active_sub = TenantSubscription.objects.filter(
                    tenant=tenant_obj,
                    status="ACTIVE",
                    start_date__lte=timezone.now(),
                    end_date__gte=timezone.now()
                ).order_by('-start_date').first()

            if not active_sub:
                return Response(
                    {"status": "error", "message": "No active subscription found"},
                    status=status.HTTP_403_FORBIDDEN
                )

            snapshot = active_sub.snapshot
            max_photos = snapshot.max_photos
            max_storage_gb = snapshot.max_storage_gb

            # --------------------------------------------------
            # VALIDATE BATCH FILES + CALCULATE TOTALS
            # --------------------------------------------------
            batch_photo_count = 0
            batch_storage_bytes = 0

            for file in files:
                filename = file.get("filename", "").strip()
                if not filename: 
                    continue

                content_type = file.get("content_type") or mimetypes.guess_type(filename)[0] or "image/jpeg"
                if not content_type.startswith("image/"): 
                    continue

                # Add size (from frontend)
                size = file.get("size", 0)
                if not isinstance(size, (int, float)) or size <= 0:
                    continue  # Skip invalid sizes

                batch_photo_count += 1
                batch_storage_bytes += size

            if batch_photo_count == 0:
                return Response({"status": "error", "message": "No valid images in batch"}, status=400)

            # --------------------------------------------------
            # GET TENANT-WIDE TOTALS (FAST AGGREGATE)
            # --------------------------------------------------
            with schema_context(tenant):
                totals = Events.objects.aggregate(
                    current_photo_count=Sum('evnt_photo_count'),
                    current_storage_gb=Sum('evnt_storage_used_gb')
                )
                current_photo_count = totals['current_photo_count'] or 0
                current_storage_gb = totals['current_storage_gb'] or Decimal('0.00')

            # --------------------------------------------------
            # CHECK LIMITS (SIMPLE MATH)
            # --------------------------------------------------
            if max_photos is not None:
                projected_photos = current_photo_count + batch_photo_count
                if projected_photos > max_photos:
                    return Response(
                        {"status": "error", "message": "Photo limit exceeded. Please upgrade to get extra photos."},
                        status=status.HTTP_403_FORBIDDEN
                    )

            if max_storage_gb is not None:
                batch_gb = Decimal(batch_storage_bytes) / (1024 ** 3)
                projected_gb = current_storage_gb + batch_gb
                if projected_gb > max_storage_gb:
                    return Response(
                        {"status": "error", "message": "Storage limit exceeded. Please upgrade to get extra storage."},
                        status=status.HTTP_403_FORBIDDEN
                    )

            uploads = []
            photo_objects = []
            common_photo_list = []

            # One transaction for DB writes
            with transaction.atomic():
                with (schema_context(tenant_param) if tenant_param else nullcontext()):
                    event = Events.objects.get(evnt_id=evnt_id)
                    
                    category_obj = None
                    if category_name:
                        try:
                            category_obj = Photo_Categories.objects.get(pcat_name=category_name)
                        except Photo_Categories.DoesNotExist:
                            logger.warning(f"Category not found: {category_name}")

                    # Process files
                    for file in files:
                        filename = file.get("filename", "").strip()
                        if not filename: 
                            continue

                        content_type = file.get("content_type") or mimetypes.guess_type(filename)[0] or "image/jpeg"
                        if not content_type.startswith("image/"): 
                            continue

                        safe_filename = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)

                        # Build S3 key
                        s3_key = self.s3.build_event_photo_key(
                            tenant_schema=tenant,
                            event_id=event.evnt_id,
                            original_filename=safe_filename
                        )

                        # Generate presigned URL (super fast, no image processing)
                        original_presign_url = self.s3.client.generate_presigned_url(
                            "put_object",
                            Params={
                                "Bucket": settings.AWS_S3_BUCKET_NAME,
                                "Key": s3_key,
                                "ContentType": content_type,
                            },
                            ExpiresIn=self.PRESIGN_EXPIRY
                        )

                        # Create photo record (no thumbnail yet)
                        photo = Photos(
                            phot_evnt_id=event,
                            phot_s3_bucket=settings.AWS_S3_BUCKET_NAME,
                            phot_s3_key=s3_key,
                            phot_orig_filename=safe_filename,
                            phot_thumbnail_s3_key=None,
                            phot_category=category_obj,
                            phot_status="CREATED"
                        )
                        photo_objects.append(photo)

                        uploads.append({
                            "photo_id": None,
                            "role": "original",
                            "upload_url": original_presign_url
                        })

                        if is_common:
                            common_photo_list.append({
                                "photo_obj": photo,
                                "category": ecom_category
                            })

                    # Bulk create photos
                    if photo_objects:
                        Photos.objects.bulk_create(photo_objects, batch_size=100)

                        # Populate photo_ids in response
                        for idx, photo in enumerate(photo_objects):
                            uploads[idx]["photo_id"] = str(photo.phot_id)

                        # Create common photos if needed
                        if common_photo_list:
                            common_objs = [
                                EventCommonPhotos(
                                    ecom_evnt_id=event,
                                    ecom_phot_id=item["photo_obj"],
                                    ecom_category=item["category"],
                                    ecom_rank=0
                                )
                                for item in common_photo_list
                            ]
                            EventCommonPhotos.objects.bulk_create(common_objs, batch_size=100)

                        # Queue indexing tasks (SQS - unchanged)
                        for photo in photo_objects:
                            try:
                                self.s3.send_photo_to_queue(
                                    bucket=settings.AWS_S3_BUCKET_NAME,
                                    key=photo.phot_s3_key,
                                    event_id=str(event.evnt_id),
                                    tenant_id=str(tenant)
                                )
                            except Exception as e:
                                logger.warning(f"Queue failed for {photo.phot_id}: {str(e)}")

                        logger.info(f"Presigned {len(photo_objects)} photos")

            return Response({"status": "success", "uploads": uploads}, status=200)

        except Events.DoesNotExist:
            return Response({"status": "error", "message": "Event not found"}, status=404)
        except Exception as e:
            logger.error(f"Presign error: {str(e)}", exc_info=True)
            return Response({"status": "error", "message": "Unable to generate upload URLs"}, status=500)



    def confirm_event_photos(self, request):
        try:
            self.s3 = S3Service()
            
            payload = request.data or {}
            evnt_id = payload.get("evnt_id")
            photo_ids = payload.get("photo_ids", [])

            if not evnt_id or not photo_ids:
                return Response({"status": "error", "message": "Event ID and photo IDs required"}, status=400)

            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")
            if not tenant:
                return Response({"status": "error", "message": "Tenant not identified"}, status=400)

            confirmed = []
            failed = []
            photos_to_update_status = []
            batch_photo_add = 0
            batch_storage_add_bytes = 0

            # One transaction for DB writes
            with transaction.atomic():
                with (schema_context(tenant_param) if tenant_param else nullcontext()):
                    event = Events.objects.get(evnt_id=evnt_id)

                    photos = Photos.objects.filter(
                        phot_id__in=photo_ids,
                        phot_evnt_id=event,
                        phot_status__in=["CREATED", "PROCESSED"]
                    )

                    for photo in photos:
                        try:
                            head_response = self.s3.client.head_object(
                                Bucket=photo.phot_s3_bucket,
                                Key=photo.phot_s3_key
                            )
                            file_size = head_response['ContentLength']

                            batch_storage_add_bytes += file_size
                            batch_photo_add += 1
                            confirmed.append(str(photo.phot_id))

                            if photo.phot_status == "CREATED":
                                photos_to_update_status.append(photo.phot_id)

                        except Exception as e:
                            logger.warning(f"S3 verify failed for {photo.phot_id}: {str(e)}")
                            failed.append(str(photo.phot_id))

                    # Bulk update status only for CREATED → UPLOADED
                    if photos_to_update_status:
                        Photos.objects.filter(
                            phot_id__in=photos_to_update_status
                        ).update(phot_status="UPLOADED")

                    logger.info(f"Confirmed {len(confirmed)} photos in this batch")

                    # Increment event totals (only this batch)
                    if batch_photo_add > 0:
                        additional_gb = Decimal(batch_storage_add_bytes) / (1024 ** 3)
                        event.evnt_photo_count += batch_photo_add
                        event.evnt_storage_used_gb += additional_gb.quantize(Decimal('0.00'))
                        event.save(update_fields=['evnt_photo_count', 'evnt_storage_used_gb'])

            return Response({
                "status": "success",
                "confirmed": confirmed,
                "failed": failed
            }, status=200)

        except Events.DoesNotExist:
            return Response({"status": "error", "message": "Event not found"}, status=404)
        except Exception as e:
            logger.error(f"Confirm error: {str(e)}", exc_info=True)
            return Response({"status": "error", "message": "Failed to confirm uploads"}, status=500)






    # def presign_event_photos(self, request):
    #     try:
    #         self.PRESIGN_EXPIRY = 600
    #         self.s3 = S3Service()
            
    #         payload = request.data or {}
    #         evnt_id = payload.get("evnt_id")
    #         files = payload.get("files", [])
    #         category_name = payload.get("category_name", "") or ""
    #         is_common = payload.get("is_common", False)
    #         ecom_category = payload.get("ecom_category")

    #         # Validation (unchanged)
    #         if not evnt_id or not isinstance(files, list) or not files:
    #             return Response({"status": "error", "message": "Event ID and files list are required"}, status=400)
            
    #         max_files = int(getattr(settings, "MAX_PHOTOS_PER_REQUEST", 20))
    #         if len(files) > max_files:
    #             return Response({"status": "error", "message": f"Maximum {max_files} photos allowed"}, status=400)

    #         tenant = get_tenant_from_subdomain(request)
    #         tenant_param = request.query_params.get("tenant")
    #         if not tenant:
    #             return Response({"status": "error", "message": "Tenant not identified"}, status=400)

    #         uploads = []
    #         photo_objects = []
    #         common_photo_list = []

    #         # 🔥 CONSOLIDATED: One schema_context + one transaction
    #         with transaction.atomic():
    #             with (schema_context(tenant_param) if tenant_param else nullcontext()):
    #                 event = Events.objects.get(evnt_id=evnt_id)
                    
    #                 category_obj = None
    #                 if category_name:
    #                     try:
    #                         category_obj = Photo_Categories.objects.get(pcat_name=category_name)
    #                     except Photo_Categories.DoesNotExist:
    #                         logger.warning(f"Category not found: {category_name}")

    #                 # Process files
    #                 for file in files:
    #                     filename = file.get("filename", "").strip()
    #                     if not filename: continue

    #                     content_type = file.get("content_type") or mimetypes.guess_type(filename)[0] or "image/jpeg"
    #                     if not content_type.startswith("image/"): continue

    #                     safe_filename = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)

    #                     # Base64 decode (no context manager needed)
    #                     file_bytes = None
    #                     file_bytes_b64 = file.get("file_bytes")
    #                     if file_bytes_b64:
    #                         try:
    #                             file_bytes = base64.b64decode(file_bytes_b64)  # add validate=True if Python >=3.11
    #                         except Exception as e:
    #                             logger.error(f"Base64 decode failed: {str(e)}")

    #                     s3_key = self.s3.build_event_photo_key(
    #                         tenant_schema=tenant,
    #                         event_id=event.evnt_id,
    #                         original_filename=safe_filename
    #                     )

    #                     original_presign_url = self.s3.client.generate_presigned_url(
    #                         "put_object",
    #                         Params={
    #                             "Bucket": settings.AWS_S3_BUCKET_NAME,
    #                             "Key": s3_key,
    #                             "ContentType": content_type,
    #                         },
    #                         ExpiresIn=self.PRESIGN_EXPIRY
    #                     )

    #                     # Thumbnail block (kept exactly as you have it)
    #                     thumbnail_s3_key = None
    #                     if file_bytes:
    #                         try:
    #                             thumb_bytes = self.s3.generate_thumbnail(file_bytes)
    #                             if thumb_bytes:
    #                                 thumbnail_s3_key = self.s3.build_event_photo_thumbnail_key(
    #                                     tenant_schema=tenant,
    #                                     event_id=event.evnt_id,
    #                                     original_filename=safe_filename
    #                                 )
    #                                 thumbnail_presign_url = self.s3.client.generate_presigned_url(
    #                                     "put_object",
    #                                     Params={
    #                                         "Bucket": settings.AWS_S3_BUCKET_NAME,
    #                                         "Key": thumbnail_s3_key,
    #                                         "ContentType": "image/jpeg",
    #                                     },
    #                                     ExpiresIn=self.PRESIGN_EXPIRY
    #                                 )
    #                                 response = requests.put(
    #                                     thumbnail_presign_url,
    #                                     data=thumb_bytes,
    #                                     headers={"Content-Type": "image/jpeg"}
    #                                 )
    #                                 if response.status_code not in [200, 204]:
    #                                     logger.error(f"Thumbnail upload failed: {response.status_code}")
    #                                     thumbnail_s3_key = None
    #                                 else:
    #                                     logger.info(f"Thumbnail uploaded: {thumbnail_s3_key}")
    #                         except Exception as e:
    #                             logger.error(f"Thumbnail generation/upload failed: {str(e)}")

    #                     photo = Photos(
    #                         phot_evnt_id=event,
    #                         phot_s3_bucket=settings.AWS_S3_BUCKET_NAME,
    #                         phot_s3_key=s3_key,
    #                         phot_orig_filename=safe_filename,
    #                         phot_thumbnail_s3_key=thumbnail_s3_key,   # ← uncomment if you want to save it
    #                         phot_category=category_obj,
    #                         phot_status="CREATED"
    #                     )
    #                     photo_objects.append(photo)

    #                     uploads.append({
    #                         "photo_id": None,
    #                         "role": "original",
    #                         "upload_url": original_presign_url
    #                     })

    #                     if is_common:
    #                         common_photo_list.append({
    #                             "photo_obj": photo,
    #                             "category": ecom_category
    #                         })

    #                 # BULK CREATE (best practice)
    #                 if photo_objects:
    #                     Photos.objects.bulk_create(photo_objects, batch_size=100)

    #                     # 🔥 No refresh_from_db needed (pk is populated on instances for Postgres)
    #                     for idx, photo in enumerate(photo_objects):
    #                         uploads[idx]["photo_id"] = str(photo.phot_id)

    #                     if common_photo_list:
    #                         common_objs = [
    #                             EventCommonPhotos(
    #                                 ecom_evnt_id=event,
    #                                 ecom_phot_id=item["photo_obj"],
    #                                 ecom_category=item["category"],
    #                                 ecom_rank=0
    #                             )
    #                             for item in common_photo_list
    #                         ]
    #                         EventCommonPhotos.objects.bulk_create(common_objs, batch_size=100)

    #                     # SQS (left untouched as you asked)
    #                     for photo in photo_objects:
    #                         try:
    #                             self.s3.send_photo_to_queue(
    #                                 bucket=settings.AWS_S3_BUCKET_NAME,
    #                                 key=photo.phot_s3_key,
    #                                 event_id=str(event.evnt_id),
    #                                 tenant_id=str(tenant)
    #                             )
    #                         except Exception as e:
    #                             logger.warning(f"Queue failed for {photo.phot_id}: {str(e)}")

    #                     logger.info(f"Presigned {len(photo_objects)} photos")

    #         return Response({"status": "success", "uploads": uploads}, status=200)

    #     except Events.DoesNotExist:
    #         return Response({"status": "error", "message": "Event not found"}, status=404)
    #     except Exception as e:
    #         logger.error(f"Presign error: {str(e)}", exc_info=True)
    #         return Response({"status": "error", "message": "Unable to generate upload URLs"}, status=500)



    # def confirm_event_photos(self, request):
    #     try:
    #         self.s3 = S3Service()
            
    #         payload = request.data or {}
    #         evnt_id = payload.get("evnt_id")
    #         photo_ids = payload.get("photo_ids", [])

    #         if not evnt_id or not photo_ids:
    #             return Response({"status": "error", "message": "Event ID and photo IDs required"}, status=400)

    #         tenant = get_tenant_from_subdomain(request)
    #         tenant_param = request.query_params.get("tenant")
    #         if not tenant:
    #             return Response({"status": "error", "message": "Tenant not identified"}, status=400)

    #         confirmed = []
    #         failed = []

    #         # 🔥 CONSOLIDATED: One schema_context + one transaction
    #         with transaction.atomic():
    #             with (schema_context(tenant_param) if tenant_param else nullcontext()):
    #                 event = Events.objects.get(evnt_id=evnt_id)

    #                 photos = Photos.objects.filter(
    #                     phot_id__in=photo_ids,
    #                     phot_evnt_id=event,
    #                     phot_status="CREATED"
    #                 )

    #                 for photo in photos:
    #                     try:
    #                         self.s3.client.head_object(
    #                             Bucket=photo.phot_s3_bucket,
    #                             Key=photo.phot_s3_key
    #                         )

    #                         if photo.phot_thumbnail_s3_key:
    #                             try:
    #                                 self.s3.client.head_object(
    #                                     Bucket=photo.phot_s3_bucket,
    #                                     Key=photo.phot_thumbnail_s3_key
    #                                 )
    #                             except ClientError:
    #                                 logger.warning(f"Thumbnail missing for {photo.phot_id}")

    #                         confirmed.append(str(photo.phot_id))

    #                     except Exception as e:
    #                         logger.warning(f"S3 verify failed for {photo.phot_id}: {str(e)}")
    #                         failed.append(str(photo.phot_id))

    #                 if confirmed:
    #                     Photos.objects.filter(phot_id__in=confirmed).update(
    #                         phot_status="UPLOADED"
    #                     )
    #                     logger.info(f"Confirmed {len(confirmed)} photos")

    #         return Response({
    #             "status": "success",
    #             "confirmed": confirmed,
    #             "failed": failed
    #         }, status=200)

    #     except Events.DoesNotExist:
    #         return Response({"status": "error", "message": "Event not found"}, status=404)
    #     except Exception as e:
    #         logger.error(f"Confirm error: {str(e)}", exc_info=True)
    #         return Response({"status": "error", "message": "Failed to confirm uploads"}, status=500)




    def list_event_photos(self, request):
        try:
            # --------------------------------------------------
            # QUERY PARAMS
            # --------------------------------------------------
            evnt_id = request.query_params.get("evnt_id")
            category = request.query_params.get("category")
            include_hidden = request.query_params.get("include_hidden") == "1"
            common_only = request.query_params.get("common_only") == "1"

            # Pagination params
            page = int(request.query_params.get("page", 1))
            page_size = int(request.query_params.get("page_size", 24))

            # Safety limits
            if page < 1:
                page = 1
            page_size = min(page_size, 100)  # hard cap

            if not evnt_id:
                return Response(
                    {"status": "error", "message": "Event ID is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # --------------------------------------------------
            # TENANT RESOLUTION
            # --------------------------------------------------
            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")

            if not tenant:
                return Response(
                    {"status": "error", "message": "Tenant not identified"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            s3_service = S3Service()

            # --------------------------------------------------
            # DB OPERATIONS
            # --------------------------------------------------
            with (schema_context(tenant_param) if tenant_param else nullcontext()):

                event = Events.objects.get(evnt_id=evnt_id)

                photos_qs = Photos.objects.filter(
                    phot_evnt_id=event,
                )

                if category:
                    photos_qs = photos_qs.filter(phot_category=category)

                if common_only:
                    photos_qs = photos_qs.filter(
                        eventcommonphotos__ecom_evnt_id=event
                    )

                photos_qs = photos_qs.order_by("-phot_uploaded_at")

                # --------------------------------------------------
                # PAGINATION (DB LEVEL)
                # --------------------------------------------------
                total_count = photos_qs.count()
                start = (page - 1) * page_size
                end = start + page_size

                photos_qs = photos_qs[start:end]

                # --------------------------------------------------
                # BUILD RESPONSE
                # --------------------------------------------------
                photos = []

                for photo in photos_qs:

                    # 🔐 Presigned VIEW URL (original image - always)
                    view_url = s3_service.client.generate_presigned_url(
                        ClientMethod="get_object",
                        Params={
                            "Bucket": photo.phot_s3_bucket,
                            "Key": photo.phot_s3_key,
                        },
                        ExpiresIn=600  # 10 minutes
                    )

                    # 🖼️ GRID URL (thumbnail if available, else original)
                    grid_url = None
                    if photo.phot_thumbnail_s3_key:
                        try:
                            grid_url = s3_service.client.generate_presigned_url(
                                ClientMethod="get_object",
                                Params={
                                    "Bucket": photo.phot_s3_bucket,
                                    "Key": photo.phot_thumbnail_s3_key,
                                },
                                ExpiresIn=600
                            )
                        except ClientError:
                            logger.warning(f"Thumbnail URL failed for {photo.phot_id}, using original")
                            grid_url = view_url  # Fallback to original

                    # If no thumbnail key or failed, use original
                    if not grid_url:
                        grid_url = view_url

                    photos.append({
                        "photo_id": str(photo.phot_id),
                        "grid_url": grid_url,  # ← Use this for gallery grid
                        "view_url": view_url,  # ← Use this for lightbox
                        "category": photo.phot_category.pcat_name if photo.phot_category else None,
                        "is_common": photo.eventcommonphotos_set.exists(),
                        "status": photo.phot_status,
                        "original_filename": photo.phot_orig_filename,
                    })

            # --------------------------------------------------
            # RESPONSE
            # --------------------------------------------------
            return Response(
                {
                    "status": "success",
                    "photos": photos,
                    "page": page,
                    "page_size": page_size,
                    "has_more": (page * page_size) < total_count
                },
                status=status.HTTP_200_OK
            )

        except Events.DoesNotExist:
            return Response(
                {"status": "error", "message": "Event not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception:
            logger.error("List photos API failed", exc_info=True)
            return Response(
                {"status": "error", "message": "Unable to fetch photos"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def download_event_photo(self, request):
        try:
            payload = request.data
            photo_id = payload.get("photo_id")
            evnt_id = payload.get("evnt_id")
            force_download = payload.get("download", False)

            if not photo_id or not evnt_id:
                return Response(
                    {"status": "error", "message": "Photo ID and Event ID are required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")

            if not tenant:
                return Response(
                    {"status": "error", "message": "Tenant not identified"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                event = Events.objects.get(evnt_id=evnt_id)

                photo = Photos.objects.get(
                    phot_id=photo_id,
                    phot_evnt_id=event,
                    phot_status="UPLOADED",
                )

            s3_service = S3Service()

            signed_url = s3_service.generate_signed_url(
                key=photo.phot_s3_key,
                expires_in=600,  # 10 minutes
                download_filename=photo.phot_orig_filename if force_download else None
            )

            return Response(
                {
                    "status": "success",
                    "signed_url": signed_url
                },
                status=status.HTTP_200_OK
            )

        except Photos.DoesNotExist:
            return Response(
                {"status": "error", "message": "Photo not found or access denied"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Events.DoesNotExist:
            return Response(
                {"status": "error", "message": "Event not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception:
            logger.error("Download API failed", exc_info=True)
            return Response(
                {"status": "error", "message": "Unable to generate download link"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    def toggle_common_photos(self, request):
        try:
            payload = request.data
            evnt_id = payload.get("evnt_id")
            photo_ids = payload.get("photo_ids", [])
            action = payload.get("action")
            category = payload.get("category")

            if not evnt_id or not photo_ids or action not in ("mark", "unmark"):
                return Response(
                    {
                        "status": "error",
                        "message": "Event ID, photo IDs and valid action are required"
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")

            if not tenant:
                return Response(
                    {"status": "error", "message": "Tenant not identified"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            added = []
            removed = []

            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                event = Events.objects.get(evnt_id=evnt_id)

                photos = Photos.objects.filter(
                    phot_id__in=photo_ids,
                    phot_evnt_id=event,
                    phot_status="UPLOADED",
                )

                if action == "mark":
                    for photo in photos:
                        obj, created = EventCommonPhotos.objects.get_or_create(
                            ecom_evnt_id=event,
                            ecom_phot_id=photo,
                            defaults={
                                "ecom_category": category
                            }
                        )
                        if created:
                            added.append(str(photo.phot_id))

                else:  # unmark
                    deleted, _ = EventCommonPhotos.objects.filter(
                        ecom_evnt_id=event,
                        ecom_phot_id__in=photos
                    ).delete()

                    removed = [str(pid) for pid in photo_ids]

            return Response(
                {
                    "status": "success",
                    "action": action,
                    "added": added,
                    "removed": removed
                },
                status=status.HTTP_200_OK
            )

        except Events.DoesNotExist:
            return Response(
                {"status": "error", "message": "Event not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception:
            logger.error("Mark/Unmark common API failed", exc_info=True)
            return Response(
                {"status": "error", "message": "Unable to update common photos"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )



    def delete_event_photos(self, request):
        try:
            payload = request.data
            evnt_id = payload.get("evnt_id")
            delete_all = payload.get("delete_all", False)
            photo_ids = payload.get("photo_ids", [])
            category = payload.get("category")
            tab_type = payload.get("tab_type")

            if not evnt_id:
                return Response(
                    {"status": "error", "message": "Event ID is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")

            if not tenant:
                return Response(
                    {"status": "error", "message": "Tenant not identified"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            s3_service = S3Service()
            rekognition = boto3.client('rekognition', region_name=settings.AWS_REGION)

            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                event = Events.objects.get(evnt_id=evnt_id)

                # Build base queryset
                photos_qs = Photos.objects.filter(phot_evnt_id=event)

                # Apply tab-aware filtering
                if delete_all:
                    if tab_type == "common":
                        photos_qs = photos_qs.filter(
                            eventcommonphotos__ecom_evnt_id=event
                        ).distinct()
                    elif tab_type == "event":
                        photos_qs = photos_qs.exclude(
                            eventcommonphotos__ecom_evnt_id=event
                        )

                    if category:
                        photos_qs = photos_qs.filter(phot_category=category)
                else:
                    if not photo_ids:
                        return Response(
                            {"status": "error", "message": "Photo IDs required"},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                    photos_qs = photos_qs.filter(phot_id__in=photo_ids)

                # Short-circuit if nothing to delete
                if not photos_qs.exists():
                    return Response(
                        {"status": "success", "deleted_count": 0},
                        status=status.HTTP_200_OK
                    )

                # ✅ STEP 1: Gather all data before deletion
                phot_ids_to_delete = list(
                    photos_qs.values_list('phot_id', flat=True)
                )
                
                # Get storage info for Events update (from S3 HEAD, parallelized)
                total_filesize = 0

                def get_photo_size(photo):
                    try:
                        head_response = s3_service.client.head_object(
                            Bucket=photo.phot_s3_bucket,
                            Key=photo.phot_s3_key
                        )
                        return head_response['ContentLength']
                    except Exception as e:
                        logger.warning(f"Failed to get size for photo {photo.phot_id}: {str(e)}")
                        return 0  # Skip failed sizes, don't fail delete

                # Parallel fetch sizes
                with ThreadPoolExecutor(max_workers=10) as executor:  # Adjust workers as needed (10-20 is good balance)
                    future_to_size = {executor.submit(get_photo_size, photo): photo for photo in photos_qs}
                    for future in as_completed(future_to_size):
                        total_filesize += future.result()

                # Get all S3 keys (original + thumbnails)
                bucket_map = {}
                BATCH_SIZE = 1000

                for bucket_name, orig_key, thumb_key in photos_qs.values_list(
                    'phot_s3_bucket', 'phot_s3_key', 'phot_thumbnail_s3_key'
                ).iterator():
                    if not bucket_name or not orig_key:
                        continue
                    bucket_map.setdefault(bucket_name, [])
                    bucket_map[bucket_name].append(orig_key)
                    if thumb_key:
                        bucket_map[bucket_name].append(thumb_key)

                    if len(bucket_map[bucket_name]) >= BATCH_SIZE:
                        s3_service.delete_multiple_files(bucket_name, bucket_map[bucket_name])
                        bucket_map[bucket_name] = []

                # Flush remaining S3 keys
                for bucket_name in bucket_map:
                    if bucket_map[bucket_name]:
                        s3_service.delete_multiple_files(bucket_name, bucket_map[bucket_name])

                # ✅ STEP 2: Delete faces from Rekognition (batch by photo)
                collection_id = f"{tenant_param}_event_{evnt_id}"
                
                try:
                    # Get all face Rekognition IDs for these photos
                    face_reko_ids = list(
                        Faces.objects.filter(
                            face_phot_id_id__in=phot_ids_to_delete
                        ).values_list('face_reko_id', flat=True)
                    )

                    # Delete from Rekognition (AWS allows up to 100 per request)
                    for i in range(0, len(face_reko_ids), 100):
                        chunk = face_reko_ids[i:i + 100]
                        try:
                            rekognition.delete_faces(
                                CollectionId=collection_id,
                                FaceIds=chunk
                            )
                        except rekognition.exceptions.ResourceNotFoundException:
                            # Collection might not exist, continue
                            pass
                        except Exception as e:
                            logger.warning(
                                "Failed to delete faces from Rekognition | %s",
                                str(e)
                            )
                            # Don't fail the whole operation for Rekognition issues
                            continue

                except Exception as e:
                    logger.warning(
                        "Rekognition face deletion issue | %s",
                        str(e)
                    )

                # ✅ STEP 3: Delete from DB (CASCADE will handle related Faces, UserFaceMappings)
                deleted_count = len(phot_ids_to_delete)
                Photos.objects.filter(phot_id__in=phot_ids_to_delete).delete()

                # ✅ STEP 4: Update Events model (single query)
                storage_gb = Decimal(total_filesize) / (1024 ** 3)
                
                event.evnt_photo_count = max(0, event.evnt_photo_count - deleted_count)
                event.evnt_storage_used_gb = max(
                    Decimal('0.00'),
                    event.evnt_storage_used_gb - storage_gb.quantize(Decimal('0.00'))
                )
                event.save(update_fields=['evnt_photo_count', 'evnt_storage_used_gb'])

                logger.info(
                    "✅ Bulk delete completed | event=%s | deleted_photos=%s | freed_gb=%.2f",
                    evnt_id,
                    deleted_count,
                    float(storage_gb)
                )

                return Response(
                    {
                        "status": "success",
                        "deleted_count": deleted_count,
                        "freed_gb": float(storage_gb)
                    },
                    status=status.HTTP_200_OK
                )

        except Events.DoesNotExist:
            return Response(
                {"status": "error", "message": "Event not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception as e:
            logger.error("Bulk delete photos failed | %s", str(e), exc_info=True)
            return Response(
                {"status": "error", "message": "Unable to delete photos"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        

    def delete_event(self, request):
        """
        Delete entire event + all related data + S3 folder + Rekognition collection
        - Uses DB CASCADE wherever possible
        - Deletes whole S3 event folder in efficient batches
        - Idempotent & fast even for events with 10k+ photos
        """
        try:
            payload = request.data
            evnt_id = payload.get("evnt_id")
            if not evnt_id:
                return Response({"status": "error", "message": "Event ID required"}, status=400)

            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")

            if not tenant:
                return Response({"status": "error", "message": "Tenant not identified"}, status=400)

            s3_service = S3Service()
            rekognition = boto3.client('rekognition', region_name=settings.AWS_REGION)

            with transaction.atomic():
                with (schema_context(tenant_param) if tenant_param else nullcontext()):
                    event = Events.objects.select_related().get(evnt_id=evnt_id)

                    # ──────────────────────────────────────────────────────
                    # 1. Delete Rekognition collection (idempotent)
                    # ──────────────────────────────────────────────────────
                    collection_id = f"{tenant}_event_{evnt_id}"
                    try:
                        rekognition.delete_collection(CollectionId=collection_id)
                        logger.info(f"Deleted Rekognition collection: {collection_id}")
                    except rekognition.exceptions.ResourceNotFoundException:
                        pass  # already deleted
                    except Exception as e:
                        logger.warning(f"Failed to delete Rekognition collection {collection_id}: {e}")

                    # ──────────────────────────────────────────────────────
                    # 2. Delete entire S3 event folder (fast paginated batch delete)
                    # ──────────────────────────────────────────────────────
                    prefix = f"{tenant}/events/{evnt_id}/"
                    bucket = settings.AWS_S3_BUCKET_NAME

                    paginator = s3_service.client.get_paginator('list_objects_v2')
                    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
                        keys = [obj['Key'] for obj in page.get('Contents', [])]
                        if keys:
                            s3_service.delete_multiple_files(bucket, keys)   # your existing method

                    logger.info(f"Deleted S3 folder: {prefix}")

                    # ──────────────────────────────────────────────────────
                    # 3. Delete local banner (if exists)
                    # ──────────────────────────────────────────────────────
                    if event.evnt_banner:
                        try:
                            from django.core.files.storage import default_storage
                            path = event.evnt_banner.lstrip('/')
                            if default_storage.exists(path):
                                default_storage.delete(path)
                        except Exception as e:
                            logger.warning(f"Failed to delete banner {event.evnt_banner}: {e}")

                    # ──────────────────────────────────────────────────────
                    # 4. Delete from DB (CASCADE handles everything)
                    # ──────────────────────────────────────────────────────
                    # Photos → Faces → UserFaceMappings → EventCommonPhotos
                    # EventTags → PhotoTagMappings all cascade automatically
                    deleted_event_name = event.evnt_name
                    event.delete()

            logger.info(
                f"✅ Event deleted successfully | tenant={tenant} | evnt_id={evnt_id} | name={deleted_event_name}"
            )

            return Response({
                "status": "success",
                "message": f"Event '{deleted_event_name}' and all related data deleted"
            }, status=200)

        except Events.DoesNotExist:
            return Response({"status": "error", "message": "Event not found"}, status=404)

        except Exception as e:
            logger.error(f"Event delete failed | evnt_id={evnt_id} | {str(e)}", exc_info=True)
            return Response({"status": "error", "message": "Failed to delete event"}, status=500)





    def download_event_photos(self, request):
        """
        Create a server-side ZIP of selected photos (or all in tab) and stream it to the client.

        Request payload (JSON):
        {
            "evnt_id": 123,
            "download_all": true,      # optional, boolean
            "photo_ids": ["uuid1",...], # optional when download_all is false
            "category": "...",       # optional
            "tab_type": "event"|"common"  # optional
        }
        """
        try:
            payload = request.data
            evnt_id = payload.get("evnt_id")
            download_all = payload.get("download_all", False)
            photo_ids = payload.get("photo_ids", [])
            category = payload.get("category")
            tab_type = payload.get("tab_type")

            if not evnt_id:
                return Response({"status": "error", "message": "Event ID is required"}, status=status.HTTP_400_BAD_REQUEST)

            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")

            if not tenant:
                return Response({"status": "error", "message": "Tenant not identified"}, status=status.HTTP_400_BAD_REQUEST)

            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                event = Events.objects.get(evnt_id=evnt_id)

                photos_qs = Photos.objects.filter(phot_evnt_id=event)

                if download_all:
                    if tab_type == "common":
                        photos_qs = photos_qs.filter(eventcommonphotos__ecom_evnt_id=event).distinct()
                    elif tab_type == "event":
                        photos_qs = photos_qs.exclude(eventcommonphotos__ecom_evnt_id=event)

                    if category:
                        photos_qs = photos_qs.filter(phot_category=category)
                else:
                    if not photo_ids:
                        return Response({"status": "error", "message": "Photo IDs required for selective download"}, status=status.HTTP_400_BAD_REQUEST)
                    photos_qs = photos_qs.filter(phot_id__in=photo_ids)

                if not photos_qs.exists():
                    return Response({"status": "error", "message": "No photos found to download"}, status=status.HTTP_400_BAD_REQUEST)

                # Build zip in temp file and stream it back
                import tempfile, zipfile, os

                tmp_zip = tempfile.NamedTemporaryFile(delete=False, suffix=".zip")
                tmp_zip_path = tmp_zip.name
                tmp_zip.close()

                # We'll download S3 objects to a small temp file and write them into the zip
                for bucket_name, key, orig_filename in photos_qs.values_list('phot_s3_bucket', 'phot_s3_key', 'phot_orig_filename').iterator():
                    if not bucket_name or not key:
                        continue
                    try:
                        with tempfile.NamedTemporaryFile(delete=False) as tmpf:
                            try:
                                s3_client.download_fileobj(bucket_name, key, tmpf)
                            except Exception:
                                # skip file if S3 fetch fails
                                tmpf.close()
                                os.unlink(tmpf.name)
                                continue
                            tmpf.flush()
                            tmpf_name = tmpf.name

                        # Add into zip
                        with zipfile.ZipFile(tmp_zip_path, 'a', zipfile.ZIP_DEFLATED) as zf:
                            arcname = orig_filename or os.path.basename(key)
                            # sanitize arcname
                            arcname = arcname.replace(os.path.sep, '_')
                            zf.write(tmpf_name, arcname=arcname)

                        # remove temporary downloaded file
                        try:
                            os.unlink(tmpf_name)
                        except Exception:
                            pass
                    except Exception:
                        # continue with other files
                        continue

                # Stream file back and delete after streaming
                from django.http import StreamingHttpResponse

                def file_iterator(path, chunk_size=8192):
                    try:
                        with open(path, 'rb') as fh:
                            while True:
                                chunk = fh.read(chunk_size)
                                if not chunk:
                                    break
                                yield chunk
                    finally:
                        try:
                            os.remove(path)
                        except Exception:
                            pass

                zip_filename = f"event_{evnt_id}_photos.zip"
                response = StreamingHttpResponse(file_iterator(tmp_zip_path), content_type='application/zip')
                response['Content-Disposition'] = f'attachment; filename="{zip_filename}"'
                return response

        except Events.DoesNotExist:
            return Response({"status": "error", "message": "Event not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception:
            logger.error("Download photos ZIP failed", exc_info=True)
            return Response({"status": "error", "message": "Unable to create ZIP"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @transaction.atomic
    def create_tag_along_with_photos(self, request):
        try:
           
            user = request.user

            event_id = request.data.get("event_id")
            tag_name = request.data.get("tag_name")
            photo_ids = request.data.get("photo_ids", [])

            # 1️⃣ Basic validation
            if not event_id or not tag_name or not photo_ids:
                return Response(
                    {
                        "status": "error",
                        "message": "event_id, tag_name and photo_ids are required"
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # 2️⃣ Validate Event
            event = get_object_or_404(Events, evnt_id=event_id)

            # 3️⃣ Create / Get Tag (event + user scoped)
            tag_slug = slugify(tag_name)
            

            tag, created = EventTags.objects.get_or_create(
                etag_evnt=event,
                etag_created_by=user,
                etag_slug=tag_slug,
                defaults={"etag_name": tag_name}
            )

            # 4️⃣ Fetch only valid photos of this event
            photos = Photos.objects.filter(
                phot_id__in=photo_ids,
                phot_evnt_id=event
            ).only("phot_id")

            if not photos.exists():
                return Response(
                    {
                        "status": "error",
                        "message": "No valid photos found for this event"
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # 5️⃣ Bulk create mappings (NO duplicate issues)
            mappings = [
                PhotoTagMappings(phtg_photo=photo, phtg_tag=tag)
                for photo in photos
            ]

            PhotoTagMappings.objects.bulk_create(
                mappings,
                ignore_conflicts=True
            )

            return Response(
                {
                    "status": "success",
                    "message": "Tag added to selected photos successfully",
                    "data": {
                        "tag_id": tag.etag_id,
                        "tag_name": tag.etag_name,
                        "photos_tagged": len(mappings)
                    }
                },
                status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
            )

        except Exception as e:
            logger.exception("Error while creating tag with photos")
            return Response(
                {
                    "status": "error",
                    "message": "Unable to add tag for your photos"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def update_tag_photos(self, request):
        try:
          
            user = request.user

            event_id = request.data.get("event_id")
            tag_id = request.data.get("tag_id")

            new_tag_name = request.data.get("tag_name")  # 👈 OPTIONAL
            add_photo_ids = request.data.get("add_photo_ids", [])
            remove_photo_ids = request.data.get("remove_photo_ids", [])

            if not event_id or not tag_id:
                return Response(
                    {
                        "status": "error",
                        "message": "event_id and tag_id are required"
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            event = get_object_or_404(Events, evnt_id=event_id)

            tag = get_object_or_404(
                EventTags,
                etag_id=tag_id,
                etag_evnt=event,
                etag_created_by=user
            )

            # 🔹 RENAME TAG (if provided)
            if new_tag_name:
                new_slug = slugify(new_tag_name)

                # Prevent duplicate tag names for same user + event
                if EventTags.objects.filter(
                    etag_evnt=event,
                    etag_created_by=user,
                    etag_slug=new_slug
                ).exclude(etag_id=tag.etag_id).exists():
                    return Response(
                        {
                            "status": "error",
                            "message": "A tag with this name already exists"
                        },
                        status=status.HTTP_400_BAD_REQUEST)

                tag.etag_name = new_tag_name
                tag.etag_slug = new_slug
                tag.save(update_fields=["etag_name", "etag_slug"])

            added_count = 0
            removed_count = 0

            # 🔹 ADD PHOTOS TO TAG
            if add_photo_ids:
                photos_to_add = Photos.objects.filter(
                    phot_id__in=add_photo_ids,
                    phot_evnt_id=event
                ).only("phot_id")

                mappings = [
                    PhotoTagMappings(phtg_photo=photo, phtg_tag=tag)
                    for photo in photos_to_add
                ]

                created_objs = PhotoTagMappings.objects.bulk_create(
                    mappings,
                    ignore_conflicts=True
                )
                added_count = len(created_objs)

            # 🔹 REMOVE PHOTOS FROM TAG
            if remove_photo_ids:
                removed_count, _ = PhotoTagMappings.objects.filter(
                    phtg_tag=tag,
                    phtg_photo__in=remove_photo_ids
                ).delete()

            return Response(
                {
                    "status": "success",
                    "message": "Tag updated successfully",
                    "data": {
                        "tag_id": tag.etag_id,
                        "tag_name": tag.etag_name,
                        "added_photos": added_count,
                        "removed_photos": removed_count
                    }
                },
                status=status.HTTP_200_OK
            )

        except Exception:
            logger.exception("Error updating tag photos")
            return Response(
                {
                    "status": "error",
                    "message": "Unable to update tag"
                },status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @transaction.atomic
    def delete_tag(self, request):
        try:
            user = request.user
            event_id = request.data.get("event_id")
            tag_id = request.data.get("tag_id")

            if not event_id or not tag_id:
                return Response(
                    {
                        "status": "error",
                        "message": "event_id and tag_id are required"
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Validate and fetch tag (user + event scoped)
            tag = get_object_or_404(
                EventTags,
                etag_id=tag_id,
                etag_evnt=event_id,
                etag_created_by=user
            )

            tag_name = tag.etag_name  # keep for response

            # Cascade delete removes PhotoTagMappings automatically
            tag.delete()

            return Response(
                {
                    "status": "success",
                    "message": "Tag deleted successfully",
                    "data": {
                        "tag_id": tag_id,
                        "tag_name": tag_name
                    }
                },
                status=status.HTTP_200_OK
            )

        except Exception:
            logger.exception("Error deleting tag")
            return Response(
                {
                    "status": "error",
                    "message": "Unable to delete tag"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def photo_categories_tabledata(self, request):
        try:
            tenant = request.query_params.get("tenant")

            with (schema_context(tenant) if tenant else nullcontext()):

                # -----------------------------
                # DATATABLE PARAMS
                # -----------------------------
                draw = int(request.data.get("draw", 1))
                start = int(request.data.get("start", 0))
                length = int(request.data.get("length", 10))

                ordering_idx = int(request.data.get("order[0][column]", 0))
                ordering_col = request.data.get(
                    f"columns[{ordering_idx}][data]",
                    "pcat_created_at"
                )
                ordering_dir = request.data.get("order[0][dir]", "asc")

                # -----------------------------
                # FILTER
                # -----------------------------
                ser_name = request.data.get("columns[1][search][value]")

                # -----------------------------
                # BASE QUERYSET
                # -----------------------------
                queryset = (
                    Photo_Categories.objects
                    .select_related("pcat_lupdated")
                    .all()
                )


                if ser_name:
                    queryset = queryset.filter(pcat_name__icontains=ser_name)

                records_filtered = queryset.count()
                records_total = Photo_Categories.objects.count()

                # -----------------------------
                # ORDERING
                # -----------------------------
                if ordering_dir == "desc":
                    ordering_col = f"-{ordering_col}"

                queryset = queryset.order_by(ordering_col)

                # -----------------------------
                # PAGINATION
                # -----------------------------
                queryset = queryset[start:start + length]

                # -----------------------------
                # MANUAL SERIALIZATION
                # -----------------------------
                data = []
                for cat in queryset:
                    data.append({
                        "pcat_id": cat.pcat_id,
                        "pcat_name": cat.pcat_name,
                        "pcat_lupdated": getattr(cat.pcat_lupdated, "username", None),
                        "pcat_created_at": cat.pcat_created_at,
                    })

                return Response(
                    {
                        "draw": draw,
                        "recordsTotal": records_total,
                        "recordsFiltered": records_filtered,
                        "data": data,
                    },
                    status=status.HTTP_200_OK
                )

        except Exception as e:
            logger.error(f"photo_categories_tabledata failed: {e}", exc_info=True)
            return Response(
                {"status": "error", "message": "Unable to fetch photo categories"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def add_photo_category(self, request):
        try:
            tenant = request.query_params.get("tenant")

            with (schema_context(tenant) if tenant else nullcontext()):

                pcat_name = request.data.get("pcat_name")

                if not pcat_name:
                    return Response(
                        {"status": "error", "message": "Category name required"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Prevent duplicates
                if Photo_Categories.objects.filter(pcat_name__iexact=pcat_name).exists():
                    return Response(
                        {"status": "error", "message": "Category already exists"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                category = Photo_Categories.objects.create(
                    pcat_name=pcat_name,
                    pcat_lupdated=request.user if request.user.is_authenticated else None
                )

                return Response(
                    {
                        "status": "success",
                        "message": "Photo category added successfully",
                        "pcat_id": category.pcat_id
                    },
                    status=status.HTTP_201_CREATED
                )

        except Exception as e:
            logger.error("add_photo_category failed", exc_info=True)
            transaction.set_rollback(True)
            return Response(
                {"status": "error", "message": "Failed to add category"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @transaction.atomic
    def update_photo_category(self, request):
        try:
            tenant = request.query_params.get("tenant")

            with (schema_context(tenant) if tenant else nullcontext()):

                pcat_id = request.data.get("pcat_id")
                new_name = request.data.get("pcat_name")

                if not pcat_id:
                    return Response(
                        {"status": "error", "message": "Category ID required"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                if not new_name:
                    return Response(
                        {"status": "error", "message": "Category name required"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                category = Photo_Categories.objects.get(pcat_id=pcat_id)

                # Duplicate check
                if Photo_Categories.objects.filter(
                    pcat_name__iexact=new_name
                ).exclude(pcat_id=pcat_id).exists():
                    return Response(
                        {"status": "error", "message": "Category name already exists"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                category.pcat_name = new_name
                category.pcat_lupdated = request.user if request.user.is_authenticated else None
                category.save()

                return Response(
                    {
                        "status": "success",
                        "message": "Photo category updated successfully",
                        "pcat_id": pcat_id
                    },
                    status=status.HTTP_200_OK
                )

        except Photo_Categories.DoesNotExist:
            return Response(
                {"status": "error", "message": "Category not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception as e:
            logger.error("update_photo_category failed", exc_info=True)
            transaction.set_rollback(True)
            return Response(
                {"status": "error", "message": "Failed to update category"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @transaction.atomic
    def delete_photo_category(self, request):
        try:
            tenant = request.query_params.get("tenant")

            with (schema_context(tenant) if tenant else nullcontext()):

                pcat_id = request.data.get("pcat_id")

                if not pcat_id:
                    return Response(
                        {"status": "error", "message": "Category ID required"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                category = Photo_Categories.objects.get(pcat_id=pcat_id)

                # (OPTIONAL) Future safety:
                # if Photos.objects.filter(category=category).exists():
                #     return Response(
                #         {"status": "error", "message": "Category in use"},
                #         status=status.HTTP_400_BAD_REQUEST
                #     )

                category.delete()

                return Response(
                    {
                        "status": "success",
                        "message": "Photo category deleted successfully",
                        "pcat_id": pcat_id
                    },
                    status=status.HTTP_200_OK
                )

        except Photo_Categories.DoesNotExist:
            return Response(
                {"status": "error", "message": "Category not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception as e:
            logger.error("delete_photo_category failed", exc_info=True)
            transaction.set_rollback(True)
            return Response(
                {"status": "error", "message": "Failed to delete category"},
                status=status.HTTP_400_BAD_REQUEST
            )

    def event_details(self, request):
        try:

            # Get event_id from query params
            event_id = request.query_params.get('event_id')
            if not event_id:
                return Response(
                    {
                        'success': False,
                        'message': 'event_id is required'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Tenant handling (same as your profile_user)
            tenant_param = request.query_params.get('tenant')
            tenant_name = get_tenant_from_subdomain(request)

            # Fetch event in correct tenant schema
            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                try:
                    event = Events.objects.get(evnt_id=event_id)
                except Events.DoesNotExist:
                    return Response(
                        {
                            'success': False,
                            'message': 'Event not found'
                        },
                        status=status.HTTP_404_NOT_FOUND
                    )

            # Prepare simple response (no serializer needed)
            event_data = {
                'event_name': event.evnt_name,
                'event_start': event.evnt_start,
                'event_end': event.evnt_end,
                'event_description': event.evnt_desc
            }

            return Response(
                {
                    'success': True,
                    'message': 'Event details fetched successfully',
                    'data': event_data
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            logger.error(f"Error fetching event details: {str(e)}", exc_info=True)
            return Response(
                {
                    'success': False,
                    'message': 'Failed to fetch event details'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def share_photo(request, photo_id: str):
        """
        Streams the original photo.
        URL: https://evokemoments.com/sharephotos/<uuid>/
        """
        if not photo_id:
            return JsonResponse({"status": "error", "message": "Invalid link"}, status=400)

        try:
            photo = get_object_or_404(Photos, phot_id=photo_id)

            # Optional access control (add when ready)
            # if not request.user.is_authenticated:
            #     raise Http404("Login required")

            s3_key = photo.phot_s3_original_key

            s3_response = s3_client.get_object(
                Bucket=settings.AWS_STORAGE_BUCKET_NAME,
                Key=s3_key
            )

            return FileResponse(
                s3_response['Body'],
                content_type=s3_response.get('ContentType', 'image/jpeg'),
                as_attachment=False,
                filename=f"evokemoments-{photo_id}.jpg"
            )

        except ClientError as e:
            if e.response['Error']['Code'] in ('NoSuchKey', '404'):
                raise Http404("Photo not found")
            logger.exception("S3 error")
            return JsonResponse({"status": "error", "message": "Unable to load photo"}, status=500)

        except Exception:
            logger.exception("Unexpected error")
            return JsonResponse({"status": "error", "message": "Server error"}, status=500)




    def get_event_usage(self, request):
        """
        Get event usage stats for current tenant
        - Max events from subscription
        - Current event count
        - Returns: max_events, used_events, remaining_events, percentage
        """

        try:
            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")

            if not tenant:
                return Response(
                    {"status": "error", "message": "Tenant not identified"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get active subscription from PUBLIC schema
            with schema_context('public'):
                tenant_obj = Tenant.objects.get(schema_name=tenant)
                active_sub = TenantSubscription.objects.filter(
                    tenant=tenant_obj,
                    status="ACTIVE",
                    start_date__lte=timezone.now(),
                    end_date__gte=timezone.now()
                ).order_by('-start_date').first()

            if not active_sub:
                return Response(
                    {"status": "error", "message": "No active subscription found"},
                    status=status.HTTP_403_FORBIDDEN
                )

            snapshot = active_sub.snapshot
            max_events = snapshot.max_events  # From subscription snapshot

            # Get current event count from CLIENT schema
            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                current_events = Events.objects.count()

            # Calculate usage
            remaining_events = max_events - current_events if max_events else None
            percentage = (current_events / max_events * 100) if max_events else 0

            return Response(
                {
                    "status": "success",
                    "max_events": max_events,
                    "used_events": current_events,
                    "remaining_events": remaining_events,
                    "percentage": round(percentage, 1),
                    "is_limit_near": (percentage >= 80) if max_events else False,  # 80% = warning
                    "is_limit_reached": (current_events >= max_events) if max_events else False
                },
                status=status.HTTP_200_OK
            )

        except Tenant.DoesNotExist:
            logger.warning("Tenant not found")
            return Response(
                {"status": "error", "message": "Tenant not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception as e:
            logger.error(f"get_event_usage failed: {e}", exc_info=True)
            return Response(
                {"status": "error", "message": "Unable to fetch usage stats"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        


    # services.py
    def get_storage_usage(self, request):
        """
        Get storage AND photo usage for current tenant
        - Max storage from subscription
        - Current storage used (sum from all events)
        - Max photos from subscription
        - Current photos used (sum from all events)
        - Returns: max_storage_gb, used_storage_gb, remaining_gb, percentage
                max_photos, used_photos, remaining_photos, photo_percentage
        """
        try:
            tenant = get_tenant_from_subdomain(request)
            tenant_param = request.query_params.get("tenant")

            if not tenant:
                return Response(
                    {"status": "error", "message": "Tenant not identified"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get subscription from PUBLIC schema
            with schema_context('public'):
                tenant_obj = Tenant.objects.get(schema_name=tenant)
                active_sub = TenantSubscription.objects.filter(
                    tenant=tenant_obj,
                    status="ACTIVE",
                    start_date__lte=timezone.now(),
                    end_date__gte=timezone.now()
                ).order_by('-start_date').first()

            if not active_sub:
                return Response(
                    {"status": "error", "message": "No active subscription"},
                    status=status.HTTP_403_FORBIDDEN
                )

            snapshot = active_sub.snapshot
            max_storage_gb = snapshot.max_storage_gb
            max_photos = snapshot.max_photos

            # Get current usage from CLIENT schema (sum all events)
            with (schema_context(tenant_param) if tenant_param else nullcontext()):
                totals = Events.objects.aggregate(
                    total_storage=Sum('evnt_storage_used_gb'),
                    total_photos=Sum('evnt_photo_count')
                )
                used_storage_gb = totals['total_storage'] or Decimal('0.00')
                used_photos = totals['total_photos'] or 0

            # Calculate storage
            remaining_storage_gb = max_storage_gb - used_storage_gb if max_storage_gb else None
            storage_percentage = (used_storage_gb / max_storage_gb * 100) if max_storage_gb else 0

            # Calculate photos
            remaining_photos = max_photos - used_photos if max_photos else None
            photo_percentage = (used_photos / max_photos * 100) if max_photos else 0

            return Response(
                {
                    "status": "success",
                    # Storage stats
                    "max_storage_gb": float(max_storage_gb) if max_storage_gb else None,
                    "used_storage_gb": float(used_storage_gb),
                    "remaining_storage_gb": float(remaining_storage_gb) if remaining_storage_gb else None,
                    "storage_percentage": round(storage_percentage, 1),
                    "is_storage_warning": (storage_percentage >= 80) if max_storage_gb else False,
                    "is_storage_full": (used_storage_gb >= max_storage_gb) if max_storage_gb else False,
                    # Photo stats
                    "max_photos": max_photos,
                    "used_photos": used_photos,
                    "remaining_photos": remaining_photos,
                    "photo_percentage": round(photo_percentage, 1),
                    "is_photo_warning": (photo_percentage >= 80) if max_photos else False,
                    "is_photo_limit_reached": (used_photos >= max_photos) if max_photos else False
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            logger.error(f"get_storage_usage failed: {e}", exc_info=True)
            return Response(
                {"status": "error", "message": "Unable to fetch usage stats"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class RegisteredEventUserservices(object):

    def __init__(self):
        self.log = logging.getLogger(__name__)

    def registered_event_users_table_data(self, request):
        try:
            draw = int(request.data.get('draw', 1))
            start = int(request.data.get('start', 0))
            length = int(request.data.get('length', 10))

            ordering_idx = int(request.data.get('order[0][column]', 0))
            ordering_col = request.data.get(f'columns[{ordering_idx}][data]', 'date_joined')
            ordering_dir = request.data.get('order[0][dir]', 'desc')

            # ---------- SEARCH FILTERS ----------
            search_email = request.data.get('columns[0][search][value]')
            search_first_name = request.data.get('columns[1][search][value]')
            search_last_name = request.data.get('columns[2][search][value]')
            search_phone = request.data.get('columns[3][search][value]')
            search_from_date = request.data.get('columns[4][search][value]')
            search_to_date = request.data.get('columns[5][search][value]')
            search_status = request.data.get('columns[6][search][value]')

            queryset = EventUser.objects.all()

            # ---------- APPLY FILTERS ----------
            if search_email:
                queryset = queryset.filter(email__icontains=search_email)

            if search_first_name:
                queryset = queryset.filter(first_name__icontains=search_first_name)

            if search_last_name:
                queryset = queryset.filter(last_name__icontains=search_last_name)

            if search_phone:
                queryset = queryset.filter(phone__icontains=search_phone)

            if search_status:
                if search_status.lower() == "active":
                    queryset = queryset.filter(is_active=True)
                elif search_status.lower() == "inactive":
                    queryset = queryset.filter(is_active=False)

            if search_from_date:
                queryset = queryset.filter(date_joined__date__gte=search_from_date)

            if search_to_date:
                queryset = queryset.filter(date_joined__date__lte=search_to_date)

            # ---------- COUNTS ----------
            total_count = EventUser.objects.count()
            filtered_count = queryset.count()

            # ---------- SAFE ORDERING ----------
            allowed_order_fields = [
                "email",
                "first_name",
                "last_name",
                "phone",
                "is_active",
                "date_joined"
            ]

            if ordering_col not in allowed_order_fields:
                ordering_col = "date_joined"

            if ordering_dir == 'asc':
                queryset = queryset.order_by(ordering_col)
            else:
                queryset = queryset.order_by('-' + ordering_col)

            # ---------- PAGINATION ----------
            queryset = queryset[start:start + length]

            serializer = EventUserSerializer(queryset, many=True)

            return Response({
                'recordsFiltered': filtered_count,
                'recordsTotal': total_count,
                'draw': draw,
                'data': serializer.data
            })

        except Exception as e:
            logger.error(
                'Error in registered_event_users_table_data POST method: %s',
                str(e),
                exc_info=True
            )
            return Response(
                {'status': ResStatus.error.value, 'message': 'Internal server error.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
                
    def change_registereduser_status(self, request):
        try:
            id = request.data.get('id')
            new_status = request.data.get('status')
            
            user = EventUser.objects.filter(id = id).first()
            
            if not user:
                return Response(
                    {
                        "status": "error", 
                        "message": "Registered user not found."
                    },status=status.HTTP_400_BAD_REQUEST)
                
            user.is_active = new_status
            user.save()
            
            return Response({
                "status": "success",
                'message':"Change registered user status successfully."
            })

        except Exception as e:
            logger.error('Error in registered_event_users_table_data POST method: %s', str(e), exc_info=True)
            return Response({
                    'status': ResStatus.error.value, 
                    'message': 'Internal server error.',
                    'dev':str(e)},status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        


import qrcode
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor


class QRPosterGeneratorService:
    """Professional QR poster - CLEAN OUTPUT, NO PIXELATION"""

    def generate_qr_poster(self, request):
        """Generate professional QR poster"""
        try:
            payload = request.data.dict()
            files = request.FILES
            
            evnt_id = payload.get("evnt_id")
            design_option = payload.get("design_option", "light")
            file_format = payload.get("file_format", "pdf")
            
            if not evnt_id:
                return Response(
                    {"status": "error", "message": "Event ID is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if design_option not in ["light", "dark"]:
                return Response(
                    {"status": "error", "message": "Invalid design option"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if file_format not in ["pdf", "png"]:
                file_format = "pdf"
            
            from apps.events.models import Events
            
            try:
                event = Events.objects.get(evnt_id=evnt_id)
            except Events.DoesNotExist:
                return Response(
                    {"status": "error", "message": "Event not found"},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            contact = payload.get("contact", "").strip()
            venue = payload.get("venue", "").strip()
            website = payload.get("website", "").strip()
            banner_option = payload.get("banner_option", "with")
            
            # Load banner from FileField
            event_banner = None
            if event.evnt_banner:
                try:
                    import os
                    from django.conf import settings
                    
                    banner_full_path = os.path.join(settings.BASE_DIR, event.evnt_banner.lstrip('/'))
                    
                    logger.info(f"Loading banner from: {banner_full_path}")
                    
                    if os.path.exists(banner_full_path):
                        event_banner = Image.open(banner_full_path).convert("RGB")
                        logger.info(f"✅ Banner loaded successfully")
                    else:
                        logger.warning(f"⚠️ Banner file not found: {banner_full_path}")
                        event_banner = None
                        
                except Exception as e:
                    logger.warning(f"⚠️ Failed to load banner: {e}")
                    event_banner = None
            
            # Client logo (optional)
            client_logo = None
            if "client_logo" in files:
                try:
                    client_logo_file = files["client_logo"]
                    client_logo = Image.open(client_logo_file).convert("RGBA")
                    client_logo.load()
                    logger.info(f"✅ Logo loaded")
                except Exception as e:
                    logger.error(f"❌ Logo load error: {e}")
            
            # Generate QR
            base_url = request.build_absolute_uri('/').rstrip('/')
            qr_url = self._generate_qr_url(event.evnt_id, base_url)
            qr_image = self._create_qr_code(qr_url)
            
            # Only pass banner if user selected "with" AND banner exists
            use_banner = event_banner if banner_option == "with" else None
            poster_buffer = self._create_pdf_poster(
                event=event,
                qr_image=qr_image,
                design_option=design_option,
                contact=contact,
                venue=venue,
                website=website,
                event_banner=use_banner,
                client_logo=client_logo
            )
            filename = f"{event.evnt_name.replace(' ', '_')}_QR_Poster.pdf"
            content_type = "application/pdf"

            
            poster_buffer.seek(0)
            response = FileResponse(
                poster_buffer,
                content_type=content_type,
                as_attachment=True,
                filename=filename
            )
            
            logger.info(f"✅ Poster generated: {filename}")
            return response
        
        except Exception as e:
            logger.error(f"❌ Generation failed: {e}", exc_info=True)
            return Response(
                {"status": "error", "message": "Poster generation failed"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def _generate_qr_url(self, evnt_id, base_url):
        """Generate QR URL"""
        return f"{base_url}/eventuser/login/?event_id={evnt_id}"
    
    def _create_qr_code(self, data, size=10, border=2):
        """Create QR code"""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=size,
            border=border,
        )
        qr.add_data(data)
        qr.make(fit=True)
        return qr.make_image(fill_color="black", back_color="white")
    
    def _create_pdf_poster(self, event, qr_image, design_option, contact, venue, website, event_banner, client_logo):
        """PDF - Clean, no pixelation, smart banner handling"""
        import os
        import tempfile
        from django.conf import settings
        
        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        
        # Colors
        if design_option == "light":
            bg = HexColor("#fffaf3")
            primary = HexColor("#3b2f2a")
            secondary = HexColor("#6f625c")
            accent = HexColor("#d4a93c")
            detail_bg = HexColor("#f6f1eb")
        else:
            bg = HexColor("#3b2f2a")
            primary = HexColor("#fffaf3")
            secondary = HexColor("#d4a93c")
            accent = HexColor("#d4a93c")
            detail_bg = HexColor("#2a211d")
        
        # Background
        c.setFillColor(bg)
        c.rect(0, 0, width, height, fill=1, stroke=0)
        
        y = height
        
        # ============================================
        # BANNER SECTION - Smart handling (no empty space if missing)
        # ============================================
        banner_height = 0
        
        if event_banner:
            try:
                # Max banner height - 18% of page
                max_banner_height = height * 0.18
                
                # Get aspect ratio
                aspect = event_banner.width / event_banner.height
                
                # Calculate height to fit full width
                calculated_height = width / aspect
                
                # Use whichever is smaller (keeps aspect ratio!)
                if calculated_height < max_banner_height:
                    banner_height = calculated_height
                else:
                    banner_height = max_banner_height
                
                banner_y = y - banner_height
                
                # Save and draw with preserveAspectRatio=True (NO PIXELATION)
                tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                event_banner.save(tmp.name, format="PNG")
                tmp_path = tmp.name
                tmp.close()
                
                try:
                    c.drawImage(tmp_path, 0, banner_y, width=width, height=banner_height, preserveAspectRatio=False)
                    logger.info(f"✅ Banner stretched full width")
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                
                y -= banner_height
                
            except Exception as e:
                logger.error(f"❌ Banner error: {e}")
                # Don't subtract from y if banner fails - no empty space
        
        # If no banner, we're at full height - no wasted space
        
        # ============================================
        # HEADER SECTION - Title, Date, Logo
        # ============================================
        header_padding = 10*mm
        
        # Gold bar
        c.setFillColor(accent)
        c.rect(0, y - 3*mm, width, 3*mm, fill=1, stroke=0)
        
        y -= 3*mm
        
        # Title (LEFT)
        c.setFont("Helvetica-Bold", 22)
        c.setFillColor(primary)
        event_name = event.evnt_name if len(event.evnt_name) <= 40 else event.evnt_name[:37] + "..."
        c.drawString(header_padding, y - 12*mm, event_name)
        
        # Date (LEFT)
        c.setFont("Helvetica", 9)
        c.setFillColor(secondary)
        date_start = event.evnt_start.strftime('%d %b %Y')
        date_end = event.evnt_end.strftime('%d %b %Y')
        date_str = f"{date_start} • {date_end}"
        c.drawString(header_padding, y - 17*mm, date_str)
        
        # Logo (RIGHT, same row - parallel to title/date)
        if client_logo:
            try:
                logo_size = 16*mm  # Reduced from 22mm to match preview
                logo_x = width - logo_size - header_padding  # Right side with padding
                logo_y = y - 5*mm - logo_size  # Aligned with title height
                
                # Draw background box (filled with page background color)
                c.setFillColor(bg)
                c.rect(logo_x - 0.5*mm, logo_y - 0.5*mm, logo_size + 1*mm, logo_size + 1*mm, fill=1, stroke=0)
                
                tmp_logo = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                client_logo.save(tmp_logo.name, format="PNG")
                tmp_logo_path = tmp_logo.name
                tmp_logo.close()
                
                try:
                    c.drawImage(tmp_logo_path, logo_x, logo_y, width=logo_size, height=logo_size, preserveAspectRatio=True)
                    logger.info(f"✅ Logo small fixed box")
                finally:
                    if os.path.exists(tmp_logo_path):
                        os.remove(tmp_logo_path)
            except Exception as e:
                logger.error(f"❌ Logo error: {e}")
        
        # Divider (moved down)
        c.setStrokeColor(accent)
        c.setLineWidth(0.5)
        c.line(header_padding, y - 24*mm, width - header_padding, y - 24*mm)
        
        y -= 25*mm  # Adjusted to match new divider position
        
        # ============================================
        # QR SECTION
        # ============================================
        qr_size = 95*mm  # Increased from 85mm
        qr_x = (width - qr_size) / 2
        
        qr_section_top = y
        details_start = 45*mm
        qr_section_height = qr_section_top - details_start
        
        qr_y = details_start + (qr_section_height - qr_size) / 2
        
        # QR background
        c.setFillColor(detail_bg)
        c.rect(qr_x - 3*mm, qr_y - 3*mm, qr_size + 6*mm, qr_size + 6*mm, fill=1, stroke=0)
        
        # QR border
        c.setStrokeColor(accent)
        c.setLineWidth(2)
        c.rect(qr_x - 3*mm, qr_y - 3*mm, qr_size + 6*mm, qr_size + 6*mm, fill=0, stroke=1)
        
        # QR image
        tmp_qr = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        qr_image.save(tmp_qr.name, format="PNG")
        tmp_qr_path = tmp_qr.name
        tmp_qr.close()
        
        try:
            c.drawImage(tmp_qr_path, qr_x, qr_y, width=qr_size, height=qr_size, preserveAspectRatio=True)
        finally:
            if os.path.exists(tmp_qr_path):
                os.remove(tmp_qr_path)
        
        # QR text
        c.setFont("Helvetica", 9)
        c.setFillColor(secondary)
        c.drawCentredString(width/2, qr_y - 8*mm, "Scan to view event photos")
        
        # ============================================
        # DETAILS SECTION
        # ============================================
        details_y = 40*mm
        
        if contact or venue or website:
            # Divider
            c.setStrokeColor(accent)
            c.setLineWidth(0.5)
            c.line(header_padding, details_y + 2*mm, width - header_padding, details_y + 2*mm)
            
            details_y -= 8*mm
            
            left_x = header_padding
            right_x = width/2 + 5*mm
            
            col_y = details_y
            
            # LEFT: Contact + Venue
            if contact:
                c.setFont("Helvetica-Bold", 9)
                c.setFillColor(accent)
                c.drawString(left_x, col_y, "CONTACT")
                
                c.setFont("Helvetica", 9)
                c.setFillColor(primary)
                c.drawString(left_x, col_y - 4*mm, contact)
                
                col_y -= 11*mm
            
            if venue:
                c.setFont("Helvetica-Bold", 9)
                c.setFillColor(accent)
                c.drawString(left_x, col_y, "VENUE")
                
                c.setFont("Helvetica", 9)
                c.setFillColor(primary)
                venue_text = venue if len(venue) <= 35 else venue[:32] + "..."
                c.drawString(left_x, col_y - 4*mm, venue_text)
            
            # RIGHT: Website
            if website:
                right_col_y = details_y
                c.setFont("Helvetica-Bold", 9)
                c.setFillColor(accent)
                c.drawString(right_x, right_col_y, "WEBSITE")
                
                c.setFont("Helvetica", 9)
                c.setFillColor(primary)
                website_text = website if len(website) <= 35 else website[:32] + "..."
                c.drawString(right_x, right_col_y - 4*mm, website_text)
        
        # ============================================
        # FOOTER BAR
        # ============================================
        c.setFillColor(accent)
        c.rect(header_padding, 8*mm, width - 2*header_padding, 2.5*mm, fill=1, stroke=0)
        
        # Add evokemoments logo to right bottom
        try:
            # SELECT LOGO BASED ON THEME
            if design_option == "light":
                logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'logos', 'P2c-logo-for-website.png')
                bg_color = (255, 250, 243)  # #fffaf3
            else:
                logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'logos', 'p2c_reverse_logo.png')
                bg_color = (59, 47, 42)  # #3b2f2a
            
            if os.path.exists(logo_path):
                footer_logo_size = 18*mm
                footer_logo_x = width - footer_logo_size - 8*mm
                footer_logo_y = 9*mm
                
                tmp_footer_logo = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                footer_logo_img = Image.open(logo_path).convert("RGBA")
                
                # Create new image with matching background
                bg_img = Image.new("RGB", footer_logo_img.size, bg_color)
                bg_img.paste(footer_logo_img, (0, 0), footer_logo_img)
                
                bg_img.save(tmp_footer_logo.name, format="PNG")
                tmp_footer_logo_path = tmp_footer_logo.name
                
                try:
                    c.drawImage(tmp_footer_logo_path, footer_logo_x, footer_logo_y, width=footer_logo_size, height=footer_logo_size, preserveAspectRatio=True)
                    logger.info(f"✅ evokemements logo added - industry size")
                finally:
                    if os.path.exists(tmp_footer_logo_path):
                        os.remove(tmp_footer_logo_path)
            else:
                logger.warning(f"⚠️ evokemoments logo not found: {logo_path}")
        except Exception as e:
            logger.error(f"❌ Error adding footer logo: {e}")
        
        c.save()
        return buffer


