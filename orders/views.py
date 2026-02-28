from decimal import Decimal

from django.db import transaction
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from cart.models import CartItem

from .models import Order, OrderItem
from .serializers import OrderSerializer


class OrderListView(generics.ListAPIView):
    """List orders for the authenticated user."""
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by("-id")


class CreateOrderFromCartView(generics.GenericAPIView):
    """Create an order from the current cart and decrement stock atomically."""
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        # Transaction ensures stock + order are consistent.
        with transaction.atomic():
            cart_items = (
                CartItem.objects.select_related("cart", "product")
                .select_for_update()
                .filter(cart__user=request.user)
            )
            if not cart_items.exists():
                return Response({"detail": "Cart is empty."}, status=status.HTTP_400_BAD_REQUEST)

            total = Decimal("0.00")
            order = Order.objects.create(user=request.user, total_amount=total, status="Pending")

            for item in cart_items:
                product = item.product
                if product.stock < item.quantity:
                    raise ValidationError(f"Not enough stock for {product.name}.")
                product.stock -= item.quantity
                product.save(update_fields=["stock"])

                line_price = product.price
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=item.quantity,
                    price=line_price,
                )
                total += line_price * item.quantity

            order.total_amount = total
            order.save(update_fields=["total_amount"])
            cart_items.delete()

            return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
