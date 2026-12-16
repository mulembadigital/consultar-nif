from django.urls import path

from .views.public import (
    api_consulta_nif,
    consulta_view,
    documentacao_view,
    healthz_view,
    llms_txt,
    robots_txt,
    sitemap_xml,
)

app_name = "nif"

urlpatterns = [
    path("", consulta_view, name="consulta"),
    path("documentacao/", documentacao_view, name="documentacao"),
    path("api/nif/<str:nif>/", api_consulta_nif, name="api_nif"),
    path("healthz/", healthz_view, name="healthz"),
    path("robots.txt", robots_txt, name="robots"),
    path("sitemap.xml", sitemap_xml, name="sitemap"),
    path("llms.txt", llms_txt, name="llms"),
]
