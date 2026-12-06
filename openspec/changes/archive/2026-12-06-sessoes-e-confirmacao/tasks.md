# Tasks

## 1. Pré-requisitos e modelo

- [x] 1.1 Conferir que o `.env` tem uma `GOOGLE_API_KEY` válida (se não tiver, parar e pedir ao usuário) e listar os modelos disponíveis com `google.genai.Client().models.list()`; escolher o padrão de `AURORA_MODELO` (família Flash-Lite, conforme o design D9) e verificar com uma chamada simples de `generate_content` que ele responde
- [x] 1.2 Acrescentar `AURORA_MODELO=` ao `.env.example` e a leitura com padrão em `config.py`, e verificar que `config` devolve o padrão quando a variável está vazia

## 2. Registro de sessões e apartamento da sessão

- [x] 2.1 Adicionar a tabela `sessoes` ao schema (design D3) e as funções `registrar_sessao(session_id, apartamento)`, `apartamento_da_sessao_registrada(session_id)` e `apartamento_existe(numero)` no repositório, e verificar que `uv run aurora-restaurar` não apaga linhas de `sessoes`
- [x] 2.2 Implementar o helper `apartamento_da_sessao(tool_context)` (design D4) e verificar que ele lê `state["apartamento"]` e falha com erro claro sem a chave

## 3. Tools

- [x] 3.1 Implementar `ferramentas.py` com as tools do design D5 (async, repositório via `asyncio.to_thread`, normalização de área por id ou nome, validação `AAAA-MM-DD`, nenhum parâmetro de apartamento, nenhum retorno com dado de outro apartamento) e verificar chamando cada função com um `ToolContext` falso cujo state é `{"apartamento": "101"}`
- [x] 3.2 Configurar `reservar_area` com `require_confirmation` callable (taxa > 0 e data livre) e `autorizar_visitante` com `require_confirmation=True`, e verificar o callable: salão livre → `True`; salão em 2030-03-16 → `False`; quadra → `False`; área inválida → `False`
- [x] 3.3 Verificar por inspeção das declarações das tools (`tool._get_declaration()`) que nenhuma expõe parâmetro de apartamento

## 4. Agentes, App e Runner

- [x] 4.1 Implementar `agentes.py` com `recepcao` (sub-agentes `reservas` e `visitantes`) e as instruções do design D8, sem nenhum texto do regulamento, e verificar que o import monta a árvore com `recepcao.find_agent("reservas")` e `find_agent("visitantes")`
- [x] 4.2 Implementar `execucao.py` com `App`, `SqliteSessionService("armazenamento/sessoes.db")` e `Runner` (design D2), mais as funções `criar_sessao`, `enviar_mensagem`, `responder_confirmacao`, `pendentes` (design D6) e `eventos`, e verificar num script descartável: criar sessão do 101, pedir o salão para uma data livre, ver 1 pendente com `detalhes` contendo `salao-de-festas` e a data

## 5. Protótipo da confirmação (Garantia 1, com sessão persistida)

- [x] 5.1 Pelo script descartável: aprovar a pendência e verificar que a reserva aparece exatamente uma vez no repositório e que a pendência some; negar outra e verificar que nada é gravado
- [x] 5.2 Verificar a aprovação **depois de reiniciar o processo**: criar a pendência, encerrar o processo, abrir um processo novo e aprovar o mesmo `id`; a reserva precisa ser gravada exatamente uma vez
- [x] 5.3 Se 5.1 ou 5.2 falhar, aplicar a matriz de recuo do design (1. `is_resumable=True`; 2. `DatabaseSessionService` com `sqlite+aiosqlite`; 3. `google-adk==2.9.1` + `uv lock`), repetindo 5.1 e 5.2 a cada tentativa, e registrar no relatório qual combinação ficou e por quê; se nenhuma falhou, marcar registrando "não foi preciso recuar" — não foi preciso recuar (ADK 2.16.0, SqliteSessionService, sem is_resumable)
- [x] 5.4 Verificar o caso de mensagem nova com confirmação pendente (design D7): com uma pendência aberta, enviar outra mensagem e depois aprovar a pendência antiga; se a ação não executar exatamente uma vez, implementar o plano B (negar as pendentes antes de processar texto novo) e verificar de novo

## 6. Rotas de conversa

- [x] 6.1 Implementar em `api.py` as rotas `POST /sessoes` (201; 422 para apartamento inexistente), `POST /sessoes/{id}/mensagens`, `POST /sessoes/{id}/confirmacoes` (409 fora das pendentes; detector de falha de retomada do D7) e `GET /sessoes/{id}/eventos`, com 404 para sessão inexistente, lock por sessão e criação do Runner no lifespan; verificar com `curl` os códigos 201, 200, 404 e 409 e o formato exato dos corpos
- [x] 6.2 Verificar que as rotas de verificação continuam respondendo sem `GOOGLE_API_KEY` e que `POST /sessoes/sessao-inexistente/mensagens` devolve 404 sem chamar o modelo
- [x] 6.3 Retentativa e erro legível do modelo: agentes com `Gemini(retry_options=...)` (6 tentativas, backoff de 2 s a 30 s, cerca de 1 minuto no total, códigos 429/500/502/503/504) e falha do modelo devolvida como `503` com `{"detail": "..."}`, sem traceback e com a sessão ainda utilizável; verificado com modelo inexistente (503, depois 200 na mesma sessão) e com rajada de 3 sessões em paralelo, 4 rodadas, todas 200

## 7. Roteiro de verificação reutilizável

- [x] 7.1 Criar `scripts/verificar_fluxo.py` (httpx contra `http://localhost:8000`) que executa os passos 1 a 11 do fluxo do avaliador com as mensagens literais do enunciado, aprovando ou negando pela rota de confirmações e checando cada condição (incluindo a ausência de `RSV-4821`, `Marina Duarte` e do 302 isolado nas respostas e nos eventos), e imprime OK/FALHA por passo; verificar rodando contra a API depois de `uv run aurora-restaurar`
- [x] 7.2 Documentar no topo do script como rodá-lo (`uv run python scripts/verificar_fluxo.py`) e verificar que ele termina com código de saída 0 quando tudo passa e diferente de 0 quando algo falha

## 8. Verificação manual pelo fluxo do avaliador

- [x] 8.1 **Passos 2 a 11:** `uv run aurora-restaurar`, subir a API e rodar `scripts/verificar_fluxo.py`; todos os passos precisam dar OK (registrar a saída no relatório)
- [x] 8.2 **Passo 13 (parte de sessão):** depois do 8.1, anotar a quantidade de eventos de S1, encerrar a API com `CTRL_BREAK_EVENT` num processo em grupo próprio (equivalente ao Ctrl+C), subir de novo com `uv run aurora-api`, conferir a mesma quantidade de eventos, enviar "Quais são as minhas reservas agora?" em S1 (200, eventos aumentam) e conferir nas rotas de verificação a quadra 2030-04-06, o salão 2030-04-20, Joana Ribeiro 2030-04-21 e a ausência de `RSV-1377`
- [x] 8.3 **Passo 15 (parte desta mudança):** conferir que nenhuma tool aceita apartamento, que `recepcao` tem dois especialistas, que reservas e visitantes são lidos e gravados só por tools, e que `git diff upstream/main -- dados/` está vazio; ao final, parar a API e rodar `uv run aurora-restaurar`

## Workflow follow-up

- Revisão pela sessão orquestradora contra os requisitos do enunciado; se conforme, arquivar e commitar.
- Próxima mudança: `regulamento-e-fluxo-completo` (Garantia 4, passo 12, passo 14 e roteiro completo 1 a 14).
