from django.urls import path

from src.accounts import views

app_name = "accounts"

urlpatterns = [
    path("entrar/", views.AppLoginView.as_view(), name="login"),
    path("salir/", views.AppLogoutView.as_view(), name="logout"),
    path("perfil/", views.ProfileView.as_view(), name="profile"),
    path("clave/", views.AppPasswordChangeView.as_view(), name="password_change"),
]
