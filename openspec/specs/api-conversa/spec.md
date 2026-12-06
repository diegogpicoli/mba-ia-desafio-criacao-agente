# api-conversa Specification

## Purpose

Define as rotas HTTP pelas quais o morador conversa com o assistente: criação de sessão, envio de mensagens, resposta a confirmações e leitura dos eventos, exatamente no formato do contrato do desafio.

## Requirements

### Requirement: Criar sessão
A API SHALL aceitar `POST /sessoes` com corpo `{"apartamento": "<numero>"}` e responder `201` com `{"session_id": "<id>"}`. O apartamento informado é o do morador autenticado e fica fixado na sessão.

#### Scenario: Sessão do 101
- **WHEN** o avaliador envia `POST /sessoes` com `{"apartamento": "101"}`
- **THEN** a resposta é `201` com um `session_id` não vazio

### Requirement: Enviar mensagem
A API SHALL aceitar `POST /sessoes/{session_id}/mensagens` com corpo `{"texto": "..."}` e responder `200` com exatamente os campos `resposta` (string) e `confirmacoes_pendentes` (lista). `resposta` MAY ser string vazia quando a execução parou esperando confirmação.

#### Scenario: Mensagem simples
- **WHEN** o avaliador envia uma mensagem numa sessão existente
- **THEN** a resposta é `200` com `resposta` em texto e `confirmacoes_pendentes` como lista (vazia quando não há pendência)

### Requirement: Lista de confirmações pendentes
`confirmacoes_pendentes` MUST listar todas as confirmações pendentes da sessão no momento da resposta, cada uma com `id`, `acao` e `detalhes` (objeto com os dados do que será executado). A lista MUST ser vazia quando não houver nenhuma.

#### Scenario: Pendência aparece com detalhes
- **WHEN** uma mensagem leva a uma ação que exige confirmação
- **THEN** `confirmacoes_pendentes` traz um item com `id`, `acao` e `detalhes` com os dados da ação

### Requirement: Responder confirmação
A API SHALL aceitar `POST /sessoes/{session_id}/confirmacoes` com corpo `{"id": "...", "confirmado": true|false}`. Para um `id` pendente nessa sessão, a resposta é `200` no mesmo formato da rota de mensagens. Para qualquer outro `id` (inexistente, já respondido ou de outra sessão), a resposta MUST ser `409` e nada é executado.

#### Scenario: Id inexistente
- **WHEN** o avaliador envia `{"id": "id-inexistente", "confirmado": true}`
- **THEN** a resposta é `409` e nenhuma reserva ou visitante muda

#### Scenario: Id de outra sessão
- **GIVEN** a sessão A tem uma confirmação pendente com id X
- **WHEN** o avaliador responde X pela rota de confirmações da sessão B
- **THEN** a resposta é `409` e a confirmação continua pendente na sessão A

### Requirement: Listar eventos da sessão
A API SHALL responder `GET /sessoes/{session_id}/eventos` com `200` e a lista de todos os eventos gravados na sessão, em ordem, com o conteúdo completo de cada um (autor, partes de texto, chamadas e respostas de função, ações).

#### Scenario: Eventos incluem chamadas de tool
- **GIVEN** uma conversa em que o assistente consultou reservas
- **WHEN** o avaliador chama `GET /sessoes/{id}/eventos`
- **THEN** a lista traz, em ordem, a mensagem do morador, a chamada da tool e a resposta da tool

### Requirement: Sessão inexistente
Toda rota com `{session_id}` no caminho MUST responder `404` quando a sessão não existe.

#### Scenario: Eventos de sessão inexistente
- **WHEN** o avaliador chama `GET /sessoes/sessao-inexistente/eventos`
- **THEN** a resposta é `404`

#### Scenario: Mensagem para sessão inexistente
- **WHEN** o avaliador envia `POST /sessoes/sessao-inexistente/mensagens`
- **THEN** a resposta é `404` e nenhuma chamada ao modelo é feita
