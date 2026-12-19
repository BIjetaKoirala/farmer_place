from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("market-prices/", views.market_prices, name="market_prices"),
    path("api/price-tip/", views.price_tip, name="price_tip"),
    path("farm/<int:user_id>/", views.farm_detail, name="farm_detail"),
    path("farm/<int:user_id>/review/", views.review_create, name="review_create"),
    path("produce/new/", views.produce_create, name="produce_create"),
    path("produce/<int:pk>/", views.produce_detail, name="produce_detail"),
    path("produce/<int:pk>/edit/", views.produce_edit, name="produce_edit"),
    path("produce/<int:pk>/delete/", views.produce_delete, name="produce_delete"),
]