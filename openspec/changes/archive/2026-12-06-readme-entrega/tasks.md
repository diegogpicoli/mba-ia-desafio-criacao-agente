# Tasks

## 1. Checagem do repositório

- [x] 1.1 Criar `scripts/verificar_repositorio.py` com os itens 1 a 5 do design D4 (ADK, `dados/` contra `be87e1d`, segredos, agentes, tools) e verificar que todos dão OK no estado atual
- [x] 1.2 Implementar o item 6 (README: seções, ausência do enunciado, `<!-- trecho: caminho -->` conferido linha a linha na mesma ordem, caminhos `src/...` existentes) e verificar que ele acusa FALHA no README atual, que ainda contém o enunciado e não tem as seções

## 2. README

- [x] 2.1 Reescrever `README.md` do zero conforme o design D1 a D3: Arquitetura (visão geral, tabela de agentes com responsabilidade, acionamento e motivo, tools, armazenamento, rotas), Garantias (as cinco, no formato do D2, com trechos literais) e Como rodar (pré-requisitos, tabela de variáveis, comandos em Bash e PowerShell, notas e verificação). Nenhuma frase do enunciado e nenhum dado pessoal
- [x] 2.2 Verificar o README com `uv run python scripts/verificar_repositorio.py`: todos os itens OK, saída 0. Depois alterar temporariamente uma linha de um trecho no README, confirmar que a checagem acusa FALHA com arquivo e trecho, e desfazer
- [x] 2.3 Conferir à mão que cada afirmação de Arquitetura e Garantias corresponde ao código atual (nomes de agentes, flags, tools, arquivos de banco, rotas, códigos 201/200/404/409/503); qualquer divergência vai para o relatório, descrevendo o código como ele é

## 3. Ajustes de apoio

- [x] 3.1 Atualizar o `context` do `openspec/config.yaml` (design D5) e verificar com `openspec validate --specs --strict`
- [x] 3.2 Atualizar o docstring de `scripts/verificar_fluxo.py` se ele citar o README provisório, e verificar com `grep -n "provis" scripts/ src/ -r` vazio

## 4. Verificação manual pelo fluxo do avaliador

- [x] 4.1 **Passos 1 e 15 em clone limpo local:** clonar o repositório local numa pasta temporária fora do projeto, depois do commit da orquestradora ou, se ainda não houver commit, copiando os arquivos versionados e os novos sem `.venv/`, `armazenamento/` e `.env`. Copiar o `.env` real, seguir o "Como rodar" do README **exatamente como escrito** (`uv sync`, `uv run aurora-restaurar`, `uv run aurora-api`), conferir `GET /apartamentos/101/reservas` com `RSV-1377` e `GET /apartamentos/302/visitantes` com Marina Duarte, rodar `scripts/verificar_repositorio.py` no clone (todos OK), parar a API e apagar a pasta temporária

## Workflow follow-up

- A orquestradora revisa o README contra o passo 15 e os critérios de aceite, arquiva, commita e faz push.
- Depois do push, a orquestradora faz a conferência final num clone limpo **do GitHub**: README, `verificar_repositorio.py` e o roteiro completo `verificar_fluxo.py --gerenciar-servidor`.
