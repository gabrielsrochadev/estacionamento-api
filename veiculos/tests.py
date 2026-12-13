from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Cliente, Tarifa, Vaga, Veiculo


class BaseTests(APITestCase):
    def setUp(self):
        self.tarifa_carro = Tarifa.objects.create(tipo_veiculo="carro", valor_hora=5, tolerancia_min=15)
        self.tarifa_moto = Tarifa.objects.create(tipo_veiculo="moto", valor_hora=3, tolerancia_min=15)
        self.vaga = Vaga.objects.create(numero="A01", setor="A", ocupada=True)
        self.vaga_livre = Vaga.objects.create(numero="A02", setor="A")
        self.cliente = Cliente.objects.create(nome="Joao Pereira", cpf="98765432100", telefone="99998765432")
        self.veiculo = Veiculo.objects.create(
            placa="ABC1234",
            modelo="Gol",
            cor="Prata",
            tipo="carro",
            tarifa=self.tarifa_carro,
            vaga=self.vaga,
            cliente=self.cliente,
        )


class VeiculoTests(BaseTests):
    def test_listar(self):
        resposta = self.client.get("/api/veiculos/")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 1)

    def test_criar(self):
        dados = {
            "placa": "xyz-9a87",
            "modelo": "Onix",
            "cor": "Branco",
            "tipo": "carro",
            "tarifa": self.tarifa_carro.id,
            "vaga": self.vaga_livre.id,
        }
        resposta = self.client.post("/api/veiculos/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data["placa"], "XYZ9A87")
        self.vaga_livre.refresh_from_db()
        self.assertTrue(self.vaga_livre.ocupada)

    def test_criar_placa_invalida(self):
        dados = {"placa": "123", "modelo": "Onix", "cor": "Branco", "tarifa": self.tarifa_carro.id}
        resposta = self.client.post("/api/veiculos/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_criar_tarifa_inexistente(self):
        dados = {"placa": "DEF5678", "modelo": "Onix", "cor": "Branco", "tarifa": 999}
        resposta = self.client.post("/api/veiculos/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("não existe", str(resposta.data["tarifa"]))

    def test_criar_tarifa_de_outro_tipo(self):
        dados = {"placa": "DEF5678", "modelo": "CG", "cor": "Azul", "tipo": "moto", "tarifa": self.tarifa_carro.id}
        resposta = self.client.post("/api/veiculos/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_criar_em_vaga_ocupada(self):
        dados = {"placa": "DEF5678", "modelo": "Onix", "cor": "Branco", "tarifa": self.tarifa_carro.id, "vaga": self.vaga.id}
        resposta = self.client.post("/api/veiculos/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_detalhar_inexistente(self):
        resposta = self.client.get("/api/veiculos/999/")
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch(self):
        resposta = self.client.patch(f"/api/veiculos/{self.veiculo.id}/", {"cor": "Preto"})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["cor"], "Preto")

    def test_trocar_de_vaga(self):
        resposta = self.client.patch(f"/api/veiculos/{self.veiculo.id}/", {"vaga": self.vaga_livre.id})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.vaga.refresh_from_db()
        self.vaga_livre.refresh_from_db()
        self.assertFalse(self.vaga.ocupada)
        self.assertTrue(self.vaga_livre.ocupada)

    def test_deletar(self):
        resposta = self.client.delete(f"/api/veiculos/{self.veiculo.id}/")
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        self.vaga.refresh_from_db()
        self.assertFalse(self.vaga.ocupada)

    def test_metodo_nao_permitido(self):
        resposta = self.client.delete("/api/veiculos/")
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_filtro_no_patio(self):
        Veiculo.objects.create(
            placa="QWE1R23", modelo="CG", cor="Azul", tipo="moto", tarifa=self.tarifa_moto, no_patio=False
        )
        resposta = self.client.get("/api/veiculos/?no_patio=true")
        self.assertEqual(len(resposta.data), 1)

    def test_filtro_por_cliente_e_tarifa(self):
        Veiculo.objects.create(placa="QWE1R23", modelo="CG", cor="Azul", tipo="moto", tarifa=self.tarifa_moto)
        resposta = self.client.get(f"/api/veiculos/?cliente={self.cliente.id}")
        self.assertEqual(len(resposta.data), 1)
        resposta = self.client.get(f"/api/veiculos/?tarifa={self.tarifa_moto.id}")
        self.assertEqual(len(resposta.data), 1)
        self.assertEqual(resposta.data[0]["placa"], "QWE1R23")


class SaidaTests(BaseTests):
    def voltar_entrada(self, minutos):
        # muda a hora de entrada para simular que o carro ficou um tempo no patio
        Veiculo.objects.filter(id=self.veiculo.id).update(
            entrada=timezone.now() - timedelta(minutes=minutos)
        )

    def test_saida_cobra_pela_tarifa(self):
        self.voltar_entrada(130)  # 2h10 = 3 horas comecadas
        url = f"/api/veiculos/{self.veiculo.id}/registrar_saida/"
        resposta = self.client.post(url)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertFalse(resposta.data["no_patio"])
        self.assertEqual(resposta.data["valor_pago"], "15.00")
        self.vaga.refresh_from_db()
        self.assertFalse(self.vaga.ocupada)

        # segunda vez tem que dar erro
        resposta = self.client.post(url)
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

    def test_saida_dentro_da_tolerancia(self):
        self.voltar_entrada(10)
        resposta = self.client.post(f"/api/veiculos/{self.veiculo.id}/registrar_saida/")
        self.assertEqual(resposta.data["valor_pago"], "0.00")

    def test_saida_mensalista_nao_paga(self):
        self.cliente.mensalista = True
        self.cliente.save()
        self.voltar_entrada(300)
        resposta = self.client.post(f"/api/veiculos/{self.veiculo.id}/registrar_saida/")
        self.assertEqual(resposta.data["valor_pago"], "0.00")


class NovasEntidadesTests(BaseTests):
    def test_criar_vaga(self):
        resposta = self.client.post("/api/vagas/", {"numero": "b01", "setor": "B", "tipo": "coberta"})
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data["numero"], "B01")
        self.assertFalse(resposta.data["ocupada"])

    def test_criar_cliente(self):
        dados = {"nome": "Ana Lima", "cpf": "11122233344", "telefone": "99990000000", "mensalista": True}
        resposta = self.client.post("/api/clientes/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

    def test_criar_cliente_cpf_invalido(self):
        dados = {"nome": "Ana Lima", "cpf": "123", "telefone": "99990000000"}
        resposta = self.client.post("/api/clientes/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cpf_repetido(self):
        dados = {"nome": "Outro Joao", "cpf": "98765432100", "telefone": "99990000000"}
        resposta = self.client.post("/api/clientes/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_tarifa_repetida(self):
        dados = {"tipo_veiculo": "carro", "valor_hora": "9.00", "tolerancia_min": 10, "ativa": True}
        resposta = self.client.post("/api/tarifas/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_apagar_tarifa_em_uso_da_409(self):
        resposta = self.client.delete(f"/api/tarifas/{self.tarifa_carro.id}/")
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

    def test_apagar_tarifa_sem_uso(self):
        resposta = self.client.delete(f"/api/tarifas/{self.tarifa_moto.id}/")
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)

    def test_apagar_vaga_ocupada_da_409(self):
        resposta = self.client.delete(f"/api/vagas/{self.vaga.id}/")
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

    def test_apagar_cliente_mantem_veiculo(self):
        # SET_NULL: o veiculo continua, so perde o cliente
        resposta = self.client.delete(f"/api/clientes/{self.cliente.id}/")
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        self.veiculo.refresh_from_db()
        self.assertIsNone(self.veiculo.cliente)

    def test_cliente_inexistente(self):
        resposta = self.client.get("/api/clientes/999/")
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)


class ResumoTests(BaseTests):
    def test_resumo(self):
        resposta = self.client.get("/api/veiculos/resumo/")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["no_patio"], 1)
        self.assertEqual(resposta.data["vagas_livres"], 1)
        self.assertEqual(len(resposta.data["por_tarifa"]), 2)

    def test_resumo_metodo_nao_permitido(self):
        resposta = self.client.post("/api/veiculos/resumo/")
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
