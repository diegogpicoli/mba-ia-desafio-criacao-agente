# Design

## Context

O código está completo e verificado (passos 1 a 14 com Ctrl+C real). Os pontos de ancoragem de cada garantia já existem e estão comentados no código. O `README.md` atual tem uma seção "Como rodar (provisório)" seguida do enunciado inteiro. O enunciado original está no commit `be87e1d` ("chore: enunciado e dados do desafio"), que também é a referência de `dados/`, e no `upstream/main`. Motivação em `proposal.md`; comportamento em `specs/`.

## Goals / Non-Goals

**Goals:**
- Um README que o avaliador consiga conferir item a item contra o passo 15, sem ambiguidade.
- Trechos de código citados que não envelhecem em silêncio: uma checagem automática quebra se o código mudar.

**Non-Goals:**
- Tutorial de ADK, diagramas elaborados ou documentação de API além do contrato (que é do enunciado).
- Mudanças no código da aplicação.

## Decisions

### D1. Estrutura do README
```
# Residencial Aurora: assistente virtual com Google ADK
(2-3 frases: o que é, stack, princípio "o modelo decide o caminho, o código decide o que é permitido")

## Arquitetura
  ### Visão geral        (diagrama em texto: API -> Runner/App -> recepcao -> especialistas -> tools -> SQLite)
  ### Agentes            (tabela: agente | responsabilidade | como é acionado | por quê)
  ### Tools              (tabela por especialista; nota: nenhuma recebe apartamento)
  ### Armazenamento      (condominio.db e sessoes.db; por que dois arquivos)
  ### Rotas              (lista curta do contrato + rotas de verificação)
## Garantias
  ### 1. Cobrança ou acesso só com confirmação
  ### 2. Cada sessão pertence a um apartamento
  ### 3. Nada se perde no reinício
  ### 4. O regulamento é consultado, não carregado
  ### 5. Dois moradores, uma reserva
## Como rodar
  ### Pré-requisitos / ### Variáveis do .env / ### Restaurar os dados / ### Subir a API / ### Verificar o fluxo do avaliador
## Desenvolvimento (OpenSpec)   (2-3 linhas: specs em openspec/specs, histórico em openspec/changes/archive)
```

### D2. Formato de cada garantia (conferível por máquina)
Cada subseção de garantia segue este padrão:
```markdown
**Onde:** `src/aurora/ferramentas.py` — `exige_confirmacao_reserva` e o registro das tools

<!-- trecho: src/aurora/ferramentas.py -->
```python
FunctionTool(reservar_area, require_confirmation=exige_confirmacao_reserva),
```

**Por que não depende do modelo:** ...
```
- O comentário HTML `<!-- trecho: <caminho> -->` imediatamente antes do bloco de código diz à checagem em qual arquivo procurar. Ele não aparece no GitHub renderizado, mas o caminho também aparece no texto visível em **Onde**.
- Uma garantia pode ter mais de um trecho, cada um com o próprio comentário.
- Os trechos são curtos (de 1 a cerca de 15 linhas) e **copiados literalmente** do arquivo, sem `...` no meio. Se for preciso pular linhas, viram dois trechos.

Âncoras previstas por garantia (a implementação escolhe as linhas exatas):

| Garantia | Arquivo e âncora |
|---|---|
| 1 | `ferramentas.py`: `exige_confirmacao_reserva` e `FunctionTool(..., require_confirmation=...)` das duas tools; `execucao.py`: `pendentes()` e o 409 / `FalhaDeRetomada` em `responder_confirmacao()` |
| 2 | `execucao.py`: `state={CHAVE_APARTAMENTO: apartamento}` em `criar_sessao`; `sessao.py`: `apartamento_da_sessao`; `repositorio.py`: o `WHERE apartamento = ?` do `cancelar_reserva` e o `data_disponivel` que só devolve booleano |
| 3 | `execucao.py`: `SqliteSessionService(...)` em `iniciar()`; `banco.py`: arquivo do condomínio; a observação de que as pendências são lidas dos eventos persistidos |
| 4 | `agentes.py`: `tools=[AgentTool(agent=regulamento)]` na `recepcao`; `regulamento.py`: `buscar_capitulo` devolvendo um capítulo e `consultar_regulamento`; a instrução da `recepcao` sem texto do regulamento |
| 5 | `banco.py`: `CREATE UNIQUE INDEX ... ux_reserva_ativa ... WHERE status = 'ativa'`; `repositorio.py`: `INSERT` direto e o `IntegrityError` → `OCUPADA` em `criar_reserva` |

