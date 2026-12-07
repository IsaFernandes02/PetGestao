from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("animais", views.AnimalViewSet, basename="animal")
router.register("registros-saude", views.RegistroSaudeViewSet, basename="registro-saude")
router.register("organizacoes", views.OrganizacaoViewSet, basename="organizacao")
router.register("voluntarios", views.VoluntarioViewSet, basename="voluntario")
router.register("lares-temporarios", views.LarTemporarioViewSet, basename="lar-temporario")
router.register("acolhimentos", views.AcolhimentoViewSet, basename="acolhimento")

urlpatterns = [
    path("eu/", views.eu, name="api-eu"),
    path("cep/<str:cep>/", views.buscar_cep, name="api-cep"),
    path("", include(router.urls)),
]
