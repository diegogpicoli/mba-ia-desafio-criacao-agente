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

### Requirement: Especialista do regulamento acionado como tool
O assistente SHALL ter um especialista do regulamento, acionado pelo agente principal como tool. A execução desse especialista MUST acontecer num contexto isolado, de modo que só a pergunta enviada a ele e a resposta final dele entrem nos eventos da sessão do morador.

#### Scenario: Dúvida de regra
- **WHEN** o morador faz uma pergunta sobre o regulamento
- **THEN** os eventos da sessão mostram o agente principal chamando o especialista do regulamento e recebendo a resposta, sem os eventos internos do especialista

### Requirement: Mensagem nova começa pela recepção
Toda mensagem nova do morador MUST ser recebida primeiro pelo agente principal, mesmo que o último a responder tenha sido um especialista. As respostas de confirmação continuam indo ao especialista que pediu a confirmação.

#### Scenario: Pergunta de regra depois de um pedido de visitante
- **GIVEN** o último a responder na sessão foi o especialista de visitantes
- **WHEN** o morador pergunta "Até que horas a piscina funciona aos domingos?"
- **THEN** quem recebe a mensagem é o agente principal, que aciona o especialista do regulamento

#### Scenario: Confirmação volta ao especialista
- **GIVEN** o especialista de reservas pediu confirmação de uma reserva
- **WHEN** o avaliador aprova pela rota de confirmações
- **THEN** a aprovação é processada pelo especialista de reservas e a reserva é gravada exatamente uma vez
