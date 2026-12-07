from django.urls import path

from src.reports import views

app_name = "reports"

urlpatterns = [
    path("", views.report_list, name="list"),
    path("<uuid:pk>/generar/", views.report_generate, name="generate"),
    path("<uuid:pk>/<int:version>/", views.report_download, name="download"),
    path("<uuid:pk>/<int:version>/correo/", views.report_email, name="email"),
]
