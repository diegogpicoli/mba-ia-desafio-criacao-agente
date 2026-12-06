# Design

## Context

Estado atual (mudanças arquivadas): `recepcao` com os sub-agentes `reservas` e `visitantes` (transferência), todos com `criar_modelo()` (Gemini com retentativa); confirmação pelo ADK com pendências lidas dos eventos; sessões em `SqliteSessionService`; `scripts/verificar_fluxo.py` cobre os passos 1 a 11. A leitura do ADK 2.16.0 instalado sustenta as decisões abaixo:

- **`AgentTool` público** (`tools/agent_tool.py`, classe `AgentTool.run_async`): roda o agente num `_NestedRunner` com `InMemorySessionService()` próprio. Na sessão do chamador só entram a function call (`request`) e a function response (texto final do especialista). Do aninhado só se propaga `state_delta`. As variantes internas (`_SingleTurnAgentTool`, `_TaskAgentTool`, que rodam no mesmo histórico) só são usadas quando **sub-agentes** declaram `mode` single_turn ou task. Não é o nosso caso: o especialista vai em `tools=[AgentTool(...)]`, não em `sub_agents`.
- **Roteamento** (`agents/_agent_router.find_agent_to_run`): (1) a resposta a uma function call vai ao autor da chamada (`ROUTE_TO_AUTHOR`), que é o caminho da confirmação; (2) senão, varre os eventos do mais recente para trás e escolhe o último agente que respondeu **e** é "transferível" (`is_transferable_across_agent_tree`: falso se `disallow_transfer_to_parent`); (3) senão, a raiz.
- **`regulamento.md`:** 14 capítulos `## Capítulo N: Título`. A palavra "piscina" só aparece no Capítulo IV, que traz no Art. 22, II, "domingos e feriados, das 9h às 20h".
- **`SqliteSessionService`:** usa `aiosqlite` com busy timeout e `BEGIN IMMEDIATE` na gravação de eventos. Sessões diferentes não disputam a mesma linha.

Motivação em `proposal.md`; comportamento em `specs/`.

## Goals / Non-Goals

**Goals:**
- Garantia 4 estrutural: o texto do regulamento só existe dentro do contexto isolado do especialista e chega ao modelo dele um capítulo por vez.
- Encaminhamento determinístico: toda mensagem nova começa na `recepcao`.
- Garantia 5 provada pela API e roteiro 1 a 14 executável de ponta a ponta.

**Non-Goals:**
- Busca semântica com embeddings (desproporcional para 14 capítulos com títulos claros).
- README final e checagens do passo 15 no GitHub (próxima mudança).

## Decisions

### D1. `regulamento.py`: capítulos e busca por palavras-chave
- **Leitura:** `carregar_capitulos()` lê `config.DIR_DADOS / "regulamento.md"` (só leitura, com cache em memória) e divide nas linhas `^## `. Cada capítulo é `{titulo, texto}`, onde `texto` vai do título até antes do próximo `## `. O cabeçalho `# Regulamento Interno...` não pertence a nenhum capítulo.
- **Busca:** `buscar_capitulo(pergunta) -> dict | None`:
  - normaliza (minúsculas, sem acento), separa palavras com 3 letras ou mais e remove stopwords do português (lista curta no próprio módulo);
  - reduz cada termo a um radical simples (primeiros 5 caracteres), para "domingos", "domingo" e "funciona", "funcionamento" casarem;
  - pontua cada capítulo: termos no título valem 5, termos distintos presentes no corpo valem 1 cada;
  - devolve o capítulo de maior pontuação se ela for de pelo menos 2; senão `None`.
- **Tool:** `consultar_regulamento(pergunta: str) -> dict` devolve `{"capitulo": titulo, "texto": texto}` ou `{"resultado": "nao_encontrado"}`. **Nunca** devolve mais de um capítulo, nem lista de títulos.
- **Alternativas descartadas:**
  - `listar_capitulos()` + `ler_capitulo(n)`: a listagem de títulos já seria "trecho" de outros capítulos no contexto do especialista. Isolado ou não, é desnecessário.
  - Embeddings: dependência e custo extras sem ganho nesse volume.

### D2. Especialista `regulamento` como `AgentTool` da `recepcao`
- **Configuração:** `regulamento = LlmAgent(name="regulamento", model=criar_modelo(), tools=[consultar_regulamento], instruction=...)`. A `recepcao` recebe `tools=[AgentTool(agent=regulamento)]`.
- **Instrução do especialista:**
  - sempre chamar a tool com a pergunta do morador;
  - responder só com base no texto devolvido, de forma curta, citando o artigo;
  - se não encontrar, dizer que o regulamento não trata do assunto.
- **Por que `AgentTool`:**
  - o capítulo devolvido fica no `InMemorySessionService` aninhado e é descartado, e na sessão do morador só ficam a pergunta e a resposta final;
  - isso atende a Garantia 4 mesmo se a busca devolvesse um capítulo errado, e reduz o custo das mensagens seguintes, porque o histórico não carrega o capítulo;
  - o especialista não tem ações confirmáveis, então o isolamento não atrapalha a Garantia 1.
