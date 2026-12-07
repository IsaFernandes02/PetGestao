from django.urls import path
from django.views.generic import RedirectView

from core.crud import urls_do_recurso

from .views import recurso_doadores, recurso_movimentacoes, recurso_produtos

urlpatterns = (
    [path("", RedirectView.as_view(pattern_name="ajudapet_produtos_lista", permanent=False), name="ajudapet")]
    + urls_do_recurso(recurso_produtos, "produtos/")
    + urls_do_recurso(recurso_movimentacoes, "movimentacoes/")
    + urls_do_recurso(recurso_doadores, "doadores/")
)
