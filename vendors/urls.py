from django.urls import path

from .views import VendorProfileDetailView, VendorProfileListCreateView

urlpatterns = [
    path("", VendorProfileListCreateView.as_view(), name="vendor-list-create"),
    path("<int:pk>/", VendorProfileDetailView.as_view(), name="vendor-detail"),
]
