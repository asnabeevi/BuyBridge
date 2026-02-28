# Product API endpoints: list/search/sort, create, retrieve, update with admin approval.
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from django.db import models
from django.db.models import Avg, Count

from vendors.models import VendorProfile

from .models import Product, ProductImage, ProductUpdateRequest, ProductUpdateRequestImage
from .serializers import ProductSerializer


class ProductListCreateView(generics.ListCreateAPIView):
    """List products publicly; allow authenticated vendors to create products."""
    serializer_class = ProductSerializer

    def get_queryset(self):
        # Base queryset with vendor info and rating aggregates for UI display.
        queryset = (
            Product.objects.select_related("vendor", "vendor__user")
            .annotate(average_rating=Avg("review__rating"), review_count=Count("review"))
            .all()
            .order_by("-id")
        )
        # Optional filters and sorting for search/sort UI.
        vendor_id = self.request.query_params.get("vendor")
        if vendor_id:
            queryset = queryset.filter(vendor_id=vendor_id)
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search)
                | models.Q(description__icontains=search)
                | models.Q(vendor__business_name__icontains=search)
            )
        sort = self.request.query_params.get("sort")
        if sort == "price_asc":
            queryset = queryset.order_by("price")
        elif sort == "price_desc":
            queryset = queryset.order_by("-price")
        elif sort == "stock_desc":
            queryset = queryset.order_by("-stock")
        elif sort == "stock_asc":
            queryset = queryset.order_by("stock")
        return queryset

    def get_permissions(self):
        # Anyone can browse; only authenticated users can create products.
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        # Enforce vendor profile existence before product creation.
        try:
            vendor_profile = self.request.user.vendorprofile
        except VendorProfile.DoesNotExist as exc:
            raise ValidationError("Create a vendor profile before adding products.") from exc
        serializer.save(vendor=vendor_profile)

    def create(self, request, *args, **kwargs):
        # Create product with up to 3 images (first image becomes cover).
        images = request.FILES.getlist("images")
        if images and len(images) > 3:
            return Response({"detail": "You can upload up to 3 images."}, status=status.HTTP_400_BAD_REQUEST)

        data = request.data.copy()
        if "images" in data:
            data.pop("images")

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        product = serializer.instance

        if images:
            for index, image in enumerate(images):
                ProductImage.objects.create(product=product, image=image, is_cover=index == 0)

        headers = self.get_success_headers(serializer.data)
        return Response(ProductSerializer(product, context=self.get_serializer_context()).data, status=status.HTTP_201_CREATED, headers=headers)


class ProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve product detail; vendor edits are queued for admin approval."""
    queryset = (
        Product.objects.select_related("vendor", "vendor__user")
        .annotate(average_rating=Avg("review__rating"), review_count=Count("review"))
        .all()
    )
    serializer_class = ProductSerializer

    def get_permissions(self):
        # Read-only for everyone; write requires authentication.
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def perform_update(self, serializer):
        # Admins can update anything; vendors can update only their products.
        if serializer.instance.vendor.user_id != self.request.user.id and not self.request.user.is_staff:
            raise PermissionDenied("You can only update your own products.")
        serializer.save()

    def perform_destroy(self, instance):
        # Only the vendor who owns the product can delete it.
        if instance.vendor.user_id != self.request.user.id:
            raise PermissionDenied("You can only delete your own products.")
        instance.delete()

    def retrieve(self, request, *args, **kwargs):
        # Return product detail plus related products for the detail page.
        product = self.get_object()
        data = ProductSerializer(product, context=self.get_serializer_context()).data
        related = (
            Product.objects.filter(vendor_id=product.vendor_id)
            .exclude(id=product.id)
            .annotate(average_rating=Avg("review__rating"), review_count=Count("review"))
            .order_by("-id")[:4]
        )
        related_list = list(related)
        if len(related_list) < 4:
            more = (
                Product.objects.exclude(id=product.id)
                .exclude(id__in=[item.id for item in related_list])
                .annotate(average_rating=Avg("review__rating"), review_count=Count("review"))
                .order_by("-id")[: 4 - len(related_list)]
            )
            related_list = related_list + list(more)
        data["related"] = ProductSerializer(related_list, many=True, context=self.get_serializer_context()).data
        return Response(data)

    def update(self, request, *args, **kwargs):
        # Vendor updates are queued as approval requests; admins can update directly.
        product = self.get_object()
        if not request.user.is_authenticated:
            raise PermissionDenied("Authentication required.")

        images = request.FILES.getlist("images")
        if images and len(images) > 3:
            return Response({"detail": "You can upload up to 3 images."}, status=status.HTTP_400_BAD_REQUEST)

        data = request.data.copy()
        if "images" in data:
            data.pop("images")

        if request.user.is_staff:
            serializer = self.get_serializer(product, data=data, partial=True)
            serializer.is_valid(raise_exception=True)
            self.perform_update(serializer)
            if images:
                product.images.all().delete()
                for index, image in enumerate(images):
                    ProductImage.objects.create(product=product, image=image, is_cover=index == 0)
            return Response(serializer.data)

        if product.vendor.user_id != request.user.id:
            raise PermissionDenied("You can only update your own products.")

        serializer = self.get_serializer(product, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        if not serializer.validated_data and not images:
            return Response({"detail": "No changes submitted."}, status=status.HTTP_400_BAD_REQUEST)

        update_request = ProductUpdateRequest.objects.create(
            product=product,
            requested_by=request.user,
            **serializer.validated_data,
        )
        if images:
            for index, image in enumerate(images):
                ProductUpdateRequestImage.objects.create(
                    update_request=update_request,
                    image=image,
                    is_cover=index == 0,
                )

        return Response(
            {"detail": "Update request submitted for admin approval.", "request_id": update_request.id},
            status=status.HTTP_202_ACCEPTED,
        )
