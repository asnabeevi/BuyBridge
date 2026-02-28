from rest_framework import serializers

from .models import VendorProfile


class VendorProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = VendorProfile
        fields = ["id", "user", "username", "business_name", "address", "approved"]
        read_only_fields = ["id", "user", "username", "approved"]
