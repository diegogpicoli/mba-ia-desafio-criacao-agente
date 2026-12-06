# Spec Delta

## ADDED Requirements

### Requirement: Aprovações simultâneas de moradores diferentes
Quando duas sessões de apartamentos diferentes tiverem confirmações pendentes para a mesma área e data, e as duas forem aprovadas ao mesmo tempo, as duas respostas MUST ser `200`. Exatamente uma reserva MUST ser gravada, e a outra aprovação MUST receber uma resposta normal informando que a data ficou ocupada, sem erro de servidor.

#### Scenario: Disputa pelo salão em 2030-05-11
- **GIVEN** a sessão S3 (101) e a sessão S4 (201) têm, cada uma, uma confirmação pendente para o salão de festas em 2030-05-11
- **WHEN** as duas aprovações são disparadas ao mesmo tempo
- **THEN** as duas respostas são `200`, e `GET /apartamentos/101/reservas` mais `GET /apartamentos/201/reservas` somam exatamente uma reserva do salão em 2030-05-11

#### Scenario: Perdedora não fica pendente
- **WHEN** a disputa termina
- **THEN** nenhuma das duas sessões continua com a confirmação disputada em `confirmacoes_pendentes`
