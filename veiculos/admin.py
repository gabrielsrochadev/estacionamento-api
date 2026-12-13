from django.contrib import admin

from .models import Cliente, Tarifa, Vaga, Veiculo


class VeiculoInline(admin.TabularInline):
    # mostra os veiculos dentro da tela do cliente e da vaga
    model = Veiculo
    extra = 0
    fields = ("placa", "modelo", "tipo", "tarifa", "no_patio", "entrada", "valor_pago")
    readonly_fields = ("entrada", "valor_pago")


@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    list_display = ("placa", "modelo", "tipo", "cliente", "vaga", "tarifa", "no_patio", "entrada", "valor_pago")
    list_filter = ("tipo", "no_patio", "tarifa")
    search_fields = ("placa", "modelo", "cliente__nome")


@admin.register(Vaga)
class VagaAdmin(admin.ModelAdmin):
    list_display = ("numero", "setor", "tipo", "ocupada")
    list_filter = ("setor", "tipo", "ocupada")
    search_fields = ("numero", "setor")
    inlines = [VeiculoInline]


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("nome", "cpf", "telefone", "mensalista")
    list_filter = ("mensalista",)
    search_fields = ("nome", "cpf")
    inlines = [VeiculoInline]


@admin.register(Tarifa)
class TarifaAdmin(admin.ModelAdmin):
    list_display = ("tipo_veiculo", "valor_hora", "tolerancia_min", "ativa")
    list_filter = ("ativa",)
    search_fields = ("tipo_veiculo",)
