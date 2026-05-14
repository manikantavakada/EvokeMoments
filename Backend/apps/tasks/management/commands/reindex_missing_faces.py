# apps/tasks/management/commands/reindex_missing_faces.py
from django.core.management.base import BaseCommand
from apps.photos.models import Photos
from apps.tasks.tasks import index_photo_to_collection

class Command(BaseCommand):
    def handle(self, *args, **options):
        broken = Photos.objects.filter(faces__isnull=True, phot_status='INDEXED')
        self.stdout.write(f"Found {broken.count()} photos to re-index...")
        for photo in broken:
            index_photo_to_collection.delay(photo.phot_id)
        self.stdout.write("Re-indexing started!")
        
# python manage.py reindex_missing_faces