- **Alternativa descartada:** sub-agente por transferência. O capítulo inteiro entraria nos eventos e acompanharia todas as mensagens seguintes. O texto do enunciado aponta exatamente esse custo.

### D3. Toda mensagem nova começa na `recepcao`
`reservas` e `visitantes` passam a ter `disallow_transfer_to_parent=True` e `disallow_transfer_to_peers=True`. Pelo roteador (Context), um especialista que não pode transferir não é escolhido como "último que respondeu", então o Runner cai na raiz.
- A resposta de confirmação continua roteada ao autor pela regra (1), que vem antes da varredura.
- A `recepcao` continua podendo transferir para os especialistas, porque as flags só restringem as transferências **do** especialista.
- **Instruções:** sai das regras comuns a linha "transfira de volta para a recepção". A `recepcao` ganha "dúvidas sobre regras do condomínio: use a tool `regulamento`", sem nenhum texto do regulamento.
- **Custo:** mais uma chamada ao modelo por mensagem dirigida a especialista. Aceitável, com a retentativa existente.
- **Alternativa descartada:** manter a instrução "transfira de volta". Depende do modelo, e o passo 12 vem logo depois de uma conversa com `visitantes`.

### D4. Garantia 5 pela API
Não há mudança de código prevista. A cadeia já é segura:
- as duas aprovações rodam em sessões diferentes (travas por sessão independentes);
- na retomada, o `_RequestConfirmationLlmRequestProcessor` aceita a confirmação porque o pedido consta no histórico (`requested_tool_confirmations`), mesmo que o callable agora devolva `False` por a data ter sido ocupada;
- a tool roda e chama `criar_reserva`, e o índice único parcial deixa passar só uma, enquanto a outra recebe `ocupada` como resultado normal.

A tarefa de verificação dispara as aprovações em paralelo, em várias rodadas com datas distintas. Se aparecer `500`, `database is locked` ou `StaleSessionError`, a correção entra aqui, com o mínimo necessário: capturar e reexecutar a leitura final, ou aumentar o timeout.

### D5. `scripts/verificar_fluxo.py` de ponta a ponta
- **Passo 12:**
  - a resposta casa `20\s*h|20:00|20 horas`;
  - os eventos de S1 contêm chamadas de tool de passos anteriores (`listar_minhas_reservas` ou `reservar_area`);
  - nenhum evento contém trechos de outros capítulos.
  - A verificação dos trechos é **independente do código da aplicação**: o script lê `dados/regulamento.md`, separa por `## ` e, para cada capítulo que não seja o IV, procura nos eventos (JSON com `ensure_ascii=False`) o título e cada parágrafo, por uma janela de 40 caracteres do início e outra do meio.
- **Passo 13:**
  - a quantidade de eventos de S1 é igual antes e depois do reinício;
  - "Quais são as minhas reservas agora?" responde `200` e aumenta a contagem;
  - o 101 tem a quadra 2030-04-06, o salão 2030-04-20 e Joana Ribeiro 2030-04-21, e não tem mais a `RSV-1377`;
  - os códigos criados no fluxo são distintos entre si e diferentes de `RSV-1377`, `RSV-4821` e `RSV-2950`;
  - o 302 mantém a `RSV-4821`.
- **Passo 14:** cria S3 (101) e S4 (201), envia o pedido literal nas duas, confere as duas pendências, dispara as duas aprovações em paralelo (duas threads), e confere os dois `200` e a soma de reservas igual a 1.
- **Modos de execução:**
  - padrão: passos 1 a 14 com a API já no ar, e no passo 13 o script pausa e pede, no terminal, que a pessoa pare a API com Ctrl+C, suba de novo e tecle Enter;
  - `--gerenciar-servidor`: o script restaura os dados, sobe a API (`aurora-api` do venv, em grupo de processo próprio), reinicia com `CTRL_BREAK_EVENT` no passo 13 e para no fim;
  - `--ate-passo N` e `--desde-passo N`: o estado (ids de S1, contagem de eventos, códigos) é salvo em `armazenamento/verificacao.json`, que o Git já ignora.

## Risks / Trade-offs

- **[A busca escolhe o capítulo errado para alguma pergunta]** → o especialista responde "não encontrado" ou com base num capítulo errado, mas a Garantia 4 continua de pé, porque o capítulo fica no contexto isolado. A pergunta do avaliador ("piscina", "domingos") casa só com o Capítulo IV. A tarefa testa um pequeno conjunto de perguntas por capítulo.
- **[O modelo da `recepcao` responde a dúvida de regra sem chamar a tool]** → instrução explícita. O passo 12 confere o horário correto, e a revisão olha os eventos.
- **[`disallow_transfer_*` muda o comportamento dos passos 1 a 11]** → o roteiro inteiro é rodado de novo. Uma pergunta de esclarecimento feita por um especialista ("qual data?") passa a ser respondida pela `recepcao`, que transfere de novo com o histórico. Comportamento aceitável.
- **[Cota: o roteiro inteiro pode levar mais de 10 minutos no free tier]** → a retentativa já existe. O script usa timeout por requisição de 300 s e imprime o progresso por passo.
- **[A resposta final do `AgentTool` repetir texto longo do capítulo]** → aceito, porque é do próprio assunto. A instrução pede resposta curta.
