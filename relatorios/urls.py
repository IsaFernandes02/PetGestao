from django.urls import path

from . import views

urlpatterns = [
    path("", views.saude, name="relatorio_saude"),
    path("saude/", views.saude),
    path("saude/csv/", views.saude_csv, name="relatorio_saude_csv"),
]
