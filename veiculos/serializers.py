import re

from rest_framework import serializers

from .models import Cliente, Tarifa, Vaga, Veiculo


class VagaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vaga
        fields = ["id", "numero", "setor", "tipo", "ocupada"]
        # ocupada e controlada pela entrada e saida dos veiculos
        read_only_fields = ["id", "ocupada"]

    def validate_numero(self, value):
        return value.strip().upper()


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ["id", "nome", "cpf", "telefone", "mensalista"]
        read_only_fields = ["id"]

    def validate_cpf(self, value):
        # guarda so os numeros, ex: 123.456.789-00 vira 12345678900
        cpf = re.sub(r"\D", "", value)
        if len(cpf) != 11:
            raise serializers.ValidationError("O CPF precisa ter 11 dígitos.")
        return cpf

    def validate_nome(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError("O nome precisa ter pelo menos 3 caracteres.")
        return value.strip()


class TarifaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tarifa
        fields = ["id", "tipo_veiculo", "valor_hora", "tolerancia_min", "ativa"]
        read_only_fields = ["id"]

    def validate_valor_hora(self, value):
        if value <= 0:
            raise serializers.ValidationError("O valor da hora deve ser maior que zero.")
        return value

    def validate_tolerancia_min(self, value):
        if value > 60:
            raise serializers.ValidationError("A tolerância não pode passar de 60 minutos.")
        return value


class VeiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Veiculo
        fields = [
            "id",
            "placa",
            "modelo",
            "cor",
            "tipo",
            "vaga",
            "cliente",
            "tarifa",
            "no_patio",
            "entrada",
            "saida",
            "valor_pago",
        ]
        read_only_fields = ["id", "no_patio", "entrada", "saida", "valor_pago"]
        # mensagem mais clara quando manda um id que nao existe
        extra_kwargs = {
            "vaga": {"error_messages": {"does_not_exist": "Vaga com id {pk_value} não existe."}},
            "cliente": {"error_messages": {"does_not_exist": "Cliente com id {pk_value} não existe."}},
            "tarifa": {"error_messages": {"does_not_exist": "Tarifa com id {pk_value} não existe."}},
        }

    def validate_placa(self, value):
        # tira o traco e deixa maiusculo, ex: abc-1234 vira ABC1234
        placa = value.replace("-", "").upper().strip()
        # aceita o padrao antigo (ABC1234) e o Mercosul (ABC1D23)
        if not re.fullmatch(r"[A-Z]{3}[0-9][A-Z0-9][0-9]{2}", placa):
            raise serializers.ValidationError(
                "Placa inválida. Use o formato ABC1234 ou ABC1D23."
            )
        return placa

    def validate_modelo(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError("O modelo precisa ter pelo menos 2 caracteres.")
        return value.strip()

    def validate(self, data):
        # no PATCH os campos que nao vieram ficam com o valor atual
        tipo = data.get("tipo", getattr(self.instance, "tipo", "carro"))
        tarifa = data.get("tarifa", getattr(self.instance, "tarifa", None))
        vaga = data.get("vaga")

        if tarifa:
            if tarifa.tipo_veiculo != tipo:
                raise serializers.ValidationError(
                    {"tarifa": f"Esta tarifa é para {tarifa.tipo_veiculo}, mas o veículo é {tipo}."}
                )
            if not tarifa.ativa:
                raise serializers.ValidationError({"tarifa": "Esta tarifa está inativa."})

        # nao pode colocar o veiculo numa vaga que ja tem outro carro
        vaga_atual = getattr(self.instance, "vaga", None)
        if vaga and vaga.ocupada and vaga != vaga_atual:
            raise serializers.ValidationError({"vaga": "Esta vaga já está ocupada."})

        return data

    def create(self, validated_data):
        veiculo = super().create(validated_data)
        if veiculo.vaga:
            veiculo.vaga.ocupada = True
            veiculo.vaga.save()
        return veiculo

    def update(self, instance, validated_data):
        vaga_antiga = instance.vaga
        veiculo = super().update(instance, validated_data)

        # se trocou de vaga, libera a antiga e ocupa a nova
        if veiculo.no_patio and vaga_antiga != veiculo.vaga:
            if vaga_antiga:
                vaga_antiga.ocupada = False
                vaga_antiga.save()
            if veiculo.vaga:
                veiculo.vaga.ocupada = True
                veiculo.vaga.save()
        return veiculo
