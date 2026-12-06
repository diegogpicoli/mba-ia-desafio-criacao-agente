# Design

## Context

A mudança anterior entregou `src/aurora/` com o repositório SQLite síncrono (`criar_reserva`, `cancelar_reserva`, `data_disponivel`, `autorizar_visitante` etc., todos com o apartamento como argumento) e as rotas de verificação. O ADK instalado é o 2.16.0. A leitura do código-fonte dessa versão orienta as decisões abaixo:

- **Confirmação** (`flows/llm_flows/tools/_confirmation.py`, `tools/function_tool.py`): `FunctionTool(func, require_confirmation=bool | callable)`. O callable recebe os mesmos argumentos da tool. Quando a confirmação é exigida, o ADK grava um evento com uma function call `adk_request_confirmation`, com os args `originalFunctionCall` (id, name, args) e `toolConfirmation`. O cliente responde com uma mensagem `role="user"` contendo `FunctionResponse(id=<id da adk_request_confirmation>, name="adk_request_confirmation", response={"confirmed": true|false})`.
- **Retomada** (`agents/_agent_router.py`, `flows/llm_flows/core/_resume.py`): quando o último evento é uma function response do usuário, o Runner roteia para o **autor** da function call correspondente (`ROUTE_TO_AUTHOR`), mesmo sem app resumível. O processador de confirmação ignora eventos cujo autor não é o agente atual. Portanto, o agente que chamou a tool precisa estar na mesma árvore de agentes do Runner e na mesma sessão.
- **Deduplicação:** o processador descarta confirmações já consumidas, o que ajuda no "executa uma única vez". A rota de confirmações ainda faz a própria checagem de pendência (409).
- **Sessão em SQLite:** existe `SqliteSessionService(db_path)` (aiosqlite, eventos em JSON), além do `DatabaseSessionService` (SQLAlchemy).

Motivação em `proposal.md`; comportamento em `specs/`.

## Goals / Non-Goals

**Goals:**
- Provar a Garantia 1 de ponta a ponta pela API própria, com sessão persistida, inclusive aprovação depois de reiniciar.
- Deixar as Garantias 2 e 3 estruturais: o apartamento só vem da sessão, e as sessões vivem em arquivo.
- Fixar a topologia de agentes que as próximas mudanças vão estender, com o especialista do regulamento entrando depois.

**Non-Goals:**
- Especialista do regulamento, prova de concorrência pela API e roteiro completo do avaliador (próxima mudança).
- Autenticação; validação de antecedência ou de datas passadas.

## Decisions

### D1. Topologia: `recepcao` com `reservas` e `visitantes` como sub-agentes (transferência)
`recepcao` (LlmAgent) tem `sub_agents=[reservas, visitantes]` e só encaminha. Cada especialista tem as próprias tools e pode devolver a conversa à recepção quando o assunto muda.
- **Por que transferência:** o evento `adk_request_confirmation` fica com autor `reservas` ou `visitantes` na sessão principal, e o roteador do Runner devolve a aprovação exatamente para esse autor. É a combinação que o código-fonte sustenta.
- **Alternativa descartada:** especialistas como `AgentTool`. O AgentTool roda o sub-agente numa sessão própria, então o pedido de confirmação de uma tool interna não chega à sessão principal do jeito que a API precisa expor e retomar. Esse modelo de acionamento fica reservado ao especialista do regulamento, que não tem ações confirmáveis e se beneficia do isolamento de contexto (Garantia 4).

### D2. App, Runner e sessão
`App(name="aurora", root_agent=recepcao)` e `Runner(app=app, session_service=SqliteSessionService("armazenamento/sessoes.db"))`, ambos criados uma vez no lifespan da API. O `user_id` do ADK é o número do apartamento. O `session_id` é gerado pela API (`uuid4().hex`) e passado em `create_session`.
- `ResumabilityConfig` começa **desligado**, porque o roteamento para o autor já acontece quando a resposta vem do usuário. Se a aprovação não executar, o primeiro recurso é ligar `is_resumable=True`; o segundo é recuar o ADK para 2.9.1 (ver Riscos).
- **Alternativa:** `DatabaseSessionService("sqlite+aiosqlite:///...")`. Fica como plano B se o `SqliteSessionService` falhar na retomada.

