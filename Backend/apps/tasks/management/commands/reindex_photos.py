# Run in Django shell or management command
from your_app.models import Photos
from your_app.tasks import index_photo_and_save_faces

missing_photos = Photos.objects.filter(faces__isnull=True)  # Photos without any Faces records

for photo in missing_photos:
    index_photo_and_save_faces.delay(photo.phot_id)
    print(f"Queued re-index for photo {photo.phot_id}")