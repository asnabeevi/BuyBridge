from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import RetrieveAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from products.models import Product
from .models import Cart, CartItem
from .serializers import CartItemSerializer, CartSerializer


class CartView(RetrieveAPIView):
    """Fetch the current user's cart (create if missing)."""
    serializer_class = CartSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        return cart


class CartItemCreateView(APIView):
    """Add items to cart; increments quantity if item exists."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)

        product_id = request.data.get("product")
        quantity = int(request.data.get("quantity", 1))

        if not product_id:
            raise ValidationError("'product' is required.")
        if quantity < 1:
            raise ValidationError("Quantity must be at least 1.")

        product = Product.objects.filter(id=product_id).first()
        if not product:
            return Response({"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        if product.stock <= 0:
            raise ValidationError("Product is out of stock.")

        existing_item = CartItem.objects.filter(cart=cart, product_id=product_id).first()
        if existing_item:
            new_quantity = existing_item.quantity + quantity
            if new_quantity > product.stock:
                raise ValidationError(f"Only {product.stock} item(s) available.")
            existing_item.quantity = new_quantity
            existing_item.save(update_fields=["quantity"])
            cart_item = existing_item
        else:
            if quantity > product.stock:
                raise ValidationError(f"Only {product.stock} item(s) available.")
            cart_item = CartItem.objects.create(cart=cart, product_id=product_id, quantity=quantity)

        serializer = CartItemSerializer(cart_item)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CartItemDetailView(APIView):
    """Update quantity or remove a specific cart item."""
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        item = CartItem.objects.select_related("cart", "product").filter(pk=pk).first()
        if not item:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        if item.cart.user_id != request.user.id:
            raise PermissionDenied("You can only update your own cart items.")

        quantity = int(request.data.get("quantity", 1))
        if quantity < 1:
            raise ValidationError("Quantity must be at least 1.")
        if item.product.stock <= 0:
            raise ValidationError("Product is out of stock.")
        if quantity > item.product.stock:
            raise ValidationError(f"Only {item.product.stock} item(s) available.")

        item.quantity = quantity
        item.save(update_fields=["quantity"])
        return Response(CartItemSerializer(item).data)

    def delete(self, request, pk):
        item = CartItem.objects.select_related("cart").filter(pk=pk).first()
        if not item:
            return Response(status=status.HTTP_204_NO_CONTENT)
        if item.cart.user_id != request.user.id:
            raise PermissionDenied("You can only delete your own cart items.")
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
