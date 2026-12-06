# Proposal

## Why

O repositório base traz só os dados do condomínio em `dados/`. Antes de existir qualquer agente, é preciso ter o projeto Python montado e uma camada de dados persistente para gravar as mudanças. Os JSON de `dados/` não podem ser alterados, então as mudanças precisam ficar em outro lugar. Essa camada também precisa garantir desde já duas regras que não podem depender do modelo: a exclusividade da reserva por área e data no instante da gravação (Garantia 5) e os códigos de reserva que nunca se repetem (regra de negócio 5). Com isso pronto, o passo 1 do fluxo do avaliador já fica verificável sem nenhuma chamada ao Gemini.

## What Changes

- Projeto Python gerenciado por uv (`pyproject.toml` e `uv.lock`), com Python 3.12+, `google-adk` fixado em versão exata da série 2, FastAPI e Uvicorn.
- `.env.example` com os nomes das variáveis (sem valores) e `.gitignore` cobrindo `.env` e os arquivos de banco locais.
- Banco SQLite local com as tabelas de áreas, apartamentos, reservas e visitantes, mais um contador de códigos de reserva:
  - índice único parcial que impede duas reservas **ativas** na mesma área e data;
  - cancelamento lógico (a linha da reserva cancelada continua existindo);
  - geração de código pelo sistema a partir de um contador persistente que nunca volta atrás.
- Camada de repositório com operações de leitura e escrita (listar, conferir disponibilidade, criar e cancelar reserva, autorizar visitante). Todas recebem o apartamento como argumento explícito e já estão prontas para as tools das próximas mudanças.
- Comando de restauração que volta reservas e visitantes ao estado dos arquivos de `dados/` sem mexer neles.
- API FastAPI em `http://localhost:8000` com as rotas de verificação `GET /apartamentos/{numero}/reservas` e `GET /apartamentos/{numero}/visitantes`, e um comando único para subir a API.

### Fora de escopo (entra em mudanças futuras)

- Sessões, rotas `POST /sessoes`, `/mensagens`, `/confirmacoes` e `GET /eventos`, e a persistência de sessão do ADK: mudança `confirmacao-pela-api` (protótipo da Garantia 1 com sessão persistida, Garantia 3).
- Agentes, especialistas e tools; apartamento vindo da sessão (Garantia 2); consulta ao regulamento (Garantia 4): mudança `agentes-e-tools`.
- Prova de concorrência pela API com duas aprovações simultâneas (passo 14): mudança `concorrencia-e-fluxo-avaliador`. Esta mudança só entrega a restrição no banco.
- README final com Arquitetura, Garantias e Como rodar: mudança `readme-entrega`.

## Capabilities

### New Capabilities
- `projeto-execucao`: como o projeto é instalado, configurado e executado (uv, versão fixada do ADK, variáveis de ambiente, comando de subida da API).
- `dados-condominio`: armazenamento persistente de reservas e visitantes, regras de integridade gravadas no banco (exclusividade por área e data, códigos que não se repetem, cancelamento lógico) e restauração do estado inicial.
- `api-verificacao`: rotas de leitura direta dos dados do condomínio usadas pelo avaliador, sem passar pelo modelo.

### Modified Capabilities
- (nenhuma: ainda não existem specs no projeto)

## Impact

- Novos arquivos: `pyproject.toml`, `uv.lock`, `.python-version`, `.env.example` e o pacote `src/aurora/` (configuração, banco, repositório, restauração, API).
- `.gitignore` passa a ignorar também o diretório do banco local.
- Novas dependências: `google-adk` (fixado), `fastapi`, `uvicorn`, `python-dotenv`.
- `dados/` é só lido, nunca escrito.
