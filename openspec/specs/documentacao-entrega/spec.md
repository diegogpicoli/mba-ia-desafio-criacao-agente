# documentacao-entrega Specification

## Purpose

Garante que a entrega documente a arquitetura, as cinco garantias (com arquivo e trecho de código reais) e como rodar o projeto, de forma que o avaliador consiga conferir essas afirmações contra o repositório (passo 15).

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
- **WHEN** o avaliador compara cada trecho citado na seção Garantias com o arquivo indicado
- **THEN** todos os trechos são encontrados, linha a linha e na mesma ordem, no arquivo indicado

### Requirement: Como rodar reproduzível
A seção Como rodar MUST listar os pré-requisitos, todas as variáveis do `.env.example` com o significado de cada uma, o comando de restauração e o comando de subida, e esses comandos MUST funcionar exatamente como escritos num clone limpo.

#### Scenario: Clone limpo seguindo o README
- **WHEN** alguém clona o fork, copia `.env.example` para `.env`, preenche a chave e executa os comandos do README na ordem
- **THEN** a API responde em `http://localhost:8000`, e `GET /apartamentos/101/reservas` lista a `RSV-1377`
