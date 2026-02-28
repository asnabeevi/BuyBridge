from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import TemplateView
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/users/", include("users.urls")),
    path("api/vendors/", include("vendors.urls")),
    path("api/products/", include("products.urls")),
    path("api/cart/", include("cart.urls")),
    path("api/orders/", include("orders.urls")),
    path("api/payments/", include("payments.urls")),
    path("api/reviews/", include("reviews.urls")),
    path(
        "logo192.png",
        serve,
        {"document_root": settings.BASE_DIR / "frontend" / "build", "path": "logo192.png"},
    ),
    path(
        "logo512.png",
        serve,
        {"document_root": settings.BASE_DIR / "frontend" / "build", "path": "logo512.png"},
    ),
    path(
        "favicon.ico",
        serve,
        {"document_root": settings.BASE_DIR / "frontend" / "build", "path": "favicon.ico"},
    ),
    path(
        "robots.txt",
        serve,
        {"document_root": settings.BASE_DIR / "frontend" / "build", "path": "robots.txt"},
    ),
    path("manifest.json", TemplateView.as_view(template_name="manifest.json", content_type="application/json")),
    re_path(r"^(?!api/|admin/|static/|media/).*$", TemplateView.as_view(template_name="index.html")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
