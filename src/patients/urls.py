from django.urls import path

from src.patients import views

app_name = "patients"

urlpatterns = [
    path("", views.patient_list, name="list"),
    path("nuevo/", views.patient_create, name="create"),
    path("mi-historial/", views.portal_history, name="portal_history"),
    path("mis-datos/", views.portal_profile, name="portal_profile"),
    path("<str:cedula>/", views.patient_detail, name="detail"),
    path("<str:cedula>/editar/", views.patient_edit, name="edit"),
    path("<str:cedula>/acceso/", views.patient_portal_access, name="portal_access"),
]
