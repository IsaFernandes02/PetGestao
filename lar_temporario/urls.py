from core.crud import urls_do_recurso

from .views import recurso_acolhimentos, recurso_lares

urlpatterns = urls_do_recurso(recurso_acolhimentos, "acolhimentos/") + urls_do_recurso(recurso_lares)
