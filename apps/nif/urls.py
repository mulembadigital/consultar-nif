from django.urls import path

from .views.public import api_consulta_nif, consulta_view, healthz_view

app_name = "nif"

urlpatterns = [
    path("", consulta_view, name="consulta"),
    path("api/nif/<str:nif>/", api_consulta_nif, name="api_nif"),
    path("healthz/", healthz_view, name="healthz"),
]
