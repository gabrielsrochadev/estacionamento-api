import math
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.response import Response

from .models import Veiculo
from .serializers import VeiculoSerializer


class VeiculoViewSet(viewsets.ModelViewSet):
    queryset = Veiculo.objects.all()
    serializer_class = VeiculoSerializer

    def get_queryset(self):
        queryset = Veiculo.objects.all()

        # filtros pela query string, ex: /api/veiculos/?no_patio=true&tipo=moto
        no_patio = self.request.query_params.get("no_patio")
        tipo = self.request.query_params.get("tipo")

        if no_patio is not None:
            queryset = queryset.filter(no_patio=no_patio.lower() == "true")
        if tipo:
            queryset = queryset.filter(tipo=tipo)

        return queryset

    @action(detail=True, methods=["post"])
    def registrar_saida(self, request, pk=None):
        veiculo = self.get_object()

        # regra de negocio: nao pode dar saida em um veiculo que ja saiu
        if not veiculo.no_patio:
            return Response(
                {"erro": "Este veículo já saiu do estacionamento."},
                status=status.HTTP_409_CONFLICT,
            )

        agora = timezone.now()
        minutos = (agora - veiculo.entrada).total_seconds() / 60

        # cobra por hora comecada, com no minimo 1 hora
        horas = max(1, math.ceil(minutos / 60))

        veiculo.saida = agora
        veiculo.valor_pago = veiculo.valor_hora * Decimal(horas)
        veiculo.no_patio = False
        veiculo.save()

        serializer = self.get_serializer(veiculo)
        return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(["GET"])
def resumo(request):
    total = Veiculo.objects.count()
    no_patio = Veiculo.objects.filter(no_patio=True).count()
    faturamento = Veiculo.objects.aggregate(total=Sum("valor_pago"))["total"] or 0

    por_tipo = {}
    for tipo, nome in Veiculo.TIPO_CHOICES:
        por_tipo[tipo] = Veiculo.objects.filter(tipo=tipo, no_patio=True).count()

    dados = {
        "total_veiculos": total,
        "no_patio": no_patio,
        "ja_sairam": total - no_patio,
        "no_patio_por_tipo": por_tipo,
        "faturamento_total": faturamento,
    }
    return Response(dados)