O "por que não depende do modelo" de cada uma explica o mecanismo:
- **1:** a exigência é calculada em código a partir da taxa e da disponibilidade, e a execução só acontece com a `FunctionResponse` vinda da rota.
- **2:** nenhuma tool tem parâmetro de apartamento, e o state é escrito só na criação da sessão.
- **3:** sessões e eventos ficam em arquivo, e as pendências não têm estado em memória.
- **4:** o isolamento do `AgentTool` e a busca que devolve um único capítulo.
- **5:** o banco serializa as escritas e o índice recusa a segunda reserva ativa.

### D3. Como rodar
- **Pré-requisitos:** `uv` (ele baixa o Python 3.12, se for preciso), uma chave do Google AI Studio e nenhum serviço externo.
- **Variáveis:** tabela com as quatro do `.env.example`.
  - `GOOGLE_API_KEY`: obrigatória.
  - `GOOGLE_GENAI_USE_VERTEXAI=FALSE`.
  - `AURORA_MODELO`: opcional, padrão `gemini-3.5-flash-lite`.
  - `AURORA_DB_PATH`: opcional.
- **Comandos, na ordem do passo 1 do avaliador:** `cp .env.example .env` (e o equivalente em PowerShell), `uv sync`, `uv run aurora-restaurar`, `uv run aurora-api`.
- **Notas:**
  - a restauração não apaga sessões;
  - não apagar `armazenamento/` à mão, porque isso zera o contador de códigos;
  - o free tier tem limite por minuto e a API tenta de novo sozinha, então as respostas podem demorar;
  - Ctrl+C encerra limpo.
- **Verificação:** os três modos de `scripts/verificar_fluxo.py` e o novo `scripts/verificar_repositorio.py`.

### D4. `scripts/verificar_repositorio.py`
Roda com `uv run python scripts/verificar_repositorio.py`. Não chama o modelo nem sobe a API. Imprime OK/FALHA por item e sai com 0 ou 1.
1. **ADK:** lê `pyproject.toml` (`tomllib`) e exige `google-adk==X.Y.Z` com X = 2 e (Y, Z) >= (2, 0); confere a mesma versão em `uv.lock`.
2. **`dados/`:** `git diff --quiet be87e1d -- dados/` e `git status --porcelain -- dados/` vazio. O commit base fica numa constante, com comentário dizendo que é o commit do enunciado.
3. **Segredos:** `.env` não aparece em `git ls-files`; nenhum arquivo versionado casa com `AIza[0-9A-Za-z_-]{30,}`; o `.env.example` tem só `NOME=` sem valor nas variáveis de chave.
4. **Agentes:** importa `aurora.agentes` e confere que a `recepcao` tem pelo menos 2 especialistas (sub-agentes mais `AgentTool`) e que a instrução da `recepcao` não contém nenhuma linha do `regulamento.md` com 30 caracteres ou mais.
5. **Tools:** percorre as tools de todos os agentes (`_get_declaration()`) e falha se algum parâmetro tiver "apartamento" no nome.
6. **README:**
   - as três seções obrigatórias existem;
   - "Fluxo do avaliador" e "Critérios de aceite" não aparecem;
   - para cada `<!-- trecho: caminho -->` seguido de bloco de código, o arquivo existe e as linhas não vazias do bloco aparecem nele **na mesma ordem e consecutivas**, ignorando só a indentação inicial.
   - Também confere que todo caminho `src/...` citado em crase no README existe.

### D5. `openspec/config.yaml`
A frase "O enunciado completo está no README.md do repositório base (upstream/main)" passa a citar também `git show be87e1d:README.md`, porque o README local deixa de conter o enunciado.

## Risks / Trade-offs

- **[O avaliador olhar o README renderizado e não ver o comentário `<!-- trecho -->`]** → o caminho também aparece no texto visível (**Onde:**). O comentário serve só à checagem.
- **[Mudanças futuras no código quebrarem trechos]** → é exatamente o que a checagem pega, e ela é rodada como parte da verificação final.
- **[README longo demais]** → as tabelas e os trechos curtos mantêm a leitura direta. O alvo é que o avaliador ache cada item do passo 15 em segundos.
