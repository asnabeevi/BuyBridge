from django.contrib import admin
from django.utils import timezone

from .models import Product, ProductImage, ProductUpdateRequest


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "vendor", "price", "stock")
    search_fields = ("name", "vendor__business_name", "vendor__user__username")


@admin.action(description="Approve selected update requests")
def approve_updates(modeladmin, request, queryset):
    for update in queryset.filter(status="pending"):
        product = update.product
        for field in ("name", "description", "price", "stock"):
            value = getattr(update, field)
            if value is not None:
                setattr(product, field, value)
        product.save()
        if update.images.exists():
            ProductImage.objects.filter(product=product).delete()
            for image in update.images.all().order_by("-is_cover", "id"):
                ProductImage.objects.create(
                    product=product,
                    image=image.image,
                    is_cover=image.is_cover,
                )
        update.status = "approved"
        update.reviewed_at = timezone.now()
        update.reviewed_by = request.user
        update.save()


@admin.action(description="Reject selected update requests")
def reject_updates(modeladmin, request, queryset):
    queryset.filter(status="pending").update(status="rejected", reviewed_at=timezone.now(), reviewed_by=request.user)


@admin.register(ProductUpdateRequest)
class ProductUpdateRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "requested_by", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("product__name", "requested_by__username")
    actions = [approve_updates, reject_updates]
