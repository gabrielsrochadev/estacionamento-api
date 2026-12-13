# API de Estacionamento

Projeto Final BackEnd - Partes 1 e 2 (Desafio de Django)

**Tema:** 06 - Estacionamento
**Grupo:** 06 (feito individualmente)
**Integrante:** Gabriel Silva da Rocha

## Problema

Um estacionamento precisa controlar os veículos que entram e saem do pátio. Hoje isso é feito
no papel, o que dificulta saber quantos carros estão lá dentro e quanto foi cobrado de cada um.
A API registra a entrada do veículo, permite consultar quem ainda está no pátio e, na saída,
calcula o valor a pagar de acordo com as horas que ele ficou.

Na **Entrega 2** o sistema passou a controlar também as **vagas** do pátio, os **clientes**
(inclusive mensalistas) e a **tabela de preços por tipo de veículo**. O banco saiu do SQLite e foi
para o **MySQL 8.0 rodando no Docker**.

## Tecnologias

- Python 3
- Django 5.2
- Django REST Framework
- MySQL 8.0 (Docker)
- python-dotenv

> Usei o Django 5.2 porque o Django 6 só funciona com MySQL 8.4 ou mais novo, e o desafio pede o MySQL 8.0.

## Como rodar do zero

Precisa ter instalado: Python 3, Git e Docker Desktop.

```bash
# 1. clonar o repositório
git clone https://github.com/gabrielsrochadev/estacionamento-api.git
cd estacionamento-api

# 2. criar o .env a partir do exemplo (depois troque as senhas dentro dele)
copy .env.example .env       # Windows
cp .env.example .env         # Linux/Mac

# 3. subir o MySQL no Docker
docker compose up -d
docker compose ps            # esperar o status ficar "healthy"

# 4. criar e ativar o ambiente virtual
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux/Mac

# 5. instalar as dependências
pip install -r requirements.txt

# 6. criar as tabelas no MySQL
python manage.py migrate

# 7. (opcional) carregar tarifas, vagas e clientes de exemplo
python manage.py loaddata dados_iniciais

# 8. criar um superusuário para o admin
python manage.py createsuperuser

# 9. rodar o servidor
python manage.py runserver
```

A API fica em `http://127.0.0.1:8000/api/` e o admin em `http://127.0.0.1:8000/admin/`.

Para rodar os testes:

```bash
python manage.py test
```

> O `python manage.py test` cria um banco `test_estacionamento_db`. O script
> `docker/init/01-permissao-testes.sh` roda na primeira vez que o container sobe e dá permissão
> nesse banco para o usuário da aplicação, assim não precisa usar o root.
> Se você já tinha subido o container antes, apague o volume com `docker compose down -v` e suba de novo.

### Configuração do banco

O `docker-compose.yml` cria o serviço `db` com a imagem `mysql:8.0`, volume nomeado
(`mysql_data`), healthcheck com `mysqladmin ping` e charset `utf8mb4`.

