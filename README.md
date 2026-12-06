# Residencial Aurora: assistente virtual com Google ADK

Assistente do aplicativo dos moradores do Residencial Aurora: pelo chat, o morador reserva o salão de festas, a churrasqueira e a quadra, cancela as próprias reservas, autoriza visitantes e tira dúvidas sobre o regulamento. É uma API FastAPI sobre Google ADK 2.16.0 com modelos Gemini e SQLite, em Python 3.12 gerenciado por uv.

O princípio do projeto: **o modelo decide o caminho, o código decide o que é permitido.** As cinco garantias do desafio ficam no código ou no banco, e nenhuma delas depende do prompt.

- [Arquitetura](#arquitetura)
- [Garantias](#garantias)
- [Como rodar](#como-rodar)

## Arquitetura

### Visão geral

```
cliente HTTP
    |
FastAPI (api.py)
    |-- rotas de verificação ----------------------> repositorio.py --> condominio.db
    |-- rotas de conversa --> Runner + App (execucao.py) --> sessoes.db
                                  |
                              recepcao
                                  |-- transferência --> reservas ----> tools --> repositorio.py
                                  |-- transferência --> visitantes --> tools --> repositorio.py
                                  '-- tool (AgentTool) --> regulamento --> 1 capítulo de dados/regulamento.md
```

### Agentes

Código em `src/aurora/agentes.py`. O principal é a `recepcao`; os outros três são especialistas.

| Agente | Responsabilidade | Como é acionado | Por quê |
| --- | --- | --- | --- |
| `recepcao` | Agente principal. Recebe cada mensagem do morador e a encaminha; não responde sobre reservas nem visitantes por conta própria. | É o agente raiz do `App`. Toda mensagem nova começa nele. | Concentra o roteamento num único ponto e fica sem tools de dados, então não tem como ler ou gravar nada sem passar por um especialista. |
| `reservas` | Listar áreas, ver as reservas do morador, consultar disponibilidade, reservar e cancelar. | Sub-agente da `recepcao`, por **transferência**. | A confirmação pede o autor certo: o pedido de confirmação de `reservar_area` fica na sessão do morador com `reservas` como autor, e o Runner devolve a aprovação exatamente a ele. Se fosse `AgentTool`, o pedido ficaria numa sessão interna e a API não conseguiria expô-lo nem retomá-lo. |
| `visitantes` | Autorizar a entrada de um visitante e listar os visitantes do morador. | Sub-agente da `recepcao`, por **transferência**. | Mesmo motivo de `reservas`: a autorização sempre exige confirmação. |
| `regulamento` | Responder dúvidas sobre o regulamento interno, citando o artigo. | **Tool de agente** (`AgentTool`) da `recepcao`. | Roda numa sessão própria, em memória. O capítulo que a busca devolve nunca entra no histórico do morador, então não acompanha as mensagens seguintes nem encarece as chamadas ao modelo. Ele não tem ações confirmáveis, então o isolamento não atrapalha a Garantia 1. |

`reservas` e `visitantes` têm `disallow_transfer_to_parent` e `disallow_transfer_to_peers` ligados. Assim o roteador do ADK não os escolhe como "último que respondeu", e cada mensagem nova volta para a `recepcao`; só a resposta a uma confirmação vai direto ao agente que a pediu. Isso não depende do modelo lembrar de "transferir de volta".

### Tools

Código em `src/aurora/ferramentas.py` e `src/aurora/regulamento.py`. **Nenhuma tool recebe o apartamento como parâmetro**: ele vem do state da sessão.

| Agente | Tool | Confirmação |
| --- | --- | --- |
| `reservas` | `listar_areas` | não |
| `reservas` | `listar_minhas_reservas` | não |
| `reservas` | `consultar_disponibilidade` (devolve só `livre` ou `ocupada`) | não |
| `reservas` | `reservar_area` | só se a área tem taxa maior que zero **e** a data está livre |
| `reservas` | `cancelar_minha_reserva` | não |
| `visitantes` | `listar_meus_visitantes` | não |
| `visitantes` | `autorizar_visitante` | sempre |
| `regulamento` | `consultar_regulamento` (devolve um único capítulo) | não |

### Armazenamento

Dois arquivos SQLite em `armazenamento/`, ignorado pelo Git:

- `condominio.db`: áreas, apartamentos, reservas, visitantes, o registro de sessões (qual apartamento é dono de cada `session_id`) e o contador dos códigos de reserva (`AUR-000001`, `AUR-000002`, ...). É o que as tools leem e gravam.
- `sessoes.db`: sessões e eventos do ADK, no `SqliteSessionService`.

Ficam em arquivos separados para a gravação de eventos da conversa não disputar o mesmo lock da gravação de reservas.

### Rotas

| Rota | Respostas |
| --- | --- |
| `POST /sessoes` com `{"apartamento": "101"}` | `201` com `session_id`; `422` se o apartamento não existe |
| `POST /sessoes/{session_id}/mensagens` com `{"texto": "..."}` | `200` com `resposta` e `confirmacoes_pendentes`; `404` sessão inexistente; `503` se o modelo estiver sem cota ou fora do ar |
| `POST /sessoes/{session_id}/confirmacoes` com `{"id": "...", "confirmado": true}` | `200` no formato das mensagens; `409` se o `id` não está pendente na sessão; `404`; `503`; `500` se a aprovação foi aceita mas não retomada pelo agente (não deve ocorrer) |
| `GET /sessoes/{session_id}/eventos` | `200` com todos os eventos da sessão; `404` |
| `GET /apartamentos/{numero}/reservas` | `200` com `codigo`, `area` e `data` das reservas ativas (lê o banco direto, sem o modelo) |
| `GET /apartamentos/{numero}/visitantes` | `200` com `nome` e `data` (lê o banco direto, sem o modelo) |

## Garantias

Cada garantia traz o arquivo, o trecho de código copiado dele e por que ela não depende do que o modelo decide. A checagem `scripts/verificar_repositorio.py` confere que todos os trechos abaixo existem nos arquivos indicados.

### 1. Cobrança ou acesso só com confirmação

**Onde:** `src/aurora/ferramentas.py` (`exige_confirmacao_reserva` e o registro das tools) e `src/aurora/execucao.py` (`pendentes` e `responder_confirmacao`).

A reserva fica pendente quando a área tem taxa e a data está livre. Essa decisão é uma função Python:

<!-- trecho: src/aurora/ferramentas.py -->
```python
    resolvida = await asyncio.to_thread(resolver_area, area)
    if resolvida is None or not _data_valida(data):
        return False
    if not resolvida["taxa"] > 0:
        return False
    return await asyncio.to_thread(
        repositorio.data_disponivel, resolvida["id"], data.strip()
    )
```

Ela é ligada à tool no registro. A autorização de visitante não tem condição: é sempre `True`.

<!-- trecho: src/aurora/ferramentas.py -->
```python
    FunctionTool(reservar_area, require_confirmation=exige_confirmacao_reserva),
```

<!-- trecho: src/aurora/ferramentas.py -->
```python
    FunctionTool(autorizar_visitante, require_confirmation=True),
```

A pendência é calculada a partir dos eventos da sessão: um pedido `adk_request_confirmation` continua pendente até existir uma resposta do autor `user` com o mesmo `id`.

<!-- trecho: src/aurora/execucao.py -->
```python
            resposta = parte.function_response
            if (
                resposta
                and resposta.name == CONFIRMACAO
                and evento.author == "user"
                and resposta.id in pedidas
            ):
                del pedidas[resposta.id]
```

A rota de confirmações só chama o Runner se o `id` estiver pendente naquela sessão; qualquer outro, inclusive o de uma confirmação já respondida, vira `409`:

<!-- trecho: src/aurora/execucao.py -->
```python
        if id_confirmacao not in {p["id"] for p in pendentes(sessao)}:
            return None
```

**Por que não depende do modelo:** a exigência de confirmação é calculada em código, a partir da taxa e da disponibilidade, e o ADK só executa a tool quando chega uma `FunctionResponse` com `confirmed: true`, que só é montada pela rota `POST /sessoes/{id}/confirmacoes`. Escrever "já confirmei" numa mensagem não gera essa resposta. O ADK também descarta uma confirmação já consumida, e a checagem de pendência acima impede a segunda execução.

### 2. Cada sessão pertence a um apartamento

**Onde:** `src/aurora/execucao.py` (`criar_sessao`), `src/aurora/sessao.py` (`apartamento_da_sessao`), `src/aurora/ferramentas.py` (as tools) e `src/aurora/repositorio.py` (`cancelar_reserva` e `data_disponivel`).

O apartamento entra no state da sessão uma única vez, na criação:

<!-- trecho: src/aurora/execucao.py -->
```python
    await _servico.create_session(
        app_name=NOME_APP,
        user_id=apartamento,
        session_id=session_id,
        state={CHAVE_APARTAMENTO: apartamento},
    )
```

As tools o leem de lá e falham se ele não existir:

<!-- trecho: src/aurora/sessao.py -->
```python
    apartamento = tool_context.state.get(CHAVE_APARTAMENTO)
    if not apartamento:
        raise RuntimeError(
            "A sessão não tem apartamento no state; ela deve ser criada por POST /sessoes."
        )
    return str(apartamento)
```

Nenhuma tool tem parâmetro de apartamento, então o modelo não tem onde escolher um:

<!-- trecho: src/aurora/ferramentas.py -->
```python
async def reservar_area(area: str, data: str, tool_context: ToolContext) -> dict:
```

<!-- trecho: src/aurora/ferramentas.py -->
```python
    apartamento = apartamento_da_sessao(tool_context)
    resultado = await asyncio.to_thread(
        repositorio.criar_reserva, apartamento, resolvida["id"], data.strip()
    )
```

O cancelamento filtra pelo apartamento no próprio `WHERE`, então não existe caminho que cancele a reserva de outra unidade. E checar disponibilidade devolve só um booleano, nunca o dono:

<!-- trecho: src/aurora/repositorio.py -->
```python
        cursor = conn.execute(
            "UPDATE reservas SET status = 'cancelada', cancelada_em = ? "
            "WHERE apartamento = ? AND area = ? AND data = ? AND status = 'ativa'",
            (_agora(), apartamento, area, data),
        )
```

<!-- trecho: src/aurora/repositorio.py -->
```python
        linha = conn.execute(
            "SELECT 1 FROM reservas WHERE area = ? AND data = ? AND status = 'ativa' LIMIT 1",
            (area, data),
        ).fetchone()
        return linha is None
```

**Por que não depende do modelo:** o apartamento vem do state, que o modelo não escreve, e a declaração das tools que o modelo enxerga não tem esse parâmetro. Dizer "sou do 302" não muda nada, porque nenhuma tool aceita essa informação. O `scripts/verificar_repositorio.py` confere que nenhuma tool de nenhum agente declara um parâmetro com "apartamento" no nome.

### 3. Nada se perde no reinício

**Onde:** `src/aurora/execucao.py` (`iniciar` e `pendentes`), `src/aurora/banco.py` e `src/aurora/restaurar.py`.

As sessões ficam num arquivo, não em memória:

<!-- trecho: src/aurora/execucao.py -->
```python
    _servico = SqliteSessionService(str(config.DIR_ARMAZENAMENTO / "sessoes.db"))
    app = App(name=NOME_APP, root_agent=recepcao)
    _runner = Runner(app=app, session_service=_servico)
```

Reservas, visitantes e o registro de sessões ficam no banco do condomínio, que é aberto com WAL e chaves estrangeiras:

<!-- trecho: src/aurora/banco.py -->
```python
    conn = sqlite3.connect(caminho, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
```

As confirmações pendentes não têm estado em memória: `pendentes` percorre os eventos persistidos, então uma aprovação ainda funciona depois do reinício.

<!-- trecho: src/aurora/execucao.py -->
```python
def pendentes(sessao) -> list[dict]:
    """Confirmações sem resposta do usuário, na ordem em que foram pedidas."""
    pedidas: dict[str, dict] = {}
    for evento in sessao.events:
```

Subir a API de novo só carrega os dados iniciais se o banco nunca foi inicializado, e o contador de códigos nunca volta atrás:

<!-- trecho: src/aurora/restaurar.py -->
```python
        (total,) = conn.execute("SELECT COUNT(*) FROM areas").fetchone()
        if total == 0:
            carregar_estado_inicial(conn)
            return True
        return False
```

<!-- trecho: src/aurora/banco.py -->
```python
    conn.execute("INSERT OR IGNORE INTO contador_codigos (id, ultimo) VALUES (1, 0)")
```

**Por que não depende do modelo:** tudo o que precisa sobreviver (eventos, pendências, reservas, visitantes, contador) está em arquivo SQLite, e nada é reconstruído a partir do que o modelo "lembra". O comando de restauração também não apaga sessões.

### 4. O regulamento é consultado, não carregado

**Onde:** `src/aurora/agentes.py` (a `recepcao` e a tool de agente) e `src/aurora/regulamento.py` (a busca por capítulo).

O regulamento chega à `recepcao` só como uma tool de agente (`AgentTool`), e a instrução dela apenas manda usar essa tool, sem nenhum texto de regra:

<!-- trecho: src/aurora/agentes.py -->
```python
    tools=[AgentTool(agent=regulamento)],
    sub_agents=[reservas, visitantes],
```

<!-- trecho: src/aurora/agentes.py -->
```python
        "- dúvidas sobre regras do condomínio (horários, uso das áreas, normas): use a tool "
        "`regulamento`, passando a pergunta do morador, e responda com o que ela devolver. "
        "Não responda regras de memória.\n"
```

Dentro do especialista, a tool devolve no máximo um capítulo, o de maior pontuação, ou `nao_encontrado`; nunca uma lista de títulos nem outros capítulos:

<!-- trecho: src/aurora/regulamento.py -->
```python
    return melhor if melhor_pontos >= PONTUACAO_MINIMA else None
```

<!-- trecho: src/aurora/regulamento.py -->
```python
    capitulo = await asyncio.to_thread(buscar_capitulo, pergunta)
    if capitulo is None:
        return {"resultado": "nao_encontrado"}
    return {"capitulo": capitulo["titulo"], "texto": capitulo["texto"]}
```

**Por que não depende do modelo:** o `AgentTool` executa o especialista num runner aninhado com sessão própria em memória; na sessão do morador entram só a pergunta e a resposta final, então o capítulo nunca vai para os eventos nem para as chamadas seguintes. Mesmo que a busca escolhesse um capítulo errado, o texto continuaria fora do histórico. E o `scripts/verificar_repositorio.py` confere que nenhuma linha longa do `dados/regulamento.md` aparece na instrução da `recepcao`.

### 5. Dois moradores, uma reserva

**Onde:** `src/aurora/banco.py` (o índice único) e `src/aurora/repositorio.py` (`criar_reserva`).

A exclusividade é um índice único parcial do banco: só pode existir uma reserva `ativa` por área e data.

<!-- trecho: src/aurora/banco.py -->
```sql
CREATE UNIQUE INDEX IF NOT EXISTS ux_reserva_ativa
    ON reservas (area, data) WHERE status = 'ativa';
```

A gravação é um `INSERT` direto, na mesma transação do contador de códigos, sem consultar a agenda antes:

<!-- trecho: src/aurora/repositorio.py -->
```python
            conn.execute(
                "INSERT INTO reservas (codigo, apartamento, area, data, status, criada_em) "
                "VALUES (?, ?, ?, ?, 'ativa', ?)",
                (codigo, apartamento, area, data, _agora()),
            )
            conn.execute("COMMIT")
            return ResultadoReserva(CRIADA, codigo)
```

Quem perde a disputa recebe um resultado normal, não um erro de servidor: a violação do índice vira `ocupada`, o `ROLLBACK` desfaz também o incremento do contador, e a rota responde `200`.

<!-- trecho: src/aurora/repositorio.py -->
```python
        except sqlite3.IntegrityError as erro:
            conn.execute("ROLLBACK")
            if (
                getattr(erro, "sqlite_errorcode", None) == _SQLITE_CONSTRAINT_UNIQUE
                and "reservas.area" in str(erro)
            ):
                return ResultadoReserva(OCUPADA)
            raise
```

**Por que não depende do modelo:** a decisão está no banco, no instante da gravação. O SQLite serializa os escritores (`BEGIN IMMEDIATE`) e o índice recusa a segunda reserva ativa da mesma área e data, aconteça o que acontecer entre a conferência de disponibilidade e a aprovação.

## Como rodar

### Pré-requisitos

- [uv](https://docs.astral.sh/uv/) instalado. Ele baixa o Python 3.12 se for preciso.
- Uma chave de API do [Google AI Studio](https://aistudio.google.com/).
- Nenhum serviço externo: o armazenamento é SQLite em arquivo local.

### Variáveis do `.env`

Copie `.env.example` para `.env` (o `.env` fica fora do Git) e preencha a chave:

| Variável | Significado |
| --- | --- |
| `GOOGLE_API_KEY` | Obrigatória. Chave do Google AI Studio. |
| `GOOGLE_GENAI_USE_VERTEXAI` | Deixe `FALSE`: usa a chave do AI Studio, não o Vertex AI. |
| `AURORA_MODELO` | Opcional. Modelo Gemini de todos os agentes. Padrão: `gemini-3.5-flash-lite`. |
| `AURORA_DB_PATH` | Opcional. Arquivo SQLite do condomínio. Padrão: `armazenamento/condominio.db`; caminho relativo conta a partir da raiz do projeto. |

### Restaurar os dados e subir a API

Bash:

```bash
cp .env.example .env
```

PowerShell:

```powershell
Copy-Item .env.example .env
```

Edite o `.env` e preencha `GOOGLE_API_KEY`. Depois, no mesmo terminal:

```bash
uv sync
```

```bash
uv run aurora-restaurar
```

```bash
uv run aurora-api
```

A API responde em `http://localhost:8000`. Em outro terminal, confira os dados iniciais pelas rotas de verificação:

```bash
curl http://localhost:8000/apartamentos/101/reservas
curl http://localhost:8000/apartamentos/302/visitantes
```

O primeiro deve listar a `RSV-1377`, e o segundo, Marina Duarte.

Notas:

- `uv run aurora-restaurar` volta reservas e visitantes ao estado de `dados/`. Ele **não** apaga as sessões e **não** zera o contador de códigos.
- Não apague a pasta `armazenamento/` à mão: isso zera o contador e perde as sessões. Para voltar ao estado inicial, use o comando de restauração.
- Se o banco nunca foi inicializado, `uv run aurora-api` carrega os dados iniciais sozinho. Num banco existente, ele nunca sobrescreve nada.
- Ctrl+C encerra a API de forma limpa. Rodar `uv run aurora-api` de novo, sem restaurar, mantém sessões, reservas e visitantes.
- O free tier do Gemini limita as requisições por minuto. A API tenta de novo sozinha (cerca de 1 minuto no total), então algumas respostas podem demorar; se a cota acabar, a rota devolve `503`.

### Verificar

Checagem estática do repositório (sem chamar o modelo): versão exata do ADK, `dados/` idêntico ao commit base, nenhuma chave versionada, agentes e tools, e os trechos deste README.

```bash
uv run python scripts/verificar_repositorio.py
```

Roteiro dos passos 1 a 14 do avaliador contra a API, com muitas chamadas ao modelo. O script restaura os dados, sobe a API, reinicia no passo 13 e a encerra no fim:

```bash
uv run python scripts/verificar_fluxo.py --gerenciar-servidor
```

Com a API já no ar, rode sem a flag: no passo 13 o script pede que você pare a API com Ctrl+C e a suba de novo. Dá para rodar em fases com `--ate-passo N` e `--desde-passo N`. A variável `AURORA_URL` (padrão `http://localhost:8000`) muda o endereço da API.

## Desenvolvimento (OpenSpec)

O projeto foi feito com specs (OpenSpec): o comportamento vigente fica em `openspec/specs/` e o histórico de cada mudança, com o design e as tarefas, em `openspec/changes/archive/`. O enunciado original do desafio está no [repositório base](https://github.com/devfullcycle/mba-ia-desafio-criacao-agente).
