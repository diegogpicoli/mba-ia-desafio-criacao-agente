# persistencia-sessao Specification

## Purpose

Garante que conversas, eventos e confirmações pendentes sobrevivem ao reinício da API e que a mesma sessão continua funcionando depois dele (Garantia 3).

## Requirements

### Requirement: Eventos preservados no reinício
Depois de parar a API com Ctrl+C e subir de novo com o mesmo comando, `GET /sessoes/{id}/eventos` MUST devolver exatamente os mesmos eventos de antes, na mesma quantidade. A subida MUST NOT gravar eventos novos nas sessões existentes.

#### Scenario: Contagem igual após reinício
- **GIVEN** a sessão S1 tinha N eventos
- **WHEN** a API é parada com Ctrl+C e subida de novo, sem restaurar os dados
- **THEN** `GET /sessoes/{S1}/eventos` devolve N eventos

### Requirement: Sessão continua aceitando mensagens após reinício
Uma sessão criada antes do reinício MUST aceitar novas mensagens depois dele, com o mesmo apartamento, e os novos eventos MUST ser acrescentados aos anteriores.

#### Scenario: Nova mensagem depois do reinício
- **GIVEN** a API foi reiniciada
- **WHEN** o avaliador envia "Quais são as minhas reservas agora?" na sessão S1
- **THEN** a resposta é `200` e a quantidade de eventos de S1 aumenta

### Requirement: Confirmação pendente sobrevive ao reinício
Uma confirmação pendente antes do reinício MUST continuar listada como pendente depois dele, e aprová-la MUST executar a ação exatamente uma vez.

#### Scenario: Aprovação depois do reinício
- **GIVEN** a reserva do salão para uma data livre ficou pendente e a API foi reiniciada
- **WHEN** o avaliador aprova a confirmação pelo mesmo `id`
- **THEN** a resposta é `200` e a reserva aparece exatamente uma vez nas rotas de verificação
