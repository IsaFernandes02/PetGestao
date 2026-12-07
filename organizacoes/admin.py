from django.contrib import admin

from .models import Organizacao


@admin.register(Organizacao)
class OrganizacaoAdmin(admin.ModelAdmin):
    list_display = ("nome", "tipo", "cidade", "estado", "criado_em")
    search_fields = ("nome", "cnpj")
    readonly_fields = ("codigo_convite",)
