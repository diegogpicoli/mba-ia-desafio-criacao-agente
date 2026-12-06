# Proposal

## Why

A camada de dados já garante as regras de integridade, mas o morador ainda não tem com quem conversar. O enunciado aponta o maior risco do desafio: a confirmação de ações. A rota de confirmações pode aceitar a resposta e a ação não executar, sem erro, quando a resposta não chega ao agente que pediu a confirmação. Quem escolhe esse agente é o Runner, e a escolha depende da topologia, do serviço de sessão e da configuração de retomada. Por isso a confirmação precisa ser construída e provada **junto com a topologia real de agentes e com a sessão persistida**, inclusive depois de reiniciar a API. Um protótipo isolado poderia funcionar e quebrar quando os agentes de verdade entrassem.

O nome previsto antes era `confirmacao-pela-api`. Ele foi ampliado para `sessoes-e-confirmacao` porque a prova da Garantia 1 só vale com o agente principal e os especialistas de reservas e de visitantes no lugar.

## What Changes

- Sessões do ADK persistidas em SQLite (`armazenamento/sessoes.db`), com o apartamento gravado no state na criação e registrado também numa tabela de sessões do condomínio.
- Agente principal (`recepcao`) que distribui o trabalho para dois especialistas acionados por transferência: `reservas` e `visitantes`.
- Tools dos especialistas que leem e gravam pela camada de repositório, com o apartamento sempre vindo da sessão e nunca de um parâmetro escolhido pelo modelo:
  - reservas: listar áreas, listar as minhas reservas, consultar disponibilidade (só livre ou ocupada), reservar área, cancelar a minha reserva;
  - visitantes: listar os meus visitantes, autorizar visitante.
- Confirmação decidida em código: reservar área com taxa maior que zero e data livre pede confirmação; autorizar visitante sempre pede; reservar área sem taxa e cancelar não pedem.
- Rotas de conversa do contrato: `POST /sessoes` (201), `POST /sessoes/{id}/mensagens` (200, com `resposta` e `confirmacoes_pendentes`), `POST /sessoes/{id}/confirmacoes` (200 ou 409), `GET /sessoes/{id}/eventos` (200), todas com `404` para sessão inexistente.
- Variáveis de ambiente para escolher o modelo Gemini de cada agente, com valores padrão no código.

### Fora de escopo (entra em mudanças futuras)

- Especialista do regulamento e a Garantia 4 (consulta por capítulo, nenhum capítulo de outro assunto nos eventos): mudança `regulamento-e-fluxo-completo`.
- Prova da Garantia 5 pela API, com duas aprovações simultâneas em sessões diferentes (passo 14), e o roteiro completo do fluxo do avaliador (passos 1 a 14): mudança `regulamento-e-fluxo-completo`. Esta mudança só evita regressões nessa direção, como lock entre sessões.
- README final (Arquitetura, Garantias, Como rodar): mudança `readme-entrega`.

## Capabilities

### New Capabilities
- `api-conversa`: rotas de sessão, mensagens, confirmações e eventos, com formatos e códigos de status do contrato.
- `confirmacao-acoes`: quais ações ficam pendentes, como a pendência é exposta e como aprovar ou negar executa a ação no máximo uma vez (Garantia 1).
- `isolamento-apartamento`: o apartamento da sessão como única fonte para as tools, e nenhum dado de outro apartamento na conversa ou nos eventos (Garantia 2).
- `persistencia-sessao`: conversas e eventos que sobrevivem ao reinício da API e continuam aceitando mensagens e confirmações (Garantia 3).
- `assistente-agentes`: o agente principal, os especialistas, como cada um é acionado e o princípio de que reservas e visitantes só são lidos e gravados por tools.

### Modified Capabilities
- (nenhuma: `projeto-execucao`, `dados-condominio` e `api-verificacao` seguem válidas como estão. As novas variáveis do `.env.example` já são cobertas pelo requisito existente de listar as variáveis necessárias.)

## Impact

- Novos módulos em `src/aurora/`: agentes, tools, runner/sessões e as rotas de conversa em `api.py`.
- Nova tabela `sessoes` no banco do condomínio. A restauração **não** apaga sessões nem esse registro.
- Novo arquivo `armazenamento/sessoes.db`, já ignorado pelo Git.
- Passa a ser necessária uma `GOOGLE_API_KEY` válida para as rotas de conversa. As rotas de verificação continuam sem depender dela.
- Versão do ADK: `2.16.0` é validada aqui. Se a retomada falhar com a sessão persistida, recua para `2.9.1`.