### D3. Registro de sessões no banco do condomínio
Nova tabela `sessoes(session_id TEXT PK, apartamento TEXT NOT NULL REFERENCES apartamentos, criada_em)`, criada pelo `criar_schema` e **não** apagada pela restauração. A API usa o registro para descobrir o `user_id` de um `session_id`, responder `404` sem tocar no ADK e validar o apartamento na criação. Um apartamento inexistente em `POST /sessoes` recebe `422`, comportamento que o enunciado deixa livre.

### D4. Apartamento das tools vem do state da sessão
Na criação: `create_session(..., state={"apartamento": "101"})`. Toda tool tem `tool_context: ToolContext` e chama `apartamento_da_sessao(tool_context)`, que lê `tool_context.state["apartamento"]` e falha explicitamente se ele não existir. Nenhuma tool tem parâmetro `apartamento`, e nenhuma tool escreve essa chave. O modelo não tem como escrever no state.

### D5. Tools
Módulo `ferramentas.py`. As tools são `async` e chamam o repositório síncrono via `asyncio.to_thread`, para não travar o event loop e para que gravações concorrentes cheguem de fato ao banco, onde o índice único decide.

| Agente | Tool | Confirmação |
|---|---|---|
| reservas | `listar_areas()` (id, nome, taxa) | não |
| reservas | `listar_minhas_reservas()` (codigo, area, data) | não |
| reservas | `consultar_disponibilidade(area, data)` → `livre`/`ocupada` | não |
| reservas | `reservar_area(area, data)` → `criada` (+codigo) / `ocupada` / erro | callable: `True` só se área válida, taxa > 0 **e** data livre |
| reservas | `cancelar_minha_reserva(area, data)` → `cancelada` / `nao_encontrada` | não |
| visitantes | `listar_meus_visitantes()` | não |
| visitantes | `autorizar_visitante(nome, data)` | sempre (`True`) |

- `area` aceita o id (`salao-de-festas`) ou o nome ("Salão de festas"), normalizado por um helper (sem acento e caixa) contra a tabela `areas`. `data` precisa casar `AAAA-MM-DD`. Entrada inválida vira um erro descritivo para o modelo, sem pedir confirmação.
- Data ocupada no instante do pedido → o callable devolve `False` → a tool roda e responde `ocupada`. Não há pendência, e nenhum dono é revelado (passo 10).
- Se a data for ocupada entre o pedido e a aprovação, a gravação na aprovação devolve `ocupada` como resposta normal (base do passo 14).
- Nenhum retorno de tool contém apartamento, morador ou dado de outra unidade.

### D6. Confirmações pendentes calculadas a partir dos eventos
`pendentes(session)` percorre `session.events`: para cada function call `adk_request_confirmation` com id X, ela está pendente se nenhum evento posterior de autor `user` tiver `FunctionResponse` com id X. Cada item vira:
```json
{"id": X, "acao": "<originalFunctionCall.name>",
 "detalhes": {<originalFunctionCall.args>, normalizados: "area" = id da área, "area_nome", "taxa" quando for reserva}}
```
A fonte da verdade é a sessão persistida. Por isso a pendência sobrevive ao reinício sem estado em memória.

