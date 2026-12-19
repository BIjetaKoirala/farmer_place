from django.urls import path

from . import dashboard, views

urlpatterns = [
    path("cart/", views.cart_detail, name="cart"),
    path("cart/add/<int:pk>/", views.cart_add, name="cart_add"),
    path("cart/update/<int:pk>/", views.cart_update, name="cart_update"),
    path("cart/remove/<int:pk>/", views.cart_remove, name="cart_remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("my-orders/", views.order_list, name="order_list"),
    path("my-orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("my-orders/<int:pk>/invoice/", views.order_invoice, name="order_invoice"),
    path("my-orders/<int:pk>/cancel/", views.order_cancel, name="order_cancel"),
    path("dashboard/", dashboard.farmer_dashboard, name="farmer_dashboard"),
    path("dashboard/order/<int:pk>/status/", dashboard.order_update_status, name="order_update_status"),
]