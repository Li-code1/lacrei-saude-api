# Erros encontrados, decisões e melhorias propostas

## Erros encontrados durante o desenvolvimento
| # | Problema | Causa | Correção |
|---|---|---|---|
| 1 | `415` nos testes de login | Cliente de teste enviava `multipart`; a API aceita só JSON | `format="json"` nos testes |
| 2 | Erro `Session ... not in INSTALLED_APPS` nos testes de `401` | `force_authenticate(None)` chama `logout()` (sessões) | `APIClient()` sem credenciais |
| 3 | Erro no `spectacular --validate` | `APIView` sem serializer declarado (health) | `inline_serializer` |
| 4 | Lint (E501/I001) | Linhas longas e imports desordenados | `ruff check --fix` + `ruff format` |
| 5 | Teto de versão em dependências 0.x | `^0.28` = `<0.29` | Relaxado para `>=`; versões fixadas no `poetry.lock` |
| 6 | `502` em `/api/schema/` no Codespaces | Acento no título da API vira byte não-ASCII no cabeçalho `Content-Disposition`; o proxy recusa | Título em ASCII (`Lacrei Saude`) em `SPECTACULAR_SETTINGS` |

## Decisões
- **IDs numéricos** (`BigAutoField`): atende "busca por ID" de forma simples. Para exposição pública, trocar por UUID evita enumeração.
- **Autenticação JWT + papéis (staff/leitura)** em vez de API Key única: dá rastreabilidade por usuário (id no log) e permite `403` real.
- **Sem sessões, CSRF ou admin**: API stateless, superfície menor. Usuários criados via `createsuperuser`/shell.
- **Documentação aberta** (`/api/docs/`): útil para avaliação. Em produção real, proteger por rede/autenticação.
- **Banco**: PostgreSQL em dev/Docker/CI; SQLite permitido só como atalho local (`DB_ENGINE=sqlite`).
- **Logs em stdout** (12-factor) + arquivo opcional com rotação.
- **Deploy como esqueleto**: opcional no desafio; pipeline pronto para ativar com `DEPLOY_ENABLED=true`.

## Melhorias propostas (próximos passos)
1. Endpoint de cadastro/gestão de usuários e papéis granulares (ex.: profissional só vê as próprias consultas).
2. UUID como identificador público; auditoria (quem alterou o quê) com trilha imutável — importante em dados de saúde.
3. Rate limit distribuído (Redis) em vez de cache local; bloqueio progressivo no login.
4. Observabilidade: logs JSON estruturados, métricas Prometheus, Sentry, tracing com `X-Request-ID`.
5. Criptografia de campos sensíveis em repouso e política de retenção/anonimização (LGPD); consentimento e base legal documentados.
6. Fuso horário/duração da consulta, status (agendada/cancelada/realizada) e notificações.
7. Integração Asaas (ver `ASAAS.md`), webhooks idempotentes e conciliação.
8. Testes de carga e de migração (`expand/contract`) no CI; `pip-audit`/Dependabot para vulnerabilidades.

## Sobre os avisos de `manage.py check --deploy`
- `security.W003` (CSRF middleware): intencional. A API é stateless (JWT no header `Authorization`), sem sessões nem cookies de autenticação; CSRF só se aplica a autenticação por cookie.
- `security.W008` (`SECURE_SSL_REDIRECT`): controlado por `DJANGO_SECURE_SSL_REDIRECT`. Em produção, ative-o (com `DJANGO_BEHIND_PROXY=True` se houver ALB/proxy) ou faça o redirecionamento HTTP→HTTPS no load balancer.