As senhas ficam só no `.env`, que está no `.gitignore`. No repositório vai apenas o `.env.example`.
O `settings.py` lê os dados com o `python-dotenv`:

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.getenv("DB_NAME"),
        "USER": os.getenv("DB_USER"),
        "PASSWORD": os.getenv("DB_PASSWORD"),
        "HOST": os.getenv("DB_HOST", "127.0.0.1"),
        "PORT": os.getenv("DB_PORT", "3306"),
        "OPTIONS": {"charset": "utf8mb4"},
    }
}
```

A aplicação usa o usuário `estacionamento_user`, e não o `root`. Assim, se a senha da aplicação
vazar, a pessoa só mexe no banco do projeto e não no servidor MySQL inteiro.

## Diagrama ER

```mermaid
erDiagram
    TARIFA ||--o{ VEICULO : "cobra"
    VAGA |o--o{ VEICULO : "ocupa"
    CLIENTE |o--o{ VEICULO : "possui"

    TARIFA {
        bigint id PK
        varchar tipo_veiculo UK "carro, moto, caminhonete"
        decimal valor_hora
        int tolerancia_min
        bool ativa
    }
    VAGA {
        bigint id PK
        varchar numero UK
        varchar setor
        varchar tipo "comum, coberta, preferencial"
        bool ocupada
    }
    CLIENTE {
        bigint id PK
        varchar nome
        varchar cpf UK
        varchar telefone
        bool mensalista
    }
    VEICULO {
        bigint id PK
        varchar placa UK
        varchar modelo
        varchar cor
        varchar tipo
        bigint vaga_id FK "pode ser nulo"
        bigint cliente_id FK "pode ser nulo"
        bigint tarifa_id FK
        bool no_patio
        datetime entrada
        datetime saida
        decimal valor_pago
    }
```

Todas as ligações são N:1, ou seja, um veículo tem uma tarifa, e uma tarifa pode estar em vários veículos.
O mesmo vale para a vaga e o cliente.

## Entidades

### Veiculo (recurso principal)

| Campo | Tipo | Observação |
|---|---|---|
| placa | CharField(8) | única, formato ABC1234 ou ABC1D23 |
| modelo | CharField(60) | |
| cor | CharField(30) | |
| tipo | choices | carro, moto ou caminhonete |
| vaga | FK → Vaga | opcional |
| cliente | FK → Cliente | opcional |
| tarifa | FK → Tarifa | obrigatória |
| no_patio | BooleanField | começa como `true` |
| entrada | DateTimeField | preenchido sozinho |
| saida | DateTimeField | preenchido na saída |
| valor_pago | DecimalField(8,2) | calculado na saída |

Na Entrega 1 o veículo tinha um campo `valor_hora`. Ele saiu, porque agora o preço vem da `Tarifa`.

### Vaga

| Campo | Tipo | Observação |
|---|---|---|
| numero | CharField(10) | único (ex: A01) |
| setor | CharField(20) | |
| tipo | choices | comum, coberta ou preferencial |
| ocupada | BooleanField | controlado pela entrada e saída dos veículos |

### Cliente

| Campo | Tipo | Observação |
|---|---|---|
| nome | CharField(120) | |
| cpf | CharField(11) | único, só números |
| telefone | CharField(15) | |
| mensalista | BooleanField | mensalista não paga na saída |

### Tarifa

| Campo | Tipo | Observação |
|---|---|---|
| tipo_veiculo | choices | único, uma tarifa por tipo |
| valor_hora | DecimalField(6,2) | maior que zero |
| tolerancia_min | PositiveIntegerField | até 60 minutos |
| ativa | BooleanField | tarifa inativa não pode ser usada |

### Relacionamentos e on_delete

| Relacionamento | Tipo | on_delete | related_name | Motivo |
|---|---|---|---|---|
| Veiculo.tarifa → Tarifa | N:1 | **PROTECT** | `veiculos` | a tarifa foi usada para calcular o valor cobrado. Se ela sumir, o histórico perde o sentido. A API devolve 409 |
| Veiculo.vaga → Vaga | N:1 | SET_NULL | `veiculos` | a vaga é opcional. Se o estacionamento apagar uma vaga, o registro do veículo continua. Mas a API não deixa apagar vaga ocupada (409) |
| Veiculo.cliente → Cliente | N:1 | SET_NULL | `veiculos` | o cliente é opcional (tem gente que só estaciona uma vez). Se apagar o cliente, o histórico de entradas e saídas continua |

Não usei CASCADE porque nenhum veículo existe "dentro" de outra tabela. Apagar um cliente não pode apagar
o histórico do estacionamento.

### Validações

- **placa**: o traço é removido e as letras ficam maiúsculas. Só aceita o padrão antigo (ABC1234) ou o Mercosul (ABC1D23). A placa também não pode repetir.
- **modelo**: precisa ter pelo menos 2 caracteres.
- **tarifa do veículo**: tem que ser do mesmo tipo do veículo (tarifa de moto não serve para carro) e precisa estar ativa.
- **vaga do veículo**: não pode estar ocupada por outro veículo.
- **cpf**: 11 dígitos, só números, sem repetir.
- **nome do cliente**: pelo menos 3 caracteres.
- **valor_hora da tarifa**: maior que zero.
- **tolerancia_min**: no máximo 60.
- Id de vaga, cliente ou tarifa que não existe devolve **400** com a mensagem `"Tarifa com id 99 não existe."`.

## Prints do DBeaver

Conexão: host `127.0.0.1`, porta `3306`, banco `estacionamento_db`, usuário `estacionamento_user`.

Tabelas criadas:

![Tabelas no DBeaver](docs/dbeaver-tabelas.png)

Diagrama gerado pelo DBeaver (View Diagram):

![Diagrama no DBeaver](docs/dbeaver-diagrama.png)

## Endpoints

| Verbo | Rota | Descrição | Status |
|---|---|---|---|
| GET | `/api/veiculos/` | Lista os veículos | 200 |
| POST | `/api/veiculos/` | Registra a entrada de um veículo | 201 / 400 |
| GET | `/api/veiculos/<id>/` | Detalha um veículo | 200 / 404 |
| PUT | `/api/veiculos/<id>/` | Substitui todos os dados do veículo | 200 |
| PATCH | `/api/veiculos/<id>/` | Altera só alguns campos | 200 |
| DELETE | `/api/veiculos/<id>/` | Remove o veículo | 204 |
| POST | `/api/veiculos/<id>/registrar_saida/` | Dá saída e calcula o valor pela tarifa | 200 / 409 |
| GET | `/api/veiculos/resumo/` | Resumo do estacionamento | 200 |
| GET, POST | `/api/vagas/` | Lista e cria vagas | 200 / 201 |
| GET, PUT, PATCH, DELETE | `/api/vagas/<id>/` | Detalha, altera e apaga uma vaga | 200 / 204 / 409 |
| GET, POST | `/api/clientes/` | Lista e cria clientes | 200 / 201 |
| GET, PUT, PATCH, DELETE | `/api/clientes/<id>/` | Detalha, altera e apaga um cliente | 200 / 204 |
| GET, POST | `/api/tarifas/` | Lista e cria tarifas | 200 / 201 |
| GET, PUT, PATCH, DELETE | `/api/tarifas/<id>/` | Detalha, altera e apaga uma tarifa | 200 / 204 / 409 |

Erros: `400` para dados inválidos, `404` para id que não existe, `405` para verbo não permitido
(ex: `DELETE /api/veiculos/` ou `POST /api/veiculos/resumo/`) e `409` para conflito: dar saída duas
vezes, apagar uma tarifa em uso ou apagar uma vaga ocupada.

### Filtros

| Rota | O que faz |
|---|---|
| `/api/veiculos/?cliente=1` | veículos de um cliente |
| `/api/veiculos/?tarifa=1` | veículos de uma tarifa |
| `/api/veiculos/?vaga=1` | veículos que usaram uma vaga |
| `/api/veiculos/?no_patio=true` | só os que ainda estão no pátio |
| `/api/veiculos/?tipo=moto` | filtra pelo tipo |
| `/api/vagas/?ocupada=false` | só as vagas livres |
| `/api/clientes/?mensalista=true` | só os mensalistas |

Os filtros podem ser usados juntos: `/api/veiculos/?cliente=1&no_patio=true`

### Regra de negócio (registrar_saida)

Na saída, o valor é calculado com a **tarifa** do veículo:

1. Se o cliente for **mensalista**, o valor é R$ 0,00.
2. Se o veículo ficou até a **tolerância** da tarifa (ex: 15 min), o valor é R$ 0,00.
3. Fora isso, cobra `valor_hora` × horas. Hora começada conta como inteira, e o mínimo é 1 hora.

A vaga fica livre de novo. Se o veículo já tiver saído, a API devolve `409`.

### Dois estilos de view

- `VeiculoViewSet`, `VagaViewSet`, `ClienteViewSet` e `TarifaViewSet` usam `ModelViewSet` com `DefaultRouter`.
- `resumo` é uma função com `@api_view(["GET"])`. Ela fica antes do router no `urls.py`, senão
  o router ia entender "resumo" como se fosse um id.

### Erro 409 ao apagar registro em uso

Quando a FK é `PROTECT`, o Django lança `ProtectedError` ao tentar apagar. Sem tratamento isso
virava erro 500. O `ProtegidoMixin` em `views.py` captura esse erro e devolve:

```json
{ "erro": "Não é possível apagar: existem veículos que usam este registro." }
```

## Exemplos de requisição e resposta

### POST /api/tarifas/

```json
{ "tipo_veiculo": "carro", "valor_hora": "8.00", "tolerancia_min": 15, "ativa": true }
```

Resposta `201`:

```json
{ "id": 1, "tipo_veiculo": "carro", "valor_hora": "8.00", "tolerancia_min": 15, "ativa": true }
```

### POST /api/vagas/

```json
{ "numero": "a01", "setor": "A", "tipo": "comum" }
```

Resposta `201` (o número fica maiúsculo e `ocupada` começa `false`):

```json
{ "id": 1, "numero": "A01", "setor": "A", "tipo": "comum", "ocupada": false }
```

### POST /api/clientes/

```json
{ "nome": "Joao Pereira", "cpf": "98765432100", "telefone": "99998765432", "mensalista": false }
```

Resposta `201`:

```json
{ "id": 2, "nome": "Joao Pereira", "cpf": "98765432100", "telefone": "99998765432", "mensalista": false }
```

### POST /api/veiculos/ (com as chaves estrangeiras)

```json
{
  "placa": "abc-1234",
  "modelo": "Gol",
  "cor": "Prata",
  "tipo": "carro",
  "vaga": 1,
  "cliente": 2,
  "tarifa": 1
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
  "vaga": 1,
  "cliente": 2,
  "tarifa": 1,
  "no_patio": true,
  "entrada": "2026-12-13T11:05:17.065078-03:00",
  "saida": null,
  "valor_pago": null
}
```

Com ids que não existem, a resposta é `400`:

```json
{
  "cliente": ["Cliente com id 50 não existe."],
  "tarifa": ["Tarifa com id 99 não existe."]
}
```

Com tarifa de outro tipo, ou em vaga ocupada, também é `400`:

```json
{ "tarifa": ["Esta tarifa é para carro, mas o veículo é moto."] }
```

```json
{ "vaga": ["Esta vaga já está ocupada."] }
```

### GET /api/veiculos/1/

Resposta `200`: igual ao objeto do POST. Com um id que não existe, a resposta é `404`:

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
  "vaga": 1,
  "cliente": 2,
  "tarifa": 1
}
```

Resposta `200` com o veículo atualizado.

### PATCH /api/veiculos/1/

No PATCH dá pra mandar só o campo que vai mudar. Trocando de vaga, a vaga antiga fica livre e a nova fica ocupada:

```json
{ "vaga": 4 }
```

Resposta `200` com `"vaga": 4`.

### DELETE /api/veiculos/1/

Resposta `204` sem corpo. Se o veículo estava no pátio, a vaga dele fica livre.

### POST /api/veiculos/1/registrar_saida/

Não precisa mandar corpo. Resposta `200` (exemplo: carro que ficou 2h10 com tarifa de R$ 8,00, ou seja, 3 horas):

```json
{
  "id": 1,
  "placa": "ABC1234",
  "modelo": "Gol G5",
  "cor": "Preto",
  "tipo": "carro",
  "vaga": 4,
  "cliente": 2,
  "tarifa": 1,
  "no_patio": false,
  "entrada": "2026-12-13T09:00:00-03:00",
  "saida": "2026-12-13T11:10:00-03:00",
  "valor_pago": "24.00"
}
```

Se chamar de novo, a resposta é `409`:

```json
{ "erro": "Este veículo já saiu do estacionamento." }
```

### DELETE /api/tarifas/1/ (tarifa em uso)

Resposta `409`:

```json
{ "erro": "Não é possível apagar: existem veículos que usam este registro." }
```

### GET /api/veiculos/resumo/

O resumo usa `annotate` com `Count` e `Sum` para mostrar o total de veículos e o faturamento de cada tarifa.

```json
{
  "total_veiculos": 2,
  "no_patio": 1,
  "ja_sairam": 1,
  "no_patio_por_tipo": { "carro": 0, "moto": 1, "caminhonete": 0 },
  "vagas_livres": 4,
  "faturamento_total": 24.0,
  "por_tarifa": [
    { "tarifa": "carro", "total_veiculos": 1, "faturamento": 24.0 },
    { "tarifa": "moto", "total_veiculos": 1, "faturamento": 0 },
    { "tarifa": "caminhonete", "total_veiculos": 0, "faturamento": 0 }
  ]
}
```

## Admin

As 4 tabelas estão registradas no admin com `list_display`, `list_filter` e `search_fields`.
Na tela de uma vaga e na de um cliente aparecem os veículos ligados a eles (inline).
Para entrar, crie um superusuário com `python manage.py createsuperuser`.

## Dados de exemplo

O arquivo `veiculos/fixtures/dados_iniciais.json` tem 3 tarifas, 5 vagas e 2 clientes:

```bash
python manage.py loaddata dados_iniciais
```

## Backup e restauração (mysqldump)

```bash
# backup
docker exec mysql-estacionamento sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" estacionamento_db' > backup.sql

# restaurar
docker exec -i mysql-estacionamento sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" estacionamento_db' < backup.sql
```

## Testes

- A coleção do Postman está em `docs/estacionamento.postman_collection.json`, separada em pastas
  (Tarifas, Vagas, Clientes e Veículos). É só importar no Postman ou no Thunder Client.
- Os testes automatizados ficam em `veiculos/tests.py` (28 testes). Eles cobrem o CRUD, as validações,
  os filtros, a saída com tarifa, tolerância e mensalista, e os erros 400, 404, 405 e 409.
