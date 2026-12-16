"""Leituras para o domínio de consulta de NIF."""
from django.conf import settings

from .models import ConsultaNif


def listar_consultas_recentes(limite: int | None = None):
    limite = limite or settings.NIF_RECENTES_LIMITE
    return ConsultaNif.objects.all()[:limite]
