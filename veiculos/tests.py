from rest_framework import status
from rest_framework.test import APITestCase

from .models import Veiculo


class VeiculoTests(APITestCase):
    def setUp(self):
        self.veiculo = Veiculo.objects.create(
            placa="ABC1234", modelo="Gol", cor="Prata", tipo="carro", valor_hora=5
        )

    def test_listar(self):
        resposta = self.client.get("/api/veiculos/")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 1)

    def test_criar(self):
        dados = {"placa": "xyz-9a87", "modelo": "Onix", "cor": "Branco", "tipo": "carro", "valor_hora": "5.00"}
        resposta = self.client.post("/api/veiculos/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data["placa"], "XYZ9A87")

    def test_criar_placa_invalida(self):
        dados = {"placa": "123", "modelo": "Onix", "cor": "Branco", "valor_hora": "5.00"}
        resposta = self.client.post("/api/veiculos/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_criar_valor_hora_zero(self):
        dados = {"placa": "DEF5678", "modelo": "Onix", "cor": "Branco", "valor_hora": "0"}
        resposta = self.client.post("/api/veiculos/", dados)
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_detalhar_inexistente(self):
        resposta = self.client.get("/api/veiculos/999/")
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch(self):
        resposta = self.client.patch(f"/api/veiculos/{self.veiculo.id}/", {"cor": "Preto"})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["cor"], "Preto")

    def test_deletar(self):
        resposta = self.client.delete(f"/api/veiculos/{self.veiculo.id}/")
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)

    def test_filtro_no_patio(self):
        Veiculo.objects.create(placa="QWE1R23", modelo="CG", cor="Azul", tipo="moto", valor_hora=3, no_patio=False)
        resposta = self.client.get("/api/veiculos/?no_patio=true")
        self.assertEqual(len(resposta.data), 1)

    def test_registrar_saida(self):
        url = f"/api/veiculos/{self.veiculo.id}/registrar_saida/"
        resposta = self.client.post(url)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertFalse(resposta.data["no_patio"])
        self.assertEqual(resposta.data["valor_pago"], "5.00")

        # segunda vez tem que dar erro
        resposta = self.client.post(url)
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

    def test_resumo(self):
        resposta = self.client.get("/api/veiculos/resumo/")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["no_patio"], 1)

    def test_resumo_metodo_nao_permitido(self):
        resposta = self.client.post("/api/veiculos/resumo/")
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
