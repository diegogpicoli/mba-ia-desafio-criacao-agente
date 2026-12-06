# projeto-execucao Specification

## Purpose

Define como o projeto é instalado, configurado e executado num clone limpo, para que o avaliador suba a API com comandos documentados e sem nenhuma chave versionada.

## Requirements

### Requirement: Instalação reprodutível com uv
O projeto SHALL ser instalável com `uv sync` num clone limpo, com `pyproject.toml` e `uv.lock` versionados e Python 3.12 ou superior.

#### Scenario: Instalação em clone limpo
- **WHEN** o avaliador roda `uv sync` num clone limpo do fork
- **THEN** as dependências são instaladas sem erro a partir do `uv.lock`

### Requirement: Versão exata do Google ADK
O projeto MUST declarar `google-adk` com versão exata (operador `==`), da série 2 e igual ou superior a 2.2.0.

#### Scenario: Conferência da versão fixada
- **WHEN** o avaliador lê a dependência `google-adk` no `pyproject.toml`
- **THEN** ela aparece fixada com `==` numa versão `2.x.y` >= `2.2.0`, e o `uv.lock` resolve exatamente essa versão

### Requirement: Nenhuma chave versionada
O repositório MUST NOT conter chaves de API. O `.env` MUST ficar fora do Git, e o `.env.example` MUST listar os nomes de todas as variáveis necessárias, sem valores.

#### Scenario: Preparação do ambiente pelo avaliador
- **WHEN** o avaliador copia `.env.example` para `.env` e preenche a própria chave
- **THEN** o `.env` é ignorado pelo Git e o projeto lê dele as variáveis de que precisa

#### Scenario: Busca por segredos no repositório
- **WHEN** o repositório é inspecionado
- **THEN** não existe arquivo `.env` versionado nem valor de chave em nenhum arquivo versionado

### Requirement: Comando único de subida da API
O projeto SHALL oferecer um comando documentado que sobe a API em `http://localhost:8000`. Rodar o mesmo comando de novo depois de um Ctrl+C MUST subir a API de novo sem apagar dados.

#### Scenario: Subida da API
- **WHEN** o avaliador executa o comando de subida
- **THEN** a API passa a responder em `http://localhost:8000`

#### Scenario: Reinício preserva os dados
- **WHEN** a API é parada com Ctrl+C e o mesmo comando é executado de novo, sem restaurar
- **THEN** as reservas e visitantes gravados antes do reinício continuam nas rotas de verificação

### Requirement: Dados de partida intocados
O sistema MUST apenas ler os arquivos de `dados/`, nunca escrever neles. Eles MUST permanecer idênticos aos do repositório base.

#### Scenario: Uso completo não altera dados/
- **WHEN** a API é usada, reiniciada e os dados são restaurados
- **THEN** `git status` não mostra nenhuma alteração em `dados/`
