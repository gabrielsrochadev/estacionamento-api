from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ClienteViewSet, TarifaViewSet, VagaViewSet, VeiculoViewSet, resumo

router = DefaultRouter()
router.register("veiculos", VeiculoViewSet)
router.register("vagas", VagaViewSet)
router.register("clientes", ClienteViewSet)
router.register("tarifas", TarifaViewSet)

urlpatterns = [
    # tem que vir antes do router, senao "resumo" e tratado como id
    path("veiculos/resumo/", resumo, name="veiculos-resumo"),
    path("", include(router.urls)),
]
