from django.urls import path

from .views import CreateOrderFromCartView, OrderListView

urlpatterns = [
    path("", OrderListView.as_view(), name="order-list"),
    path("create-from-cart/", CreateOrderFromCartView.as_view(), name="order-create-from-cart"),
]
