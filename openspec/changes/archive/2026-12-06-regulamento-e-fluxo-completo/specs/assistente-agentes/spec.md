# Spec Delta

## ADDED Requirements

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
