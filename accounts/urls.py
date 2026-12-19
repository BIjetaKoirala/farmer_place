from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("forgot-password/", views.forgot_password, name="forgot_password"),
    path("reset-password/", views.reset_password, name="reset_password"),
    path("profile/", views.profile_edit, name="profile_edit"),
    path("notifications/", views.notification_list, name="notification_list"),
    path("notifications/read-all/", views.notification_mark_all, name="notification_mark_all"),
    path("notifications/<int:pk>/", views.notification_open, name="notification_open"),
    path("inbox/", views.inbox, name="inbox"),
    path("inbox/<int:user_id>/", views.thread, name="thread"),
]