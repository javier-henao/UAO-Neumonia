from django.urls import path

from src.studies import views

app_name = "studies"

urlpatterns = [
    path("nuevo/", views.study_create, name="create"),
    path("<uuid:pk>/", views.study_detail, name="detail"),
    path("<uuid:pk>/publicar/", views.study_publish, name="publish"),
    path("<uuid:pk>/imagen/", views.study_file, {"kind": "original"}, name="original_image"),
    path("<uuid:pk>/mapa/", views.study_file, {"kind": "heatmap"}, name="heatmap_image"),
]
