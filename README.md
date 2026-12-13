# API de Estacionamento

Projeto Final BackEnd - Parte 1 (Desafio de Django)

**Tema:** 06 - Estacionamento
**Grupo:** 06 (feito individualmente)
**Integrante:** Gabriel Silva da Rocha

## Problema

Um estacionamento precisa controlar os veículos que entram e saem do pátio. Hoje isso é feito
no papel, o que dificulta saber quantos carros estão lá dentro e quanto foi cobrado de cada um.
A API registra a entrada do veículo, permite consultar quem ainda está no pátio e, na saída,
calcula o valor a pagar de acordo com as horas que ele ficou.

## Tecnologias

- Python 3
- Django
- Django REST Framework
- SQLite

## Como instalar e rodar

```bash
# 1. clonar o repositório
git clone https://github.com/gabrielsrochadev/estacionamento-api.git
cd estacionamento-api

# 2. criar e ativar o ambiente virtual
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux/Mac

# 3. instalar as dependências
pip install -r requirements.txt

# 4. criar o banco
python manage.py migrate

# 5. criar um superusuário para acessar o admin
python manage.py createsuperuser

# 6. rodar o servidor
python manage.py runserver
```

A API fica em `http://127.0.0.1:8000/api/` e o admin em `http://127.0.0.1:8000/admin/`.

Para rodar os testes:

```bash
python manage.py test
```

## Model Veiculo

| Campo | Tipo | Observação |
|---|---|---|
| id | inteiro | automático |
| placa | CharField(8) | única, formato ABC1234 ou ABC1D23 |
| modelo | CharField(60) | |
| cor | CharField(30) | |
| tipo | choices | carro, moto ou caminhonete |
| valor_hora | DecimalField | maior que zero |
| no_patio | BooleanField | começa como `true` |
| entrada | DateTimeField | preenchido sozinho |
| saida | DateTimeField | preenchido na saída |
| valor_pago | DecimalField | calculado na saída |

## Validações

- **placa**: o traço é removido e as letras ficam maiúsculas. Só aceita o padrão antigo (ABC1234) ou o Mercosul (ABC1D23). A placa também não pode repetir.
- **valor_hora**: precisa ser maior que zero.
- **modelo**: precisa ter pelo menos 2 caracteres.

## Endpoints

| Verbo | Rota | Descrição | Status |
|---|---|---|---|
| GET | `/api/veiculos/` | Lista os veículos | 200 |
| POST | `/api/veiculos/` | Registra a entrada de um veículo | 201 |
| GET | `/api/veiculos/<id>/` | Detalha um veículo | 200 |
| PUT | `/api/veiculos/<id>/` | Substitui todos os dados do veículo | 200 |
| PATCH | `/api/veiculos/<id>/` | Altera só alguns campos | 200 |
| DELETE | `/api/veiculos/<id>/` | Remove o veículo | 204 |
| POST | `/api/veiculos/<id>/registrar_saida/` | Dá saída e calcula o valor | 200 / 409 |
| GET | `/api/veiculos/resumo/` | Resumo do estacionamento | 200 |

Erros: `400` para dados inválidos, `404` para id que não existe, `405` para verbo não permitido
(ex: `DELETE /api/veiculos/` ou `POST /api/veiculos/resumo/`) e `409` ao dar saída em um veículo que já saiu.

### Filtros

- `GET /api/veiculos/?no_patio=true` - só os veículos que ainda estão no pátio
- `GET /api/veiculos/?no_patio=false` - só os que já saíram
- `GET /api/veiculos/?tipo=moto` - filtra pelo tipo (carro, moto ou caminhonete)

Os dois filtros podem ser usados juntos: `/api/veiculos/?no_patio=true&tipo=carro`

### Regra de negócio (registrar_saida)

Na saída é cobrado o `valor_hora` vezes as horas que o veículo ficou. Hora começada conta
como hora inteira e o mínimo é 1 hora. Se o veículo já tiver saído, a API devolve `409`.

### Dois estilos de view

- `VeiculoViewSet` usa `ModelViewSet` com `DefaultRouter` e faz o CRUD completo.
- `resumo` é uma função com `@api_view(["GET"])`. Ela fica antes do router no `urls.py`, senão
  o router ia entender "resumo" como se fosse um id.

