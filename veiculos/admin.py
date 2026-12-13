from django.contrib import admin

from .models import Veiculo


@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    list_display = ("placa", "modelo", "tipo", "no_patio", "entrada", "saida", "valor_pago")
    list_filter = ("tipo", "no_patio")
    search_fields = ("placa", "modelo")
