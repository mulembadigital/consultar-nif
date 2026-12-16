from django.db import models


class ConsultaNif(models.Model):
    """Registo de cada consulta de NIF (sucesso, inexistente ou indisponibilidade)."""

    nif = models.CharField("NIF", max_length=15, db_index=True)
    nome = models.CharField("Nome", max_length=255, blank=True)
    tipo = models.CharField("Tipo", max_length=80, blank=True)
    estado = models.CharField("Estado", max_length=60, blank=True)
    regime_iva = models.CharField("Regime de IVA", max_length=120, blank=True)
    residencia_fiscal = models.CharField("Residência fiscal", max_length=60, blank=True)
    inadimplente = models.CharField("Inadimplente", max_length=10, blank=True)
    encontrado = models.BooleanField(default=False)
    from_cache = models.BooleanField(default=False)
    provider = models.CharField("Fonte", max_length=40, blank=True)
    erro = models.CharField("Erro", max_length=255, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "consulta de NIF"
        verbose_name_plural = "consultas de NIF"

    def __str__(self):
        return f"{self.nif} — {'encontrado' if self.encontrado else 'sem resultado'}"
