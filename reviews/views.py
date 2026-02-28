from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError

from orders.models import OrderItem

from .models import Review
from .serializers import ReviewSerializer


class ReviewListCreateView(generics.ListCreateAPIView):
    """List reviews for a product; allow only buyers to create reviews."""
    serializer_class = ReviewSerializer

    def get_queryset(self):
        # Optional product filter for product detail page.
        queryset = Review.objects.select_related("user", "product").all().order_by("-id")
        product_id = self.request.query_params.get("product")
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset

    def get_permissions(self):
        # Anyone can read; only authenticated users can post.
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        # Enforce "verified buyer" rule.
        product = serializer.validated_data["product"]
        has_bought = OrderItem.objects.filter(order__user=self.request.user, product=product).exists()
        if not has_bought:
            raise ValidationError("Only buyers can leave a review.")
        serializer.save(user=self.request.user)
