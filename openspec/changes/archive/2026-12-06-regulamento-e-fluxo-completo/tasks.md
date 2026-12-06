# Tasks

## 1. Consulta ao regulamento

- [x] 1.1 Implementar `src/aurora/regulamento.py` (design D1: `carregar_capitulos`, `buscar_capitulo`, tool `consultar_regulamento`) e verificar que são 14 capítulos e que nenhum `texto` contém uma linha `## ` de outro capítulo
- [x] 1.2 Verificar a busca com um conjunto de perguntas: "Até que horas a piscina funciona aos domingos?" → Capítulo IV; uma pergunta sobre cachorro/animal → VIII; mudança → IX; obra/reforma → X; barulho/silêncio → III; garagem → XI; uma pergunta sem relação ("qual a capital da França?") → `nao_encontrado`. Ajustar stopwords ou pesos só se alguma falhar

## 2. Agentes

- [x] 2.1 Criar o agente `regulamento` (design D2) com `criar_modelo()` e a tool `consultar_regulamento`, e adicionar `AgentTool(agent=regulamento)` às tools da `recepcao`; verificar por import que `recepcao.tools` tem o AgentTool e que `regulamento` não está em `sub_agents`
- [x] 2.2 Aplicar `disallow_transfer_to_parent=True` e `disallow_transfer_to_peers=True` em `reservas` e `visitantes`, e ajustar as instruções (design D3). Verificar que a instrução da `recepcao` não contém nenhuma frase do regulamento: nenhuma linha de `regulamento.md` com 30 caracteres ou mais aparece nela
- [x] 2.3 Verificar o roteamento numa sessão: pedir um visitante (gera pendência), negar, perguntar sobre a piscina; os eventos mostram a `recepcao` recebendo a pergunta e chamando a tool `regulamento`, e a resposta traz 20h
- [x] 2.4 Verificar o isolamento: depois do 2.3, os eventos da sessão contêm a chamada e a resposta da tool `regulamento`, mas não contêm a chamada `consultar_regulamento` nem o texto do Art. 22 completo vindo da tool (só a resposta resumida do especialista)

## 3. Disputa simultânea (Garantia 5 pela API)

- [x] 3.1 Com a API no ar, criar duas sessões (101 e 201), gerar as duas pendências do salão para a mesma data e disparar as duas aprovações em paralelo; repetir em 3 rodadas com datas diferentes. Em todas: duas respostas `200`, soma de reservas igual a 1 e nenhuma pendência restante. Se aparecer `500`, `database is locked` ou `StaleSessionError`, corrigir conforme o design D4 e repetir

## 4. Roteiro completo

- [x] 4.1 Estender `scripts/verificar_fluxo.py` com os passos 12, 13 e 14 e os modos `--gerenciar-servidor`, `--ate-passo` e `--desde-passo` (design D5), com a checagem de trechos do regulamento independente do código da aplicação; atualizar o docstring com os três jeitos de rodar
- [x] 4.2 Verificar que a checagem de trechos do passo 12 detecta um vazamento: alimentar a função com um texto que contenha um parágrafo do Capítulo VII e confirmar que ela acusa; depois confirmar que um texto só com o Capítulo IV passa

## 5. Verificação manual pelo fluxo do avaliador

- [x] 5.1 **Passos 1 a 14:** rodar `uv run python scripts/verificar_fluxo.py --gerenciar-servidor` a partir de dados restaurados; todos os passos precisam dar OK (registrar a saída completa no relatório, incluindo as contagens de eventos do passo 13)
- [x] 5.2 **Passo 15 (parte desta mudança):** conferir que a `recepcao` tem três especialistas (dois sub-agentes e um AgentTool), que sua instrução não contém o regulamento, que nenhuma tool aceita apartamento e que `git diff upstream/main -- dados/` está vazio; ao final, parar a API (porta 8000 livre) e rodar `uv run aurora-restaurar`
- [x] 5.3 Tratar o `KeyboardInterrupt` em `servidor.main()` para o Ctrl+C terminar sem traceback; verificado numa porta de teste (8765) com SIGINT (antes: traceback e saída 3221225786; depois: "Finished server process", sem "Traceback", saída 0) e com CTRL_BREAK (sem traceback). O Ctrl+C real na porta 8000 fica com a orquestradora

## Workflow follow-up

- A orquestradora executa o modo em duas fases (`--ate-passo 12` / `--desde-passo 13`) com um **Ctrl+C real** num terminal antes de arquivar.
- Revisão contra os requisitos; se conforme, arquivar e commitar.
- Próxima mudança: `readme-entrega`.
