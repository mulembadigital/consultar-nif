from django.contrib import admin

from .models import ConsultaNif


@admin.register(ConsultaNif)
class ConsultaNifAdmin(admin.ModelAdmin):
    list_display = ("nif", "nome", "tipo", "estado", "encontrado", "from_cache", "provider", "criado_em")
    list_filter = ("encontrado", "from_cache", "provider", "estado")
    search_fields = ("nif", "nome")
    readonly_fields = ("criado_em",)
    date_hierarchy = "criado_em"
