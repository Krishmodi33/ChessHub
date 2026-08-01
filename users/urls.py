from django.urls import path
from . import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("api/token/", views.obtain_jwt_token, name="token_obtain"),
    path("api/me/", views.jwt_me, name="jwt_me"),
]