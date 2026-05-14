from rest_framework import serializers
from .models import *


class UsersSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventUser
        fields = '__all__'

class EventsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Events
        fields = '__all__'

class PhotosSerializer(serializers.ModelSerializer):
    phot_evnt = EventsSerializer(source="phot_evnt_id", read_only=True)
    class Meta:
        model = Photos
        fields = '__all__'

class FacesSerializer(serializers.ModelSerializer):
    face_phot = PhotosSerializer(source="face_phot_id", read_only=True)

    class Meta:
        model = Faces
        fields = '__all__'

class UserFaceMappingSerializer(serializers.ModelSerializer):
    user_details = UsersSerializer(source="ufmp_user_id", read_only=True)
    face_details = FacesSerializer(source="ufmp_face_id", read_only=True)

    class Meta:
        model = UserFaceMappings
        fields = '__all__'

class EventsWithPhotosSerializer(serializers.ModelSerializer):
    photos = PhotosSerializer(source='photos_set', many=True, read_only=True)

    class Meta:
        model = Events
        fields = '__all__'

class EventUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventUser
        fields = '__all__'