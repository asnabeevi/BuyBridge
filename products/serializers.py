from rest_framework import serializers

from .models import Product, ProductImage, ProductUpdateRequest


class ProductImageSerializer(serializers.ModelSerializer):
    """Expose product image URLs and cover flag to the client."""
    class Meta:
        model = ProductImage
        fields = ["id", "image", "is_cover"]


class ProductSerializer(serializers.ModelSerializer):
    """Product payload for list/detail views, including ratings and images."""
    vendor_business_name = serializers.CharField(source="vendor.business_name", read_only=True)
    pending_update = serializers.SerializerMethodField()
    is_out_of_stock = serializers.SerializerMethodField()
    images = serializers.SerializerMethodField()
    cover_image = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "vendor",
            "vendor_business_name",
            "name",
            "description",
            "price",
            "stock",
            "image",
            "pending_update",
            "is_out_of_stock",
            "images",
            "cover_image",
            "average_rating",
            "review_count",
        ]
        read_only_fields = ["id", "vendor", "vendor_business_name"]

    def get_pending_update(self, obj):
        # True if a vendor has an edit request waiting for admin approval.
        return obj.update_requests.filter(status="pending").exists()

    def get_is_out_of_stock(self, obj):
        # True when stock is zero or below for UI display.
        return (obj.stock or 0) <= 0

    def get_images(self, obj):
        # Return images with cover first for carousel display.
        images = obj.images.all().order_by("-is_cover", "id")
        return ProductImageSerializer(images, many=True, context=self.context).data

    def get_cover_image(self, obj):
        # Fallback to first image if no explicit cover.
        cover = obj.images.filter(is_cover=True).first() or obj.images.first()
        if not cover:
            return None
        return ProductImageSerializer(cover, context=self.context).data

    def get_average_rating(self, obj):
        # Value from annotate(); default to 0 for unrated items.
        return float(getattr(obj, "average_rating", 0) or 0)

    def get_review_count(self, obj):
        # Value from annotate(); default to 0 for unrated items.
        return int(getattr(obj, "review_count", 0) or 0)
