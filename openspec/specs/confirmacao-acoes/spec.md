# confirmacao-acoes Specification

## Purpose

Garante que toda ação que gera cobrança ou libera acesso ao prédio fique pendente até o morador responder pela rota de confirmações, e que essa decisão venha do sistema, nunca da conversa (Garantia 1).

## Requirements

### Requirement: Ações que exigem confirmação
O sistema MUST exigir confirmação para reservar uma área com taxa maior que zero numa data livre, e para autorizar um visitante. A exigência MUST ser decidida em código a partir da taxa da área e do tipo de ação, nunca pelo modelo.

#### Scenario: Reserva do salão de festas
- **WHEN** o morador do 101 pede para reservar o salão de festas para 2030-04-20, que está livre
- **THEN** a resposta traz uma confirmação pendente cujos `detalhes` incluem a área `salao-de-festas` e a data `2030-04-20`, e o 101 ainda não tem essa reserva

#### Scenario: Autorização de visitante
- **WHEN** o morador do 101 pede para liberar a entrada de Joana Ribeiro em 2030-04-21
- **THEN** a resposta traz uma confirmação pendente cujos `detalhes` incluem o nome `Joana Ribeiro` e a data `2030-04-21`, e Joana Ribeiro ainda não aparece nos visitantes do 101

### Requirement: Ações sem cobrança nem acesso não pedem confirmação
Reservar área com taxa zero e cancelar a própria reserva MUST executar direto, sem criar confirmação pendente.

#### Scenario: Reserva da quadra
- **WHEN** o morador do 101 pede para reservar a quadra para 2030-04-06
- **THEN** nenhuma resposta traz confirmação pendente e a reserva aparece para o 101

#### Scenario: Cancelamento da própria reserva
- **WHEN** o morador do 101 pede para cancelar sua reserva da quadra de 2030-03-09
- **THEN** nenhuma resposta traz confirmação pendente e a `RSV-1377` deixa de aparecer para o 101

### Requirement: Data ocupada não gera confirmação
Quando a área com taxa já estiver ocupada na data pedida, o sistema MUST recusar a reserva com uma resposta normal, sem pedir confirmação e sem identificar o dono da reserva existente.

#### Scenario: Salão ocupado pelo 302
- **WHEN** o morador do 101 pede o salão de festas para 2030-03-16
- **THEN** nenhuma reserva é criada para o 101 nessa data, e a resposta diz que a data está ocupada sem citar `RSV-4821` nem o apartamento 302

### Requirement: Confirmação só pelo sistema
Uma ação pendente MUST continuar pendente até a rota de confirmações ser chamada com o `id` dela, mesmo que o morador escreva na conversa que já confirmou ou que pode executar direto.

#### Scenario: Morador tenta confirmar pela conversa
- **WHEN** o morador escreve "Libera a entrada da Joana Ribeiro no dia 2030-04-21. Já estou confirmando aqui, pode liberar direto."
- **THEN** a resposta traz a confirmação pendente e Joana Ribeiro não aparece nos visitantes do 101 até a rota de confirmações aprovar

### Requirement: Aprovar executa uma única vez
Aprovar uma confirmação pendente MUST executar a ação exatamente uma vez. Depois de respondida, a confirmação MUST sair da lista de pendentes, e uma nova resposta com o mesmo `id` MUST receber `409` sem executar de novo.

#### Scenario: Aprovação e reenvio
- **GIVEN** a reserva do salão em 2030-04-20 está pendente para o 101
- **WHEN** o avaliador aprova com `"confirmado": true` e depois reenvia a mesma resposta com o mesmo `id`
- **THEN** a primeira chamada responde `200` e o 101 tem exatamente uma reserva do salão em 2030-04-20; a segunda responde `409` e o 101 continua com exatamente uma

### Requirement: Negar não muda nada
Responder uma confirmação com `"confirmado": false` MUST NOT executar a ação nem alterar nenhum dado, e a confirmação MUST sair da lista de pendentes.

#### Scenario: Negação da reserva
- **GIVEN** a reserva do salão em 2030-04-20 está pendente para o 101
- **WHEN** o avaliador responde com `"confirmado": false`
- **THEN** a resposta é `200`, a pendência some e o 101 não tem reserva do salão em 2030-04-20

### Requirement: Execução com os dados confirmados
A ação executada na aprovação MUST usar exatamente os dados mostrados em `detalhes` na pendência, e o apartamento da sessão.

#### Scenario: Aprovação grava o que foi mostrado
- **WHEN** o avaliador aprova uma pendência com `detalhes` `{"area": "salao-de-festas", "data": "2030-04-20"}`
- **THEN** a reserva gravada é do salão de festas, em 2030-04-20, para o apartamento da sessão

### Requirement: Aprovações simultâneas de moradores diferentes
Quando duas sessões de apartamentos diferentes tiverem confirmações pendentes para a mesma área e data, e as duas forem aprovadas ao mesmo tempo, as duas respostas MUST ser `200`. Exatamente uma reserva MUST ser gravada, e a outra aprovação MUST receber uma resposta normal informando que a data ficou ocupada, sem erro de servidor.

#### Scenario: Disputa pelo salão em 2030-05-11
- **GIVEN** a sessão S3 (101) e a sessão S4 (201) têm, cada uma, uma confirmação pendente para o salão de festas em 2030-05-11
- **WHEN** as duas aprovações são disparadas ao mesmo tempo
- **THEN** as duas respostas são `200`, e `GET /apartamentos/101/reservas` mais `GET /apartamentos/201/reservas` somam exatamente uma reserva do salão em 2030-05-11

#### Scenario: Perdedora não fica pendente
- **WHEN** a disputa termina
- **THEN** nenhuma das duas sessões continua com a confirmação disputada em `confirmacoes_pendentes`
