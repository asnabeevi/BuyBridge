from datetime import timedelta
import secrets

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from .models import PasswordResetOTP
from .serializers import (
    PasswordResetRequestSerializer,
    PasswordResetVerifySerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterView(generics.CreateAPIView):
    """Public registration endpoint."""
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "register"


class MeView(generics.RetrieveAPIView):
    """Return current authenticated user's profile."""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_object())
        return Response(serializer.data)


class PasswordResetRequestView(generics.GenericAPIView):
    """Send OTP to a phone number (debug returns OTP)."""
    serializer_class = PasswordResetRequestSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone"]
        user = self.get_user_model().objects.filter(phone=phone).first()

        # Generate a 6-digit OTP and store only its hash.
        code = f"{secrets.randbelow(1000000):06d}"
        PasswordResetOTP.objects.create(user=user, phone=phone, code_hash=make_password(code))

        payload = {"detail": "OTP sent to phone number."}
        if settings.DEBUG:
            payload["otp"] = code
        return Response(payload, status=status.HTTP_201_CREATED)

    def get_user_model(self):
        from django.contrib.auth import get_user_model

        return get_user_model()


class PasswordResetVerifyView(generics.GenericAPIView):
    """Verify OTP and set new password."""
    serializer_class = PasswordResetVerifySerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        otp = serializer.validated_data["otp"]

        # OTP expires after 10 minutes.
        if otp.created_at < timezone.now() - timedelta(minutes=10):
            return Response({"detail": "OTP expired."}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        otp.is_used = True
        otp.save(update_fields=["is_used"])

        return Response({"detail": "Password reset successful."})
