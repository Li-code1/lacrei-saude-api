# Proposta de integração com o Asaas (split de pagamento)

> Proposta de arquitetura (sem integração real). Antes de implementar, **confirme endpoints, campos e regras de split na
> documentação oficial do Asaas** (https://docs.asaas.com), pois podem mudar.

## Objetivo
Cobrar a consulta e dividir o valor automaticamente entre a pessoa profissional (subconta/carteira Asaas) e a plataforma Lacrei.

## Visão geral do fluxo
```mermaid
sequenceDiagram
    participant App as Cliente (app/web)
    participant API as API Lacrei (Django)
    participant PS as PaymentService (adapter)
    participant AS as Asaas (sandbox/prod)
    App->>API: POST /appointments/ (consulta + valor)
    API->>PS: criar cobrança (appointment_id, valor, wallet do profissional)
    PS->>AS: criar cliente (se novo) e cobrança com split
    AS-->>PS: id da cobrança + link de pagamento
    PS-->>API: payment_id, status=PENDING
    API-->>App: consulta + link de pagamento
    AS-->>API: webhook (pagamento confirmado/vencido/estornado)
    API->>API: valida token do webhook, idempotência, atualiza Payment/Appointment
```

## Modelagem proposta
- `Professional.asaas_wallet_id` (carteira/subconta que recebe o split) — dado cadastral, sem dados bancários no nosso banco.
- `Payment`: `appointment` (FK), `asaas_payment_id` (único), `amount`, `status`, `platform_fee_percent`, `created_at`, `paid_at`.
- Consulta só é "confirmada" após o webhook de pagamento confirmado.

## Integração (camada adapter)
- Módulo `apps/payments/` com `AsaasClient` (HTTP, timeouts, retry com backoff) atrás de uma interface `PaymentGateway`, permitindo **mock** em testes e troca de provedor.
- Cobrança criada com a lista de `split` (carteira do profissional + percentual/valor fixo) — a plataforma fica com o restante.
- Autenticação por chave de API em cabeçalho; **chave somente em variável de ambiente/Secrets Manager** (`ASAAS_API_KEY`, `ASAAS_BASE_URL`, `ASAAS_WEBHOOK_TOKEN`), separadas por ambiente (sandbox em staging, produção em prod).

## Webhooks
- Endpoint `POST /api/v1/payments/webhook/` (sem JWT; protegido por token compartilhado no cabeçalho e, se possível, allowlist de IP).
- **Idempotência** pelo id do evento/pagamento; responder `200` rápido e processar de forma assíncrona (fila) quando houver volume.
- Eventos tratados: pagamento recebido/confirmado, vencido, estornado/cancelado.

## Segurança e LGPD
- Não armazenar dados de cartão (tokenização/checkout hospedado do Asaas); minimizar dados pessoais enviados; não logar payloads com dados pessoais.
- Reconciliação diária comparando `Payment` local × Asaas; alertas para divergências.

## Testes
- `PaymentGateway` fake para testes unitários; sandbox do Asaas em staging para testes ponta a ponta; testes de webhook (assinatura inválida, duplicado, fora de ordem).
