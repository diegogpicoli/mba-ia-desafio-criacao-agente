# Proposal

## Why

O comportamento do desafio está completo: o roteiro dos passos 1 a 14 passa com Ctrl+C real. O que falta é a parte da entrega que o avaliador confere no passo 15. O `README.md` na raiz ainda é o enunciado, com uma seção provisória "Como rodar" no topo, e o enunciado exige que ele seja **substituído** por três seções:
- **Arquitetura:** cada agente, sua responsabilidade, como é acionado e por quê.
- **Garantias:** para cada uma das cinco, o arquivo e o trecho do código que a implementam, e por que ela não depende do modelo.
- **Como rodar:** pré-requisitos, variáveis do `.env`, comando de subida e comando de restauração.

O passo 15 também confere que os trechos citados **existem** no repositório. Um README que cite código desatualizado reprova a entrega, mesmo com o sistema funcionando. Por isso, além de escrever o README, esta mudança cria uma checagem automática que garante que cada trecho citado existe no arquivo indicado, e uma conferência final num clone limpo do GitHub.

## What Changes

- `README.md` reescrito do zero, sem o enunciado, com as seções Arquitetura, Garantias e Como rodar. Uma seção curta de verificação aponta para `scripts/verificar_fluxo.py`.
- Na seção Garantias, cada garantia cita o arquivo e um trecho literal de código em bloco, seguido do porquê de não depender do modelo.
- Novo `scripts/verificar_repositorio.py`, que automatiza as checagens estáticas do passo 15:
  - `google-adk` fixado com `==` na série 2, versão 2.2.0 ou superior;
  - `dados/` idêntico ao commit base do enunciado;
  - nenhum `.env` versionado e nenhum padrão de chave em arquivos versionados;
  - o agente principal tem pelo menos dois especialistas e não recebe o regulamento nas instruções;
  - nenhuma tool tem parâmetro de apartamento;
  - cada trecho de código citado no README existe no arquivo indicado.
- O `openspec/config.yaml` passa a dizer onde o enunciado continua disponível depois da troca do README (commit base e `upstream/main`).

### Fora de escopo

- Nenhuma mudança de comportamento da API ou dos agentes. Se a redação do README revelar alguma divergência entre o que se quer documentar e o código, o README descreve o código **como ele é**, e a divergência é reportada à orquestradora em vez de corrigida aqui.

## Capabilities

### New Capabilities
- `documentacao-entrega`: o README da entrega (seções obrigatórias, trechos de código que existem, instruções de execução reproduzíveis) e a checagem automática do repositório para o passo 15.

### Modified Capabilities
- (nenhuma: `projeto-execucao` já exige os comandos, as variáveis e a versão fixada; esta mudança só os documenta e confere.)

## Impact

- `README.md` substituído. O enunciado continua acessível no commit `be87e1d` e no repositório base.
- Novo `scripts/verificar_repositorio.py`, sem chamadas ao modelo e sem dependência de rede além do `git`.
- `openspec/config.yaml`: ajuste de texto no `context`.
