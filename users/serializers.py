from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from rest_framework import serializers

from .models import PasswordResetOTP

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Expose public user fields to the client (no password)."""
    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "phone", "first_name", "last_name"]


class RegisterSerializer(serializers.ModelSerializer):
    """Registration payload; sets password securely."""
    password = serializers.CharField(write_only=True)
    role = serializers.ChoiceField(choices=User.ROLE_CHOICES, default="customer")

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "role", "phone"]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class PasswordResetRequestSerializer(serializers.Serializer):
    """Validate phone number before sending OTP."""
    phone = serializers.CharField(max_length=15)

    def validate_phone(self, value):
        if not User.objects.filter(phone=value).exists():
            raise serializers.ValidationError("No user found with this phone number.")
        return value


class PasswordResetVerifySerializer(serializers.Serializer):
    """Verify OTP and allow setting a new password."""
    phone = serializers.CharField(max_length=15)
    code = serializers.CharField(max_length=6)
    new_password = serializers.CharField(min_length=6)

    def validate(self, attrs):
        # Confirm user exists and OTP matches hashed code.
        phone = attrs.get("phone")
        code = attrs.get("code")

        user = User.objects.filter(phone=phone).first()
        if not user:
            raise serializers.ValidationError("No user found with this phone number.")

        otp = PasswordResetOTP.objects.filter(user=user, phone=phone, is_used=False).order_by("-created_at").first()
        if not otp or not check_password(code, otp.code_hash):
            raise serializers.ValidationError("Invalid or expired OTP.")

        attrs["user"] = user
        attrs["otp"] = otp
        return attrs
