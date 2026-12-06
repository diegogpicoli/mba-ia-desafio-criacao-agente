# Tasks

## 1. Projeto e dependências

- [x] 1.1 Criar o projeto com `uv init --package` (Python 3.12, `.python-version`, pacote `src/aurora/`) e verificar que `uv run python -c "import aurora"` funciona
- [x] 1.2 Adicionar `google-adk==2.16.0`, `fastapi`, `uvicorn` e `python-dotenv`, gerar o `uv.lock` e verificar com `uv sync` num diretório limpo e com `uv pip show google-adk` mostrando 2.16.0
- [x] 1.3 Declarar os entry points `aurora-api` e `aurora-restaurar` em `[project.scripts]` e verificar que `uv run aurora-restaurar --help` (ou a execução sem argumentos) é encontrado
- [x] 1.4 Criar `.env.example` (`GOOGLE_API_KEY=`, `GOOGLE_GENAI_USE_VERTEXAI=FALSE`, `AURORA_DB_PATH=`), acrescentar `armazenamento/` ao `.gitignore` e verificar com `git check-ignore .env armazenamento/x.db` que os dois são ignorados

## 2. Banco e schema

- [x] 2.1 Implementar `config.py`, com caminhos resolvidos a partir da raiz do projeto e `.env` carregado, e verificar que os caminhos saem corretos rodando de outro diretório
- [x] 2.2 Implementar `banco.py` (conexão com `timeout=10`, WAL, `foreign_keys=ON`, criação idempotente do schema do design D3, incluindo `ux_reserva_ativa` e `contador_codigos`) e verificar com `sqlite3 ... ".schema"` que o índice parcial existe

## 3. Repositório

- [x] 3.1 Implementar as leituras `listar_reservas_ativas(apartamento)`, `listar_visitantes(apartamento)`, `area_existe(area)`/`obter_area(area)` e `data_disponivel(area, data)` (só booleano) e verificar à mão contra os dados iniciais
- [x] 3.2 Implementar `criar_reserva(apartamento, area, data)` com `BEGIN IMMEDIATE`, incremento do contador e `INSERT` direto, mapeando o `IntegrityError` de `ux_reserva_ativa` para o resultado `ocupada`, e verificar que reservar o salão em 2030-03-16 retorna `ocupada` sem exceção
- [x] 3.3 Implementar `cancelar_reserva(apartamento, area, data)` com `UPDATE` filtrado por apartamento e status, devolvendo `cancelada` ou `nao_encontrada`, e verificar que o 101 não consegue cancelar a `RSV-4821` e consegue cancelar a `RSV-1377`
- [x] 3.4 Implementar `autorizar_visitante(apartamento, nome, data)` e verificar que Joana Ribeiro aparece em `listar_visitantes("101")`
- [x] 3.5 Verificar a exclusividade sob concorrência com um script descartável que dispara N threads chamando `criar_reserva` para a mesma área e data: exatamente uma `criada`, o resto `ocupada`, nenhuma exceção

## 4. Restauração

- [x] 4.1 Implementar `restaurar.py` conforme o design D5 (schema, upsert de áreas e apartamentos, recarga de reservas e visitantes, contador preservado) e verificar que, depois de criar e cancelar reservas, `uv run aurora-restaurar` volta exatamente ao estado de `dados/`
- [x] 4.2 Verificar que um código emitido antes da restauração não se repete depois dela, e que `git status dados/` continua limpo

## 5. API e subida

- [x] 5.1 Implementar `api.py` com `GET /apartamentos/{numero}/reservas` (`codigo`, `area`, `data`) e `GET /apartamentos/{numero}/visitantes` (`nome`, `data`), e a garantia de schema e carga inicial só com banco vazio na subida, e verificar as respostas exatas do contrato com `curl`
- [x] 5.2 Implementar `servidor.py` (`uv run aurora-api` sobe o uvicorn em 127.0.0.1:8000) e verificar que um Ctrl+C seguido do mesmo comando preserva uma reserva criada antes
- [x] 5.3 Adicionar no topo do `README.md` uma seção provisória "Como rodar" com os pré-requisitos, as variáveis do `.env`, `uv sync`, `uv run aurora-restaurar` e `uv run aurora-api` (mantendo o enunciado abaixo até a mudança `readme-entrega`) e verificar que os comandos funcionam exatamente como escritos
- [x] 5.4 Fazer `servidor.py` escutar em `127.0.0.1:8000` e também em `[::1]:8000` (sockets AF_INET e AF_INET6 com `IPV6_V6ONLY`, caindo só no IPv4 se o IPv6 não existir), para `http://localhost:8000` responder rápido a clientes que tentam IPv6 primeiro, e verificar o tempo com `Invoke-RestMethod` e `urllib` e o `curl` em `localhost`, `127.0.0.1` e `[::1]`

## 6. Verificação manual pelo fluxo do avaliador

- [x] 6.1 **Passo 1:** num clone limpo, copiar `.env.example` para `.env`, rodar `uv sync`, `uv run aurora-restaurar` e `uv run aurora-api`, e conferir que `GET /apartamentos/101/reservas` lista a `RSV-1377` e `GET /apartamentos/302/visitantes` lista Marina Duarte
- [x] 6.2 **Base dos passos 13 e 15:** conferir que reservas gravadas sobrevivem ao reinício, que o `google-adk` está fixado com `==`, que `dados/` está idêntico ao `upstream/main` (`git diff upstream/main -- dados/` vazio) e que nenhum `.env` ou chave está versionado

## Workflow follow-up

- Fazer commit e push na `main` do fork depois da revisão.
- Arquivar a mudança (`/opsx:archive`) para promover as specs a `openspec/specs/`.
- Próxima mudança: `confirmacao-pela-api` (protótipo da Garantia 1 com sessão persistida e reinício).
