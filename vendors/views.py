from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied

from .models import VendorProfile
from .serializers import VendorProfileSerializer


class VendorProfileListCreateView(generics.ListCreateAPIView):
    """Public list of vendors; authenticated users can create their own profile."""
    queryset = VendorProfile.objects.select_related("user").all()
    serializer_class = VendorProfileSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        # Enforce one vendor profile per user.
        if hasattr(self.request.user, "vendorprofile"):
            raise PermissionDenied("Vendor profile already exists for this user.")
        serializer.save(user=self.request.user)


class VendorProfileDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Read vendor profiles publicly; restrict edits to the profile owner."""
    queryset = VendorProfile.objects.select_related("user").all()
    serializer_class = VendorProfileSerializer

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def perform_update(self, serializer):
        # Only the owning user can update.
        if serializer.instance.user_id != self.request.user.id:
            raise PermissionDenied("You can only update your own vendor profile.")
        serializer.save()

    def perform_destroy(self, instance):
        # Only the owning user can delete.
        if instance.user_id != self.request.user.id:
            raise PermissionDenied("You can only delete your own vendor profile.")
        instance.delete()
