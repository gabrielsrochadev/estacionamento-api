from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import VeiculoViewSet, resumo

router = DefaultRouter()
router.register("veiculos", VeiculoViewSet)

urlpatterns = [
    # tem que vir antes do router, senao "resumo" e tratado como id
    path("veiculos/resumo/", resumo, name="veiculos-resumo"),
    path("", include(router.urls)),
]
