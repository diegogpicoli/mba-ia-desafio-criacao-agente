# documentacao-entrega Specification

## Purpose

Garante que a entrega documente a arquitetura, as cinco garantias (com arquivo e trecho de código reais) e como rodar o projeto, e que essas afirmações possam ser conferidas automaticamente contra o repositório (passo 15 do avaliador).

## Requirements

### Requirement: README substitui o enunciado
O `README.md` da raiz MUST conter as seções `Arquitetura`, `Garantias` e `Como rodar`, e MUST NOT conter o texto do enunciado do desafio.

#### Scenario: Leitura do README
- **WHEN** o avaliador abre o `README.md` do fork
- **THEN** encontra as três seções, e não encontra seções do enunciado como "Fluxo do avaliador" ou "Critérios de aceite"

### Requirement: Arquitetura descreve cada agente
A seção Arquitetura MUST descrever cada agente (o principal e todos os especialistas), com sua responsabilidade, como é acionado (transferência ou tool) e o motivo da escolha.

#### Scenario: Agentes documentados
- **WHEN** o avaliador lê a seção Arquitetura
- **THEN** encontra `recepcao`, `reservas`, `visitantes` e `regulamento`, cada um com responsabilidade, forma de acionamento e motivo

### Requirement: Garantias com arquivo e trecho reais
A seção Garantias MUST trazer, para cada uma das cinco garantias, o caminho do arquivo, um trecho de código copiado literalmente dele e a explicação de por que a garantia não depende do que o modelo decide.

#### Scenario: Trecho citado existe
- **WHEN** a checagem do repositório compara cada trecho citado na seção Garantias com o arquivo indicado
- **THEN** todos os trechos são encontrados, linha a linha e na mesma ordem, no arquivo indicado

#### Scenario: Trecho desatualizado é detectado
- **GIVEN** um trecho citado no README que não existe mais no arquivo indicado
- **WHEN** a checagem do repositório roda
- **THEN** ela aponta o trecho e o arquivo e termina com falha

### Requirement: Como rodar reproduzível
A seção Como rodar MUST listar os pré-requisitos, todas as variáveis do `.env.example` com o significado de cada uma, o comando de restauração e o comando de subida, e esses comandos MUST funcionar exatamente como escritos num clone limpo.

#### Scenario: Clone limpo seguindo o README
- **WHEN** alguém clona o fork, copia `.env.example` para `.env`, preenche a chave e executa os comandos do README na ordem
- **THEN** a API responde em `http://localhost:8000`, e `GET /apartamentos/101/reservas` lista a `RSV-1377`

### Requirement: Checagem automática do repositório
O repositório SHALL oferecer um comando que verifica, sem chamar o modelo, os itens estáticos do passo 15: versão exata do ADK (série 2, >= 2.2.0), `dados/` idêntico ao commit base, nenhum `.env` versionado nem chave em arquivos versionados, agente principal com pelo menos dois especialistas e sem o regulamento nas instruções, nenhuma tool com parâmetro de apartamento e os trechos do README existentes.

#### Scenario: Repositório conforme
- **WHEN** o comando roda num clone limpo do fork
- **THEN** cada item aparece como OK e o código de saída é 0
