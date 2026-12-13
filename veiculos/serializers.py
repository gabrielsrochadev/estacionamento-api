import re

from rest_framework import serializers

from .models import Veiculo


class VeiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Veiculo
        fields = [
            "id",
            "placa",
            "modelo",
            "cor",
            "tipo",
            "valor_hora",
            "no_patio",
            "entrada",
            "saida",
            "valor_pago",
        ]
        read_only_fields = ["id", "no_patio", "entrada", "saida", "valor_pago"]

    def validate_placa(self, value):
        # tira o traco e deixa maiusculo, ex: abc-1234 vira ABC1234
        placa = value.replace("-", "").upper().strip()
        # aceita o padrao antigo (ABC1234) e o Mercosul (ABC1D23)
        if not re.fullmatch(r"[A-Z]{3}[0-9][A-Z0-9][0-9]{2}", placa):
            raise serializers.ValidationError(
                "Placa inválida. Use o formato ABC1234 ou ABC1D23."
            )
        return placa

    def validate_valor_hora(self, value):
        if value <= 0:
            raise serializers.ValidationError("O valor da hora deve ser maior que zero.")
        return value

    def validate_modelo(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError("O modelo precisa ter pelo menos 2 caracteres.")
        return value.strip()
