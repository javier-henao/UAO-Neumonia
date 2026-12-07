from django.urls import path

from src.core import views

app_name = "core"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("panel/", views.dashboard, name="dashboard"),
    path("como-funciona/", views.about, name="about"),
    path("para-pacientes/", views.patients_info, name="patients_info"),
    path("privacidad/", views.privacy, name="privacy"),
    path("salud/", views.health, name="health"),
]
