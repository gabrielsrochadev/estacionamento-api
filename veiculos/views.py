import math
from decimal import Decimal

from django.db.models import Count, Sum
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.response import Response

from .models import Cliente, Tarifa, Vaga, Veiculo
from .serializers import (
    ClienteSerializer,
    TarifaSerializer,
    VagaSerializer,
    VeiculoSerializer,
)


class ProtegidoMixin:
    """Devolve 409 em vez de 500 quando tenta apagar um registro em uso."""

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"erro": "Não é possível apagar: existem veículos que usam este registro."},
                status=status.HTTP_409_CONFLICT,
            )


class VagaViewSet(viewsets.ModelViewSet):
    queryset = Vaga.objects.all()
    serializer_class = VagaSerializer

    def destroy(self, request, *args, **kwargs):
        vaga = self.get_object()
        # a FK e SET_NULL, mas nao faz sentido apagar uma vaga com carro dentro
        if vaga.ocupada:
            return Response(
                {"erro": "Não é possível apagar uma vaga ocupada."},
                status=status.HTTP_409_CONFLICT,
            )
        return super().destroy(request, *args, **kwargs)

    def get_queryset(self):
        queryset = Vaga.objects.all()
        ocupada = self.request.query_params.get("ocupada")
        if ocupada is not None:
            queryset = queryset.filter(ocupada=ocupada.lower() == "true")
        return queryset


class ClienteViewSet(viewsets.ModelViewSet):
    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer

    def get_queryset(self):
        queryset = Cliente.objects.all()
        mensalista = self.request.query_params.get("mensalista")
        if mensalista is not None:
            queryset = queryset.filter(mensalista=mensalista.lower() == "true")
        return queryset


class TarifaViewSet(ProtegidoMixin, viewsets.ModelViewSet):
    queryset = Tarifa.objects.all()
    serializer_class = TarifaSerializer


class VeiculoViewSet(viewsets.ModelViewSet):
    queryset = Veiculo.objects.all()
    serializer_class = VeiculoSerializer

    def get_queryset(self):
        # select_related busca a vaga, o cliente e a tarifa na mesma consulta
        queryset = Veiculo.objects.select_related("vaga", "cliente", "tarifa")

        # filtros pela query string, ex: /api/veiculos/?no_patio=true&tipo=moto
        no_patio = self.request.query_params.get("no_patio")
        tipo = self.request.query_params.get("tipo")
        # filtros pelos relacionamentos, ex: /api/veiculos/?cliente=1
        vaga = self.request.query_params.get("vaga")
        cliente = self.request.query_params.get("cliente")
        tarifa = self.request.query_params.get("tarifa")

        if no_patio is not None:
            queryset = queryset.filter(no_patio=no_patio.lower() == "true")
        if tipo:
            queryset = queryset.filter(tipo=tipo)
        if vaga:
            queryset = queryset.filter(vaga_id=vaga)
        if cliente:
            queryset = queryset.filter(cliente_id=cliente)
        if tarifa:
            queryset = queryset.filter(tarifa_id=tarifa)

        return queryset

    def perform_destroy(self, instance):
        # se o veiculo ainda estava no patio, a vaga fica livre
        if instance.no_patio and instance.vaga:
            instance.vaga.ocupada = False
            instance.vaga.save()
        instance.delete()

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
        tarifa = veiculo.tarifa

        if veiculo.cliente and veiculo.cliente.mensalista:
            # mensalista ja paga por mes
            valor = Decimal("0.00")
        elif minutos <= tarifa.tolerancia_min:
            # saiu dentro da tolerancia, nao paga
            valor = Decimal("0.00")
        else:
            # cobra por hora comecada, com no minimo 1 hora
            horas = max(1, math.ceil(minutos / 60))
            valor = tarifa.valor_hora * Decimal(horas)

        veiculo.saida = agora
        veiculo.valor_pago = valor
        veiculo.no_patio = False
        veiculo.save()

        if veiculo.vaga:
            veiculo.vaga.ocupada = False
            veiculo.vaga.save()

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

    # annotate: conta os veiculos e soma o faturamento de cada tarifa
    por_tarifa = []
    tarifas = Tarifa.objects.annotate(
        total_veiculos=Count("veiculos"),
        faturamento=Sum("veiculos__valor_pago"),
    )
    for tarifa in tarifas:
        por_tarifa.append(
            {
                "tarifa": tarifa.tipo_veiculo,
                "total_veiculos": tarifa.total_veiculos,
                "faturamento": tarifa.faturamento or 0,
            }
        )

    dados = {
        "total_veiculos": total,
        "no_patio": no_patio,
        "ja_sairam": total - no_patio,
        "no_patio_por_tipo": por_tipo,
        "vagas_livres": Vaga.objects.filter(ocupada=False).count(),
        "faturamento_total": faturamento,
        "por_tarifa": por_tarifa,
    }
    return Response(dados)
