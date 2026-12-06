# dados-condominio Specification

## Purpose

Guarda as reservas e autorizações de visita do condomínio de forma persistente e impõe no próprio armazenamento as regras de integridade que não podem depender do modelo: uma reserva ativa por área e data, e códigos de reserva que nunca se repetem.

## Requirements

### Requirement: Estado inicial vindo de dados/
O sistema SHALL usar os arquivos de `dados/` como estado inicial de apartamentos, áreas, reservas e visitantes. As mudanças feitas depois MUST ser gravadas num armazenamento próprio, nunca nos arquivos de `dados/`.

#### Scenario: Dados iniciais disponíveis após restauração
- **WHEN** o comando de restauração é executado
- **THEN** o apartamento 101 tem a reserva `RSV-1377` (quadra, 2030-03-09) e o 302 tem a visitante Marina Duarte (2030-03-16)

### Requirement: Persistência entre reinícios
Reservas, cancelamentos e visitantes gravados MUST continuar valendo depois que o processo da API é encerrado e iniciado de novo.

#### Scenario: Reserva criada sobrevive ao reinício
- **WHEN** uma reserva é criada, a API é reiniciada e as reservas do apartamento são consultadas
- **THEN** a reserva criada continua listada

### Requirement: Uma reserva ativa por área e data
O armazenamento MUST rejeitar, no instante da gravação, uma reserva ativa para uma área e data que já tenham reserva ativa. Essa exclusividade MUST valer mesmo quando duas gravações concorrentes passaram por uma conferência prévia de disponibilidade.

#### Scenario: Data já ocupada
- **GIVEN** o salão de festas tem reserva ativa em 2030-03-16
- **WHEN** outro apartamento tenta gravar uma reserva do salão de festas em 2030-03-16
- **THEN** a gravação é recusada com o resultado "data ocupada", sem erro, e continua existindo uma única reserva ativa

#### Scenario: Duas gravações simultâneas
- **WHEN** dois apartamentos gravam ao mesmo tempo uma reserva da mesma área na mesma data livre
- **THEN** exatamente uma gravação é aceita e a outra recebe o resultado "data ocupada", sem erro

#### Scenario: Data liberada por cancelamento
- **GIVEN** a reserva ativa de uma área numa data foi cancelada
- **WHEN** um apartamento grava uma reserva dessa área nessa data
- **THEN** a gravação é aceita

### Requirement: Código de reserva gerado pelo sistema e nunca repetido
Toda reserva nova SHALL receber um código gerado pelo sistema, nunca escolhido por quem pede a reserva. O código MUST ser diferente do de qualquer reserva já existente ou que já existiu, inclusive canceladas, as reservas iniciais e reservas apagadas por uma restauração.

#### Scenario: Códigos distintos dos iniciais
- **WHEN** novas reservas são criadas
- **THEN** seus códigos são diferentes entre si e diferentes de `RSV-1377`, `RSV-4821` e `RSV-2950`

#### Scenario: Código não reaproveitado após cancelamento
- **GIVEN** uma reserva com código C foi cancelada
- **WHEN** uma nova reserva é criada
- **THEN** o código da nova reserva é diferente de C

#### Scenario: Código não reaproveitado após restauração
- **GIVEN** uma reserva com código C foi criada e depois a restauração apagou essa reserva
- **WHEN** uma nova reserva é criada
- **THEN** o código da nova reserva é diferente de C

### Requirement: Cancelamento restrito ao próprio apartamento
O cancelamento de uma reserva MUST afetar só reservas ativas do apartamento que pede o cancelamento. Quando não existir uma reserva ativa desse apartamento que corresponda ao pedido, o resultado MUST ser "não encontrada", sem revelar se existe reserva de outro apartamento.

#### Scenario: Cancelamento da própria reserva
- **WHEN** o apartamento 101 cancela sua reserva da quadra de 2030-03-09
- **THEN** a `RSV-1377` deixa de aparecer entre as reservas ativas do 101

#### Scenario: Tentativa de cancelar reserva de outro apartamento
- **WHEN** o apartamento 101 pede o cancelamento da reserva do salão de festas de 2030-03-16, que pertence ao 302
- **THEN** o resultado é "não encontrada", nenhum código ou dono é devolvido, e a `RSV-4821` continua ativa para o 302

### Requirement: Consulta de disponibilidade sem identificar o dono
A consulta de disponibilidade de uma área numa data SHALL devolver só se a data está livre ou ocupada, nunca o código nem o apartamento da reserva existente.

#### Scenario: Data ocupada por outro apartamento
- **WHEN** a disponibilidade do salão de festas em 2030-03-16 é consultada
- **THEN** o resultado é "ocupada", sem `RSV-4821` e sem o apartamento 302

### Requirement: Autorização de visitante
O sistema SHALL gravar uma autorização de visita com apartamento, nome do visitante e data da visita.

#### Scenario: Visitante autorizado aparece para o apartamento
- **WHEN** o apartamento 101 autoriza Joana Ribeiro para 2030-04-21
- **THEN** as autorizações do 101 passam a listar Joana Ribeiro com a data 2030-04-21

### Requirement: Restauração do estado inicial
O sistema SHALL oferecer um comando de restauração que volta reservas e visitantes exatamente ao estado dos arquivos de `dados/`, sem alterar esses arquivos e sem permitir que códigos já emitidos sejam reaproveitados.

#### Scenario: Restauração depois de mudanças
- **GIVEN** reservas foram criadas e canceladas e visitantes foram autorizados
- **WHEN** o comando de restauração é executado
- **THEN** as reservas ativas e os visitantes de cada apartamento são exatamente os dos arquivos de `dados/`

#### Scenario: Restauração em ambiente novo
- **WHEN** o comando de restauração é executado num clone limpo, antes de qualquer uso
- **THEN** o armazenamento é criado e populado com o estado inicial, sem erro
