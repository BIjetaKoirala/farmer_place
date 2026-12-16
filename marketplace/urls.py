from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("farm/<int:user_id>/", views.farm_detail, name="farm_detail"),
    path("produce/new/", views.produce_create, name="produce_create"),
    path("produce/<int:pk>/", views.produce_detail, name="produce_detail"),
]