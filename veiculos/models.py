from django.db import models


TIPO_VEICULO_CHOICES = [
    ("carro", "Carro"),
    ("moto", "Moto"),
    ("caminhonete", "Caminhonete"),
]


class Vaga(models.Model):
    TIPO_CHOICES = [
        ("comum", "Comum"),
        ("coberta", "Coberta"),
        ("preferencial", "Preferencial"),
    ]

    numero = models.CharField(max_length=10, unique=True)
    setor = models.CharField(max_length=20)
    tipo = models.CharField(max_length=15, choices=TIPO_CHOICES, default="comum")
    ocupada = models.BooleanField(default=False)

    class Meta:
        ordering = ["setor", "numero"]
        verbose_name = "Vaga"
        verbose_name_plural = "Vagas"

    def __str__(self):
        return f"Vaga {self.numero} ({self.setor})"


class Cliente(models.Model):
    nome = models.CharField(max_length=120)
    cpf = models.CharField(max_length=11, unique=True)
    telefone = models.CharField(max_length=15)
    mensalista = models.BooleanField(default=False)

    class Meta:
        ordering = ["nome"]
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"

    def __str__(self):
        return self.nome


class Tarifa(models.Model):
    tipo_veiculo = models.CharField(max_length=15, choices=TIPO_VEICULO_CHOICES, unique=True)
    valor_hora = models.DecimalField(max_digits=6, decimal_places=2)
    tolerancia_min = models.PositiveIntegerField(default=15)
    ativa = models.BooleanField(default=True)

    class Meta:
        ordering = ["tipo_veiculo"]
        verbose_name = "Tarifa"
        verbose_name_plural = "Tarifas"

    def __str__(self):
        return f"{self.get_tipo_veiculo_display()} - R$ {self.valor_hora}/h"


class Veiculo(models.Model):
    TIPO_CHOICES = TIPO_VEICULO_CHOICES

    placa = models.CharField(max_length=8, unique=True)
    modelo = models.CharField(max_length=60)
    cor = models.CharField(max_length=30)
    tipo = models.CharField(max_length=15, choices=TIPO_CHOICES, default="carro")

    # relacionamentos da entrega 2
    # SET_NULL: se apagar a vaga ou o cliente, o historico do veiculo continua
    vaga = models.ForeignKey(
        Vaga, on_delete=models.SET_NULL, null=True, blank=True, related_name="veiculos"
    )
    cliente = models.ForeignKey(
        Cliente, on_delete=models.SET_NULL, null=True, blank=True, related_name="veiculos"
    )
    # PROTECT: nao deixa apagar uma tarifa que ja foi usada para cobrar
    tarifa = models.ForeignKey(Tarifa, on_delete=models.PROTECT, related_name="veiculos")

    no_patio = models.BooleanField(default=True)
    entrada = models.DateTimeField(auto_now_add=True)
    saida = models.DateTimeField(null=True, blank=True)
    valor_pago = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["-entrada"]
        verbose_name = "Veículo"
        verbose_name_plural = "Veículos"

    def __str__(self):
        return f"{self.placa} - {self.modelo}"