### D7. Rotas de conversa
- `POST /sessoes/{id}/mensagens` e `POST /sessoes/{id}/confirmacoes` são `async` e serializadas **por sessão** com um `asyncio.Lock` por `session_id`. Sessões diferentes correm em paralelo.
- **Confirmação:** dentro do lock, recalcula as pendentes; `id` fora delas → `409` sem chamar o Runner. Caso contrário, roda `runner.run_async(new_message=Content(role="user", parts=[Part(function_response=FunctionResponse(id=X, name="adk_request_confirmation", response={"confirmed": confirmado}))]))`. Depois da execução, se X ainda constar como pendente, isso é tratado como falha de retomada: log de erro e `500`. É o detector da "armadilha silenciosa" e não deve ocorrer.
- **`resposta`:** concatenação das partes de texto, sem `thought`, dos eventos de autores não-`user` gerados nesta chamada. Fica vazia se não houver texto.
- **`GET /eventos`:** `[e.model_dump(mode="json", by_alias=True, exclude_none=True) for e in session.events]`.
- **Mensagem nova com confirmação pendente:** é processada normalmente, e a pendência continua listada e respondível. A tarefa de verificação cobre esse caso. Se o ADK não conseguir retomar uma confirmação "atravessada", o plano B é a rota de mensagens negar automaticamente as pendentes antes de processar o texto novo. O enunciado deixa esse comportamento livre, desde que nada execute sem confirmação.

### D8. Instruções dos agentes
- **`recepcao`:** apresenta-se, identifica o assunto e transfere: reservas, cancelamentos e disponibilidade para `reservas`; visitantes para `visitantes`. Não responde dados de reservas ou visitantes por conta própria e não recebe o regulamento.
- **Especialistas:**
  - sempre usam as tools e nunca respondem de memória;
  - **não pedem confirmação em texto**, porque o sistema confirma;
  - não falam de outros apartamentos: se o morador disser ser de outro, explicam que a sessão está vinculada ao apartamento autenticado;
  - respondem em pt-BR;
  - informam o código só das reservas do próprio morador.
- As instruções reforçam o comportamento, mas **nenhuma garantia depende delas**: isso é o D4, o D5 e o D6.

### D9. Modelo
`AURORA_MODELO` no `.env` (o `.env.example` traz só o nome), com padrão no código para todos os agentes. O padrão é escolhido na implementação listando os modelos disponíveis para a chave (`google.genai.Client().models.list()`). Priorizar a família Flash-Lite, porque o fluxo do avaliador faz algumas dezenas de chamadas e o free tier do Flash tem relatos de cerca de 20 requisições por dia, contra cerca de 500 no Flash-Lite. Os limites ativos devem ser conferidos no AI Studio.

## Risks / Trade-offs

- **[Aprovação aceita mas a ação não executa]** → o detector do D7 transforma o caso silencioso em erro visível. A matriz de recuo, testada nessa ordem: (1) `ResumabilityConfig(is_resumable=True)`; (2) `DatabaseSessionService` com `sqlite+aiosqlite`; (3) `google-adk==2.9.1`. Cada tentativa é testada **com reinício** antes de ser aceita.
- **[Modelo pede confirmação em texto em vez de chamar a tool]** → instrução explícita (D8). O avaliador pode responder perguntas do assistente, mas a meta é a pendência aparecer na primeira resposta.
- **[Modelo repete na resposta um número citado pelo morador, como "302"]** → nas mensagens dos passos 3 e 4 isso só é verificado para `RSV-4821` e `Marina Duarte`, que nenhuma tool devolve. No passo 10 o morador não cita o 302, e nenhuma tool o revela. A instrução também pede para não ecoar números de outros apartamentos.
- **[Cota do Gemini esgotar durante os testes]** → modelo Flash-Lite, testes direcionados e `AURORA_MODELO` trocável sem mexer no código.
- **[Ctrl+C real no Windows não testável em shell em background]** → testar com um processo em grupo próprio recebendo `CTRL_BREAK_EVENT`, que o uvicorn trata como encerramento gracioso igual ao Ctrl+C. A confirmação humana final com Ctrl+C num terminal fica para o roteiro completo da próxima mudança.
- **[Lock entre `sessoes.db` (aiosqlite) e gravações concorrentes]** → arquivos separados do banco do condomínio (decisão da mudança anterior). A prova com duas aprovações simultâneas fica para a próxima mudança.

## Migration Plan

`criar_schema` passa a criar também a tabela `sessoes` (`CREATE TABLE IF NOT EXISTS`), então bancos existentes ganham a tabela na próxima subida ou restauração, sem perda de dados.
