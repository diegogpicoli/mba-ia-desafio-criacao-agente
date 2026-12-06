# Design

## Context

O repositório tem só `dados/` (JSON e o regulamento), `README.md` (o enunciado) e um `.gitignore` com `.env`, `.venv/` e `__pycache__/`. Não existe código. Os dados mostram: 3 áreas (salão R$150, churrasqueira R$80, quadra R$0), 6 apartamentos, 3 reservas com códigos `RSV-nnnn` e 2 visitantes. As próximas mudanças (sessões do ADK, agentes e tools) vão construir em cima desta camada, então as decisões daqui precisam servir para elas. Motivação em `proposal.md`; comportamento exigido em `specs/`.

## Goals / Non-Goals

**Goals:**
- Garantir a exclusividade por área e data e a unicidade dos códigos **no banco**, e não em código Python que confere antes de gravar.
- Oferecer uma camada de repositório pequena, síncrona e testável à mão, com resultados explícitos (`criada`, `ocupada`, `nao_encontrada`) em vez de exceções, para as tools das próximas mudanças devolverem respostas normais.
- Estabelecer o layout do pacote e os comandos (subida e restauração) que o README vai citar.

**Non-Goals:**
- Persistência de sessão do ADK (próxima mudança). Aqui só fica reservado o local do arquivo.
- Validação de formato de data e regras de antecedência (fora de escopo do desafio; datas são tratadas como texto AAAA-MM-DD).
- Rotas de sessão e conversa.

## Decisions

### D1. Layout: pacote `src/aurora/` com entry points do uv
```
pyproject.toml, uv.lock, .python-version, .env.example
src/aurora/
  config.py      # caminhos (raiz do projeto, dados/, banco) e leitura do .env
  banco.py       # conexão, PRAGMAs, criação do schema
  repositorio.py # operações de leitura e escrita com resultados explícitos
  restaurar.py   # comando de restauração (main)
  api.py         # app FastAPI e rotas de verificação
  servidor.py    # comando de subida (main), roda uvicorn
```
Os comandos ficam em `[project.scripts]`: `uv run aurora-api` e `uv run aurora-restaurar`. Os caminhos são resolvidos a partir da raiz do projeto, e não do diretório atual, para funcionar de qualquer pasta.
*Alternativa:* `uv run uvicorn aurora.api:app --port 8000`. Funciona, mas é mais longo, expõe detalhes de host e porta no README e é mais fácil de digitar errado.

### D2. SQLite com `sqlite3` da biblioteca padrão, um arquivo só para o condomínio
O banco fica em `armazenamento/condominio.db` (configurável por `AURORA_DB_PATH`), com o diretório `armazenamento/` no `.gitignore`. A sessão do ADK vai usar outro arquivo no mesmo diretório (`sessoes.db`), decidido na próxima mudança. Arquivos separados evitam que a gravação de eventos da sessão concorra pelo mesmo lock da gravação de reservas.
Cada operação abre a própria conexão com `timeout=10` (busy timeout) e `PRAGMA journal_mode=WAL`, `foreign_keys=ON`. As rotas são `def` síncronas, e o FastAPI as executa no threadpool.
*Alternativas:* Postgres em container (exigiria um serviço extra documentado, sem ganho para o desafio); SQLAlchemy ou aiosqlite (mais camada sem necessidade, porque a exclusividade vem do índice, não do driver).

