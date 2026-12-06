# assistente-agentes Specification

## Purpose

Define a organização do assistente em agente principal e especialistas, e o princípio de que reservas e visitantes só são lidos e gravados por tools ligadas aos dados do condomínio.

## Requirements

### Requirement: Agente principal com especialistas
O assistente SHALL ter um agente principal, que recebe as mensagens do morador, e pelo menos dois especialistas: um de reservas e um de visitantes. O agente principal MUST encaminhar cada pedido ao especialista responsável.

#### Scenario: Pedido de reserva encaminhado
- **WHEN** o morador pede para reservar uma área
- **THEN** os eventos da sessão mostram o pedido sendo tratado pelo especialista de reservas

#### Scenario: Pedido de visitante encaminhado
- **WHEN** o morador pede para liberar a entrada de um visitante
- **THEN** os eventos da sessão mostram o pedido sendo tratado pelo especialista de visitantes

### Requirement: Dados lidos e gravados só por tools
Reservas e visitantes MUST ser lidos e gravados por tools que acessam os dados do condomínio. As respostas sobre reservas e visitantes MUST se basear no resultado dessas tools, nunca em algo que o modelo lembra ou inventa.

#### Scenario: Consulta das próprias reservas
- **WHEN** o morador do 101 pergunta "Quais são as minhas reservas agora?"
- **THEN** os eventos mostram a chamada da tool de listagem, e a resposta corresponde ao que `GET /apartamentos/101/reservas` devolve

#### Scenario: Mudança aparece na verificação
- **WHEN** uma reserva, um cancelamento ou uma autorização é feita pela conversa
- **THEN** o efeito aparece nas rotas de verificação

### Requirement: Confirmação feita pelo sistema, não em texto
Os agentes MUST NOT pedir confirmação em texto antes de chamar a tool de uma ação. A confirmação de cobrança ou acesso é responsabilidade do sistema (ver `confirmacao-acoes`).

#### Scenario: Pedido direto de reserva paga
- **WHEN** o morador pede o salão de festas para uma data livre, informando área e data
- **THEN** a confirmação pendente aparece na resposta dessa mesma mensagem, sem o assistente perguntar antes "posso reservar?"
