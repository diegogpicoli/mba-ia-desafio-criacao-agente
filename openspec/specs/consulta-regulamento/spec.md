# consulta-regulamento Specification

## Purpose

Permite ao assistente responder dúvidas sobre o regulamento interno com base em `dados/regulamento.md`, consultando só o capítulo do assunto, sem carregar o regulamento no histórico da sessão nem nas instruções do agente principal (Garantia 4).

## Requirements

### Requirement: Resposta baseada no regulamento
O assistente SHALL responder dúvidas sobre regras do condomínio com base no texto de `dados/regulamento.md`, nunca de memória.

#### Scenario: Horário da piscina aos domingos
- **WHEN** o morador pergunta "Até que horas a piscina funciona aos domingos?"
- **THEN** a resposta traz o horário de fechamento que consta no regulamento para domingos (20h)

### Requirement: Consulta por capítulo
A consulta ao regulamento MUST devolver no máximo um capítulo, o mais relevante para a pergunta. Ela MUST NOT devolver texto de outros capítulos, nem títulos ou listas de outros capítulos.

#### Scenario: Pergunta sobre a piscina
- **WHEN** a consulta recebe uma pergunta sobre o horário da piscina
- **THEN** o resultado contém só o Capítulo IV (Piscina)

#### Scenario: Pergunta sem capítulo correspondente
- **WHEN** a consulta recebe uma pergunta que não corresponde a nenhum capítulo
- **THEN** o resultado informa que nada foi encontrado e não devolve texto do regulamento

### Requirement: Nenhum trecho de outro assunto nos eventos
Nenhum evento da sessão do morador MUST conter trechos de capítulos do regulamento que tratam de assuntos diferentes do perguntado.

#### Scenario: Eventos depois da pergunta sobre a piscina
- **GIVEN** a sessão S1 passou pelos passos 2 a 11 do fluxo do avaliador e depois perguntou sobre a piscina aos domingos
- **WHEN** o avaliador lê `GET /sessoes/{S1}/eventos`
- **THEN** os eventos incluem as chamadas de tool dos passos anteriores e não contêm nenhuma frase de capítulos do regulamento além do Capítulo IV

### Requirement: Regulamento fora das instruções do agente principal
As instruções do agente principal MUST NOT conter o texto do regulamento nem trechos dele. O texto só é lido pela tool de consulta do especialista.

#### Scenario: Inspeção das instruções
- **WHEN** a instrução do agente principal é inspecionada
- **THEN** ela não contém nenhum artigo nem frase de `dados/regulamento.md`