### D3. Schema e onde mora cada garantia
```sql
areas(id TEXT PK, nome TEXT, taxa REAL)
apartamentos(numero TEXT PK, morador TEXT)
reservas(codigo TEXT PK, apartamento TEXT FK, area TEXT FK, data TEXT,
         status TEXT CHECK(status IN ('ativa','cancelada')), criada_em, cancelada_em)
CREATE UNIQUE INDEX ux_reserva_ativa ON reservas(area, data) WHERE status = 'ativa';
visitantes(id INTEGER PK, apartamento TEXT FK, nome TEXT, data TEXT, criado_em)
contador_codigos(id INTEGER PK CHECK(id = 1), ultimo INTEGER NOT NULL)
```
- **Exclusividade (Garantia 5):** o índice único **parcial** `ux_reserva_ativa`. A criação de reserva faz o `INSERT` direto, sem `SELECT` antes. O `sqlite3.IntegrityError` dessa restrição vira o resultado `ocupada`. Como o SQLite serializa escritores, duas transações concorrentes não conseguem as duas gravar a mesma `(area, data)` ativa.
- **Cancelamento lógico:** `UPDATE ... SET status='cancelada' WHERE apartamento=? AND area=? AND data=? AND status='ativa'`. Se `rowcount == 0`, o resultado é `nao_encontrada`. O filtro por apartamento está no próprio `WHERE`, então nunca existe um caminho que cancele reserva de outro apartamento.
- **Disponibilidade:** `SELECT 1 ... LIMIT 1` devolve só um booleano, sem nenhuma coluna de dono ou código.

### D4. Código de reserva: contador persistente com prefixo próprio
Formato `AUR-000001`. Na mesma transação (`BEGIN IMMEDIATE`) da reserva, o sistema incrementa `contador_codigos.ultimo`, monta o código e faz o `INSERT`. Se o `INSERT` falhar por `ocupada`, o rollback desfaz também o incremento.
- O prefixo `AUR-` nunca colide com os `RSV-` iniciais.
- `codigo` é PK, então qualquer colisão hipotética falha no banco em vez de duplicar.
- A restauração **não** zera o contador, então códigos emitidos antes de uma restauração não voltam.

*Alternativas:* UUID truncado (colisão improvável, mas não impossível, e um código feio na conversa); `MAX(numero)+1` sobre as reservas (repetiria códigos depois de uma restauração que apaga linhas).

### D5. Restauração
`aurora-restaurar` cria o schema se ele não existir. Numa transação, faz upsert de `areas` e `apartamentos`, apaga todas as linhas de `reservas` e `visitantes` e reinsere as de `dados/reservas.json` (todas como `ativa`) e `dados/visitantes.json`. O contador só é criado (`INSERT OR IGNORE` com `ultimo = 0`), nunca reiniciado. Os arquivos de `dados/` são abertos só para leitura.
Na subida, a API também garante o schema e, **somente se a tabela `areas` estiver vazia** (banco nunca inicializado), executa a mesma carga inicial. Isso evita uma API vazia caso o avaliador esqueça de restaurar, sem nunca sobrescrever dados existentes num reinício.

### D6. Dependências e versão do ADK
`google-adk==2.16.0` (a mais recente da série 2 no PyPI em 2026-12-06), `fastapi`, `uvicorn`, `python-dotenv`. O enunciado avisa que a retomada da confirmação mudou entre versões (testada pelo curso em 2.2.0 e 2.9.1). A versão escolhida aqui é **provisória**: o protótipo da mudança `confirmacao-pela-api` a valida com sessão persistida e, se falhar, recua para `2.9.1`, que a equipe do curso já testou.

### D7. `.env.example`
`GOOGLE_API_KEY=`, `GOOGLE_GENAI_USE_VERTEXAI=FALSE` e `AURORA_DB_PATH=` (opcional, com valor padrão no código). As variáveis de modelo de cada agente entram na mudança dos agentes.

## Risks / Trade-offs

- **[`database is locked` sob concorrência vira 500]** → busy timeout de 10s, WAL e transações curtas com `BEGIN IMMEDIATE`. A prova real com duas aprovações simultâneas fica na mudança de concorrência.
- **[Apagar `armazenamento/` à mão zera o contador de códigos]** → documentar no README que a restauração usa o comando, nunca a remoção do arquivo. O prefixo `AUR-` ainda evita colisão com os códigos iniciais.
- **[Carga automática na subida mascarar o esquecimento da restauração]** → ela só roda com o banco vazio. O passo 1 do avaliador restaura explicitamente de qualquer forma.
- **[ADK 2.16.0 se comportar diferente do testado pelo curso]** → a versão é provisória, validada no protótipo da próxima mudança, com recuo planejado para 2.9.1.
- **[Datas inválidas gravadas como texto]** → aceito, porque validação de datas está fora de escopo. As tools da mudança de agentes podem validar o formato AAAA-MM-DD antes de chamar o repositório.
