from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from organizacoes.views import cep_json

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cep/", cep_json, name="cep"),
    path("animais/", include("animais.urls")),
    path("organizacoes/", include("organizacoes.urls")),
    path("petcare/", include("petcare.urls")),
    path("ajudapet/", include("ajudapet.urls")),
    path("voluntpet/", include("voluntpet.urls")),
    path("lar-temporario/", include("lar_temporario.urls")),
    path("relatorios/", include("relatorios.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
    path("api/", include("api.urls")),
    path("", include("contas.urls")),
]
