from django.contrib import admin
from django.urls import include, path

handler403 = "src.core.views.error_403"
handler404 = "src.core.views.error_404"
handler500 = "src.core.views.error_500"

urlpatterns = [
    path("", include("src.core.urls")),
    path("cuenta/", include("src.accounts.urls")),
    path("pacientes/", include("src.patients.urls")),
    path("estudios/", include("src.studies.urls")),
    path("informes/", include("src.reports.urls")),
    path("admin/", admin.site.urls),
]
