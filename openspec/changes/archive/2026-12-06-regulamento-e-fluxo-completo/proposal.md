# Proposal

## Why

Duas garantias ainda não estão provadas. A **Garantia 4** pede que o assistente responda dúvidas do regulamento sem que nenhum evento da sessão contenha trechos de capítulos de outros assuntos, e sem o regulamento nas instruções do agente principal. Isso exige um especialista com contexto isolado e uma busca que devolva um único capítulo. A **Garantia 5** já vale no banco (índice único parcial), mas o passo 14 exige prová-la pela API: duas sessões aprovando a mesma área e data ao mesmo tempo, as duas respondendo `200` e exatamente uma reserva gravada.

A revisão da topologia mostrou também um risco para o passo 12. Hoje a mensagem seguinte vai para o último especialista que respondeu, e ele só devolve a conversa à recepção se o modelo seguir a instrução. Uma pergunta sobre a piscina logo depois do passo 11 cairia no especialista de visitantes. Esta mudança torna esse encaminhamento determinístico.

Por fim, falta um roteiro que execute os passos 1 a 14 inteiros, incluindo o reinício do passo 13, para que a entrega final seja verificada de ponta a ponta.

## What Changes

- Novo especialista `regulamento` com a tool `consultar_regulamento(pergunta)`. A tool divide `dados/regulamento.md` por capítulo (`## Capítulo ...`) e devolve **somente o capítulo mais relevante**, sem texto de outros capítulos.
- O especialista `regulamento` é acionado pela `recepcao` como **tool de agente** (`AgentTool`), que roda numa sessão própria em memória. Assim, o texto do capítulo nunca entra nos eventos da sessão do morador; só a pergunta e a resposta final entram.
- A instrução da `recepcao` não contém nenhum texto do regulamento, só a orientação de usar o especialista para dúvidas de regras.
- `reservas` e `visitantes` deixam de poder transferir de volta (`disallow_transfer_to_parent`, `disallow_transfer_to_peers`). Com isso, o Runner sempre começa cada mensagem nova pela `recepcao`, e a retomada de confirmações continua indo ao autor do pedido.
- Prova da disputa simultânea pela API (Garantia 5) e ajustes se ela expuser erro de servidor (lock no SQLite de sessões, exceções não tratadas).
- `scripts/verificar_fluxo.py` passa a cobrir os passos 1 a 14:
  - com reinício automático da API (`--gerenciar-servidor`);
  - ou em duas fases, para um Ctrl+C manual de verdade (`--ate-passo 12` e `--desde-passo 13`).

### Fora de escopo (entra em mudanças futuras)

- README final com Arquitetura, Garantias (arquivo e trecho de cada uma) e Como rodar, e a conferência do passo 15 num clone limpo do GitHub: mudança `readme-entrega`.

## Capabilities

### New Capabilities
- `consulta-regulamento`: respostas a dúvidas com base em `dados/regulamento.md`, consultado por capítulo, sem trechos de outros assuntos nos eventos e sem o regulamento nas instruções do agente principal (Garantia 4).

### Modified Capabilities
- `assistente-agentes`: entra o terceiro especialista (`regulamento`, acionado como tool), e toda mensagem nova passa a ser recebida pela `recepcao`.
- `confirmacao-acoes`: entra o requisito de aprovações simultâneas em sessões diferentes para a mesma área e data, com uma vencedora e uma recusa normal (Garantia 5 pela API).

## Impact

- Novos módulos: `src/aurora/regulamento.py` (leitura e busca por capítulo) e o agente `regulamento` em `agentes.py`.
- `agentes.py`: flags de transferência dos especialistas e `AgentTool(regulamento)` nas tools da `recepcao`.
- `scripts/verificar_fluxo.py`: passos 12 a 14 e os modos de reinício.
- Custo de cota: cada pergunta ao regulamento faz pelo menos duas chamadas ao modelo (recepção e especialista), e cada mensagem passa pela recepção. O roteiro completo leva vários minutos no free tier (15 requisições por minuto), coberto pela retentativa já existente.