## Exemplos de requisição e resposta

### GET /api/veiculos/

Resposta `200`:

```json
[
  {
    "id": 1,
    "placa": "ABC1234",
    "modelo": "Gol",
    "cor": "Prata",
    "tipo": "carro",
    "valor_hora": "5.00",
    "no_patio": true,
    "entrada": "2026-12-13T10:47:25.093984-03:00",
    "saida": null,
    "valor_pago": null
  }
]
```

### POST /api/veiculos/

Requisição:

```json
{
  "placa": "abc-1234",
  "modelo": "Gol",
  "cor": "Prata",
  "tipo": "carro",
  "valor_hora": "5.00"
}
```

Resposta `201`:

```json
{
  "id": 1,
  "placa": "ABC1234",
  "modelo": "Gol",
  "cor": "Prata",
  "tipo": "carro",
  "valor_hora": "5.00",
  "no_patio": true,
  "entrada": "2026-12-13T10:47:25.093984-03:00",
  "saida": null,
  "valor_pago": null
}
```

Com dados inválidos a resposta é `400`:

```json
{
  "placa": ["Placa inválida. Use o formato ABC1234 ou ABC1D23."],
  "modelo": ["O modelo precisa ter pelo menos 2 caracteres."],
  "valor_hora": ["O valor da hora deve ser maior que zero."]
}
```

### GET /api/veiculos/1/

Resposta `200`: igual ao objeto do POST.

Com um id que não existe (`/api/veiculos/999/`) a resposta é `404`:

```json
{ "detail": "No Veiculo matches the given query." }
```

### PUT /api/veiculos/1/

No PUT tem que mandar todos os campos obrigatórios.

```json
{
  "placa": "ABC1234",
  "modelo": "Gol G5",
  "cor": "Preto",
  "tipo": "carro",
  "valor_hora": "6.00"
}
```

Resposta `200`:

```json
{
  "id": 1,
  "placa": "ABC1234",
  "modelo": "Gol G5",
  "cor": "Preto",
  "tipo": "carro",
  "valor_hora": "6.00",
  "no_patio": true,
  "entrada": "2026-12-13T10:47:25.093984-03:00",
  "saida": null,
  "valor_pago": null
}
```

### PATCH /api/veiculos/1/

No PATCH dá pra mandar só o campo que vai mudar.

```json
{ "cor": "Branco" }
```

Resposta `200`:

```json
{
  "id": 1,
  "placa": "ABC1234",
  "modelo": "Gol G5",
  "cor": "Branco",
  "tipo": "carro",
  "valor_hora": "6.00",
  "no_patio": true,
  "entrada": "2026-12-13T10:47:25.093984-03:00",
  "saida": null,
  "valor_pago": null
}
```

### DELETE /api/veiculos/1/

Resposta `204` sem corpo.

### POST /api/veiculos/1/registrar_saida/

Não precisa mandar corpo. Resposta `200`:

```json
{
  "id": 1,
  "placa": "ABC1234",
  "modelo": "Gol G5",
  "cor": "Branco",
  "tipo": "carro",
  "valor_hora": "6.00",
  "no_patio": false,
  "entrada": "2026-12-13T10:47:25.093984-03:00",
  "saida": "2026-12-13T10:47:25.185271-03:00",
  "valor_pago": "6.00"
}
```

Se chamar de novo, a resposta é `409`:

```json
{ "erro": "Este veículo já saiu do estacionamento." }
```

### GET /api/veiculos/resumo/

Resposta `200`:

```json
{
  "total_veiculos": 2,
  "no_patio": 1,
  "ja_sairam": 1,
  "no_patio_por_tipo": { "carro": 0, "moto": 1, "caminhonete": 0 },
  "faturamento_total": 6.0
}
```

## Testes

- A coleção do Postman está em `docs/estacionamento.postman_collection.json`. É só importar no
  Postman (ou no Thunder Client), e a variável `base_url` já vem como `http://127.0.0.1:8000`.
- Os testes automatizados ficam em `veiculos/tests.py` e cobrem o CRUD, as validações, o filtro,
  a ação de saída e o resumo.

## Admin

O model está registrado no admin com `list_display`, `list_filter` (tipo e no_patio) e
`search_fields` (placa e modelo). Para entrar, crie um superusuário com `python manage.py createsuperuser`.
