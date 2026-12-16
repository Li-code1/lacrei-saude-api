# Lacrei Saúde — API de Gerenciamento de Consultas Médicas

API RESTful (Django 5 + Django REST Framework) para cadastro de pessoas profissionais da saúde e
gerenciamento de consultas, desenvolvida para o **Desafio Técnico Back-end da Lacrei Saúde**.

> Código é cuidado. 💙 Segurança, validação de dados e LGPD foram tratadas desde o início.

## Sumário
1. [Stack](#stack) · 2. [Estrutura](#estrutura) · [Demonstração](#demonstração) · 3. [Setup local](#setup-local-poetry) · 4. [Docker](#setup-com-docker)
5. [Autenticação](#autenticação) · 6. [Endpoints](#endpoints) · 7. [Segurança](#segurança) · 8. [Testes e cobertura](#testes-e-cobertura)
9. [CI/CD](#cicd-github-actions) · 10. [Deploy](#deploy-staging-e-produção) · 11. [Rollback](#rollback) · 12. [Documentação da API](#documentação-da-api)
13. [Asaas](#integração-com-o-asaas-bônus) · 14. [Justificativas técnicas](#justificativas-técnicas) · 15. [Uso de IA e Refatoração](#uso-de-ia-e-refatoração)

## Stack
Python 3.13 · Django 5.2 (LTS) · Django REST Framework · SimpleJWT · django-cors-headers · drf-spectacular ·
PostgreSQL 16 · Poetry · Docker/Compose · GitHub Actions · Ruff · coverage.

## Estrutura
```
├── apps/
│   ├── core/            # sanitização, validadores, permissões, middleware de log, handlers de erro, health
│   ├── professionals/   # model, serializer, viewset, testes (CRUD de pessoas profissionais)
│   └── appointments/    # model, serializer, viewset, testes (CRUD de consultas + busca por profissional)
├── config/              # settings (via env), urls, wsgi/asgi
├── docker/entrypoint.sh # migrações + start
├── docs/                # DECISIONS.md, ASAAS.md, openapi.yml
├── .github/workflows/   # ci.yml (lint, testes, build, deploy opcional) e rollback.yml
├── Dockerfile · docker-compose.yml · pyproject.toml · poetry.lock · .env.example
```

## Setup local (Poetry)
Pré-requisitos: Python 3.12+ (referência 3.13), Poetry e um PostgreSQL local (ou use `DB_ENGINE=sqlite` só para testes rápidos).

```bash
git clone <URL-DO-SEU-REPO> && cd lacrei-saude-api
cp .env.example .env            # edite os placeholders (NUNCA versione o .env)
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"  # cole em DJANGO_SECRET_KEY
poetry install
poetry run python manage.py migrate
poetry run python manage.py createsuperuser   # usuário staff (pode escrever); usuários comuns só leem
poetry run python manage.py runserver
```
A API sobe em `http://localhost:8000`. Para desenvolvimento sem Postgres: `DB_ENGINE=sqlite` e `DJANGO_DEBUG=True` no `.env`.

## Setup com Docker
```bash
cp .env.example .env            # defina DJANGO_SECRET_KEY e POSTGRES_PASSWORD
docker compose up --build       # sobe PostgreSQL (com healthcheck) + API (gunicorn), aplica migrações
docker compose exec web python manage.py createsuperuser
```
Testes dentro do container (usa o PostgreSQL do compose):
```bash
docker compose run --rm web python manage.py test
```

## Autenticação
JWT (SimpleJWT, header `Authorization: Bearer <token>`). Access token dura 15 min; refresh, 1 dia.

| Papel | Permissão |
|---|---|
| Sem token / token inválido | `401` |
| Usuário autenticado comum | leitura (`GET`) · escrita retorna `403` |
| Usuário `is_staff` | CRUD completo |

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/token/ -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"SUA-SENHA"}' | python -c "import sys,json;print(json.load(sys.stdin)['access'])")
```

## Endpoints
Base: `/api/v1/` — todas as respostas e entradas são **JSON**. Listagens são paginadas (`count/next/previous/results`).

| Método | Rota | Descrição |
|---|---|---|
| POST | `/auth/token/` · `/auth/token/refresh/` | Login / renovação do token |
| GET | `/health/` | Health check (público; usado em smoke tests) |
| GET/POST | `/professionals/` | Lista (`?search=`) / cria pessoa profissional |
| GET/PUT/PATCH/DELETE | `/professionals/{id}/` | Detalhe / edita / remove |
| GET | `/professionals/{id}/appointments/` | Consultas da pessoa profissional |
| GET/POST | `/appointments/` | Lista / cria consulta |
| GET | `/appointments/?professional_id={id}` | **Busca de consultas pelo ID da pessoa profissional** |
| GET/PUT/PATCH/DELETE | `/appointments/{id}/` | Detalhe / edita / remove |

Exemplos:
```bash
curl -X POST localhost:8000/api/v1/professionals/ -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"social_name":"Dra. Alex Souza","profession":"Psicóloga","address":"Rua das Flores, 100 - São Paulo/SP","contact":"alex@example.com"}'

curl -X POST localhost:8000/api/v1/appointments/ -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"date":"2027-03-10T14:00:00-03:00","professional":1}'

curl "localhost:8000/api/v1/appointments/?professional_id=1" -H "Authorization: Bearer $TOKEN"
```

**Dados:** pessoa profissional = `social_name`, `profession`, `address`, `contact` (e-mail ou telefone válido).
Consulta = `date` + `professional` (FK, `on_delete=PROTECT`).

**Regras de negócio:** data da consulta no futuro; não há duas consultas da mesma pessoa profissional no mesmo
horário; excluir profissional com consultas retorna `409` (preserva histórico).

## Demonstração
Prints reais da API rodando (Swagger em `/api/docs/`, GitHub Codespaces + Docker Compose + PostgreSQL). Tokens foram ocultados.

**Criação de pessoa profissional — `POST /api/v1/professionals/` (201)**
![POST profissionais](docs/img/swagger-post-profissional-201.png)

**Edição — `PUT /api/v1/professionals/{id}/` (200)**
![PUT profissionais](docs/img/swagger-put-profissional-200.png)

**Criação de consulta vinculada ao profissional — `POST /api/v1/appointments/` (201)**
![POST consultas](docs/img/swagger-post-consulta-201.png)

**Busca de consultas pelo ID da pessoa profissional — `GET /api/v1/appointments/?professional_id=1` (200)**
![Busca por professional_id](docs/img/swagger-busca-consultas-por-profissional.png)

**Autenticação — token inválido retorna `401` em JSON**
![Erro 401](docs/img/swagger-erro-401.png)

**Pipeline CI/CD — lint, testes (PostgreSQL) com cobertura e build da imagem Docker (deploy opcional, pulado)**
![GitHub Actions](docs/img/github-actions-ci.png)

## Segurança
| Requisito | Implementação |
|---|---|
| Sanitização e validação | `SanitizedCharField` remove HTML/`<script>`, caracteres de controle e espaços extras **antes** de validar; validadores de tamanho, contato e data; limite de 100 KB por requisição |
| SQL Injection | Somente ORM do Django (consultas parametrizadas); `professional_id` validado como número; testes com payloads de injeção |
| CORS | `django-cors-headers` com **lista explícita** (`CORS_ALLOWED_ORIGINS`), sem `ALLOW_ALL`, restrito a `/api/`, sem credenciais |
| Autenticação | JWT; permissão padrão restritiva (nada é público exceto `/health/`, login e docs) |
| Logs de acesso e erros | `lacrei.access` (método, caminho, status, duração, id do usuário, IP, `X-Request-ID`) e `lacrei.errors` (stack traces); opcionalmente em arquivo com rotação (`LOG_DIR`) |
| Credenciais | `.env` no `.gitignore`/`.dockerignore`; só `.env.example` com placeholders; app **não inicia** sem `DJANGO_SECRET_KEY` fora de debug/testes |
| Extras | Throttling (login 10/min), HSTS/`nosniff`/`X-Frame-Options`, container sem root, erros sempre em JSON sem vazar stack |

**LGPD:** os logs **não** registram corpo da requisição, query string, tokens ou dados pessoais — apenas o id do usuário.
Nunca use dados reais de pessoas em prompts de IA, fixtures ou issues.

## Testes e cobertura
Testes com `APITestCase` (CRUD de pessoas profissionais e consultas, validação, erros, `401`/`403`, JWT, CORS, logs, SQL Injection).

```bash
# PostgreSQL configurado no .env (ou DB_ENGINE=sqlite para rodar rápido)
poetry run python manage.py test
poetry run coverage run manage.py test
poetry run coverage report          # falha se < 70% (configurado em pyproject.toml)
poetry run coverage html            # relatório em htmlcov/
```
Resultado medido localmente: **61 testes, 0 falhas, ~94% de cobertura** (mínimo exigido: 70%), executados em SQLite e em PostgreSQL 16.

Lint: `poetry run ruff check .` e `poetry run ruff format --check .`

## CI/CD (GitHub Actions)
`.github/workflows/ci.yml`:
1. **Lint** — Ruff (`check` + `format --check`).
2. **Testes** — serviço PostgreSQL 16, `makemigrations --check`, `coverage run` + `coverage report --fail-under=70`.
3. **Build** — build da imagem Docker (push para o GHCR com tag imutável = SHA, só em `push`).
4. **Deploy (opcional)** — `staging` ao dar push em `main`; `production` ao criar tag `v*`, com *required reviewers* no environment. Só roda com `DEPLOY_ENABLED=true` (variável do repositório), seguido de smoke test em `/api/v1/health/`.

## Deploy (staging e produção)
Opcional no desafio (evita custos). Fluxo proposto na AWS: imagem no GHCR/ECR → **ECS Fargate** (ou App Runner) atrás de um ALB com HTTPS,
**RDS PostgreSQL** separado por ambiente, segredos no **AWS Secrets Manager/SSM** (nunca no Git), logs no CloudWatch.
Os jobs `deploy-*` do workflow trazem o esqueleto (comandos `aws ecs update-service` comentados) para ativar quando houver infraestrutura.
Em múltiplas réplicas, rode as migrações em um passo único (`RUN_MIGRATIONS=0` nas réplicas).

## Rollback
Estratégia em camadas (documentada e executável sem infraestrutura paga):
1. **Imagens imutáveis**: cada build é publicada com a tag do SHA; nunca se sobrescreve uma tag de release.
2. **Revert no GitHub**: `git revert <sha> && git push` aciona o pipeline completo e republica o estado anterior (lint + testes protegem o revert).
3. **Rollback rápido sem rebuild**: workflow manual **Rollback** (`Actions → Rollback → Run workflow`) recebe `environment` e `image_tag` (SHA do último deploy saudável) e reimplanta aquela imagem, seguido de smoke test em `/health/`.
4. **Produção em Blue/Green**: sobe a nova versão ao lado da atual, valida `/health/` e só então troca o tráfego; se falhar, o tráfego nunca sai da versão antiga.
5. **Migrações**: seguir o padrão *expand/contract* (migrações aditivas e retrocompatíveis) para que a versão anterior continue funcionando com o banco já migrado; migrações destrutivas só em release posterior.
6. **Local/Docker**: `docker compose down && git checkout <tag-estável> && docker compose up --build`.

## Documentação da API
Com a API no ar: Swagger em `/api/docs/`, Redoc em `/api/redoc/`, schema em `/api/schema/`. O arquivo `docs/openapi.yml` pode ser
importado no **Postman** (*Import → File*). Regenerar: `poetry run python manage.py spectacular --file docs/openapi.yml`.

## Integração com o Asaas (bônus)
Proposta de arquitetura para cobrança com **split de pagamento** (plataforma Lacrei × pessoa profissional): veja [`docs/ASAAS.md`](docs/ASAAS.md).

## Justificativas técnicas
- **Django + DRF**: ORM seguro por padrão, validação declarativa e ecossistema maduro; versão LTS (5.2).
- **JWT**: stateless, simples de integrar com outros serviços da Lacrei (pagamentos, monitoramento); tokens curtos + refresh.
- **Permissões leitura/escrita**: separa quem consulta de quem altera dados sensíveis (princípio do menor privilégio) e dá sentido aos `401`/`403`.
- **`on_delete=PROTECT` + `409`**: consultas são histórico de saúde; apagar profissional não pode apagar consultas silenciosamente.
- **Unicidade (profissional, data)**: evita overbooking; garantida também no banco (constraint), não só na validação.
- **Somente JSON (parser e renderer)**: cumpre "todos os retornos em JSON" e reduz superfície (sem formulários/HTML).
- **Settings por variáveis de ambiente**: mesma imagem em staging e produção; falha cedo se faltar segredo.
- **Docker multi-stage, usuário não-root, healthcheck**: imagem menor e mais segura.
- **Ruff**: lint e formatação rápidos em um só tool.
- Erros encontrados, decisões e melhorias propostas: [`docs/DECISIONS.md`](docs/DECISIONS.md).

## Uso de IA e Refatoração
> ⚠️ **Revise e ajuste esta seção com a sua experiência real antes de enviar** — o desafio avalia a honestidade desse relato.

**Onde a IA foi usada:** o Claude (Anthropic) foi usado para gerar a estrutura inicial do projeto (apps, serializers, viewsets), os testes, o
Dockerfile/Compose, os workflows do GitHub Actions e a primeira versão desta documentação. Nenhum segredo, credencial ou dado pessoal real foi enviado nos prompts.

**Falhas/limitações encontradas e como foram refatoradas:**
- *Testes*: a primeira versão enviava corpos `multipart` ao endpoint de login, que (corretamente) só aceita JSON → `415`. Corrigido com `format="json"`.
- *Testes*: `force_authenticate(None)` tenta acessar sessões (que o projeto não usa por ser stateless) e quebrava os testes de `401`. Substituído por um `APIClient()` novo, sem credenciais.
- *Documentação OpenAPI*: o `HealthView` gerou erro no `drf-spectacular` (serializer indefinido). Adicionado `inline_serializer`; schema agora valida sem avisos.
- *Dependências*: limites do tipo `^0.28` em pacotes 0.x impediam versões novas (`drf-spectacular`, `ruff`); relaxados para `>=`, com `poetry.lock` fixando as versões testadas.
- *Lint*: linhas longas e imports fora de ordem; corrigidos com `ruff check --fix` e `ruff format`.
- *Validação manual*: toda a suíte foi executada em SQLite e em PostgreSQL 16 real, além de um fluxo ponta a ponta com `curl` (login → criar profissional → criar consulta → buscar por `professional_id`).
- *Verificação no GitHub*: o build da imagem Docker e o pipeline do GitHub Actions não puderam ser executados no ambiente de geração; foram validados depois, no primeiro run (lint, testes em PostgreSQL com cobertura e build Docker, todos verdes) e testados manualmente no Codespaces.
- *Erro `502` no Swagger (Codespaces)*: `/api/schema/` falhava atrás do proxy do Codespaces. A causa era o acento no título da API (`Saúde`), que o drf-spectacular usa no nome do arquivo do cabeçalho `Content-Disposition` (byte não-ASCII). A IA não previu isso; diagnostiquei pelo `curl -i` e refatorei o título para ASCII (`Lacrei Saude`), regenerando o `docs/openapi.yml`.

## Licença
Projeto de avaliação técnica — uso educacional.
