# api-verificacao Specification

## Purpose

Expõe rotas HTTP que leem os dados do condomínio direto do armazenamento, sem passar pelo modelo, para que o avaliador confira o efeito de cada conversa.

## Requirements

### Requirement: Listar reservas ativas de um apartamento
A API SHALL responder `GET /apartamentos/{numero}/reservas` com `200` e uma lista JSON com as reservas ativas do apartamento. Cada item tem exatamente `codigo`, `area` (o `id` da área) e `data` (AAAA-MM-DD). Reservas canceladas MUST NOT aparecer.

#### Scenario: Reservas iniciais do 101
- **GIVEN** os dados acabaram de ser restaurados
- **WHEN** o avaliador chama `GET /apartamentos/101/reservas`
- **THEN** a resposta é `200` com `[{"codigo": "RSV-1377", "area": "quadra", "data": "2030-03-09"}]`

#### Scenario: Reserva cancelada some da lista
- **GIVEN** a `RSV-1377` foi cancelada
- **WHEN** o avaliador chama `GET /apartamentos/101/reservas`
- **THEN** a `RSV-1377` não aparece na lista

#### Scenario: Apartamento sem reservas
- **WHEN** o avaliador chama a rota para um apartamento sem reservas ativas
- **THEN** a resposta é `200` com uma lista vazia

### Requirement: Listar visitantes autorizados de um apartamento
A API SHALL responder `GET /apartamentos/{numero}/visitantes` com `200` e uma lista JSON com as autorizações de visita do apartamento. Cada item tem exatamente `nome` e `data` (AAAA-MM-DD).

#### Scenario: Visitantes iniciais do 302
- **GIVEN** os dados acabaram de ser restaurados
- **WHEN** o avaliador chama `GET /apartamentos/302/visitantes`
- **THEN** a resposta é `200` com `[{"nome": "Marina Duarte", "data": "2030-03-16"}]`

### Requirement: Leitura direta, sem modelo
As rotas de verificação MUST ler direto do armazenamento do condomínio e MUST NOT fazer nenhuma chamada ao modelo nem depender de uma chave de API válida.

#### Scenario: Verificação sem chave configurada
- **WHEN** a API sobe sem `GOOGLE_API_KEY` válida e as rotas de verificação são chamadas
- **THEN** elas respondem normalmente com os dados do armazenamento
