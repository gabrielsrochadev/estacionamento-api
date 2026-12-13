from django.db import models


class Veiculo(models.Model):
    TIPO_CHOICES = [
        ("carro", "Carro"),
        ("moto", "Moto"),
        ("caminhonete", "Caminhonete"),
    ]

    placa = models.CharField(max_length=8, unique=True)
    modelo = models.CharField(max_length=60)
    cor = models.CharField(max_length=30)
    tipo = models.CharField(max_length=15, choices=TIPO_CHOICES, default="carro")
    valor_hora = models.DecimalField(max_digits=6, decimal_places=2)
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
