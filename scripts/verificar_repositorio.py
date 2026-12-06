"""Checagem estática do repositório: os itens do passo 15 que não precisam do modelo.

Rode a partir de qualquer pasta:

    uv run python scripts/verificar_repositorio.py

Itens conferidos (cada um imprime OK ou FALHA):

1. `google-adk` fixado com `==` na série 2 (>= 2.2.0), igual no `uv.lock`;
2. `dados/` idêntico ao commit base do enunciado e sem alterações locais;
3. nenhum `.env` versionado, nenhuma chave em arquivo versionado, `.env.example` sem valores de chave;
4. agente principal com pelo menos dois especialistas e sem o regulamento nas instruções;
5. nenhuma tool com parâmetro de apartamento;
6. README com as seções obrigatórias, sem o enunciado, com os trechos de código da
   seção Garantias existentes nos arquivos indicados e com os caminhos citados existentes.

Não chama o modelo, não sobe a API e só usa a rede se o `git` precisar dela (não precisa).
O código de saída é 0 quando todos os itens passam e 1 quando algum falha.
"""

import re
import subprocess
import sys
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# Commit "chore: enunciado e dados do desafio": o estado de dados/ do repositório base.
COMMIT_BASE = "be87e1d"

PADRAO_CHAVE = re.compile(r"AIza[0-9A-Za-z_-]{30,}")
PADRAO_NOME_DE_CHAVE = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)
PADRAO_TRECHO = re.compile(r"^<!--\s*trecho:\s*(\S+)\s*-->\s*$")
PADRAO_CAMINHO_CITADO = re.compile(r"`((?:src|scripts|dados|openspec)/[^`\s*]+)`")
PADRAO_PASSO_GARANTIA = re.compile(r"^###\s+(\d)\.\s")
PADRAO_DADO_PESSOAL = re.compile(
    r"[A-Za-z]:\\(?:Users|MBA)|/Users/|/home/\w+|[\w.+-]+@[\w-]+\.[\w.]+", re.IGNORECASE
)

SECOES_OBRIGATORIAS = ("Arquitetura", "Garantias", "Como rodar")
TITULOS_DO_ENUNCIADO = {
    "objetivo",
    "o ponto de partida",
    "tecnologias obrigatórias e restrições",
    "regras de negócio",
    "requisitos",
    "contrato da api",
    "fluxo do avaliador",
    "critérios de aceite",
    "entregável",
    "dicas finais",
}
GARANTIAS = ("1", "2", "3", "4", "5")


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8"
    )


def _arquivos_versionados() -> list[Path]:
    saida = _git("ls-files", "-z")
    if saida.returncode != 0:
        raise RuntimeError(saida.stderr.strip() or "git ls-files falhou")
    return [RAIZ / nome for nome in saida.stdout.split("\0") if nome]


def _linhas_sem_vazias(texto: str) -> list[str]:
    """Linhas não vazias, sem a indentação inicial e sem espaços no fim."""
    return [linha.strip() for linha in texto.splitlines() if linha.strip()]


# ------------------------------------------------------------------ itens 1 a 5


def verificar_adk() -> list[str]:
    erros: list[str] = []
    projeto = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    dependencias = [d for d in projeto["project"]["dependencies"] if d.startswith("google-adk")]
    if len(dependencias) != 1:
        return ["pyproject.toml não declara exatamente uma dependência google-adk"]
    casou = re.fullmatch(r"google-adk==(\d+)\.(\d+)\.(\d+)", dependencias[0].replace(" ", ""))
    if not casou:
        return [f"google-adk não está fixado com '==' em X.Y.Z: {dependencias[0]}"]
    maior, menor, correcao = (int(n) for n in casou.groups())
    versao = f"{maior}.{menor}.{correcao}"
    if maior != 2 or (menor, correcao) < (2, 0):
        erros.append(f"google-adk {versao} fora da série 2 com versão >= 2.2.0")
    caminho_lock = RAIZ / "uv.lock"
    if not caminho_lock.exists():
        erros.append("uv.lock não existe")
    else:
        lock = tomllib.loads(caminho_lock.read_text(encoding="utf-8"))
        versoes = [p["version"] for p in lock.get("package", []) if p["name"] == "google-adk"]
        if versoes != [versao]:
            erros.append(f"uv.lock resolve google-adk {versoes}, e o pyproject fixa {versao}")
    return erros


def verificar_dados() -> list[str]:
    existe = _git("cat-file", "-e", f"{COMMIT_BASE}^{{commit}}")
    if existe.returncode != 0:
        return [f"commit base {COMMIT_BASE} não encontrado: o clone precisa ter o histórico completo"]
    erros: list[str] = []
    diferenca = _git("diff", "--quiet", COMMIT_BASE, "--", "dados/")
    if diferenca.returncode != 0:
        erros.append(f"dados/ difere do commit {COMMIT_BASE}")
    estado = _git("status", "--porcelain", "--", "dados/")
    if estado.stdout.strip():
        erros.append("dados/ tem alterações locais: " + estado.stdout.strip().replace("\n", "; "))
    return erros


def verificar_segredos() -> list[str]:
    erros: list[str] = []
    versionados = _arquivos_versionados()
    for arquivo in versionados:
        if arquivo.name == ".env":
            erros.append(f"{arquivo.relative_to(RAIZ).as_posix()} está versionado")
        try:
            texto = arquivo.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if PADRAO_CHAVE.search(texto):
            erros.append(f"padrão de chave de API em {arquivo.relative_to(RAIZ).as_posix()}")
    exemplo = RAIZ / ".env.example"
    if not exemplo.exists():
        erros.append(".env.example não existe")
    else:
        for linha in exemplo.read_text(encoding="utf-8").splitlines():
            nome, separador, valor = linha.partition("=")
            if separador and PADRAO_NOME_DE_CHAVE.search(nome) and valor.strip():
                erros.append(f".env.example traz valor para {nome.strip()}")
    return erros


def _agentes_da_arvore(raiz):
    """O agente e todos os que o seguem, por sub_agents ou por AgentTool."""
    from google.adk.tools import AgentTool

    vistos, fila = [], [raiz]
    while fila:
        agente = fila.pop(0)
        if agente in vistos:
            continue
        vistos.append(agente)
        fila.extend(agente.sub_agents)
        fila.extend(t.agent for t in agente.tools if isinstance(t, AgentTool))
    return vistos


def verificar_agentes() -> list[str]:
    from aurora.agentes import recepcao

    erros: list[str] = []
    especialistas = [a for a in _agentes_da_arvore(recepcao) if a is not recepcao]
    if len(especialistas) < 2:
        erros.append(f"a recepcao tem {len(especialistas)} especialista(s); o mínimo é 2")
    instrucao = recepcao.instruction
    if not isinstance(instrucao, str):
        erros.append("a instrução da recepcao não é um texto fixo; não dá para conferir")
        return erros
    instrucao_normalizada = " ".join(instrucao.split())
    regulamento = (RAIZ / "dados" / "regulamento.md").read_text(encoding="utf-8")
    for linha in regulamento.splitlines():
        linha = " ".join(linha.split())
        if len(linha) >= 30 and linha in instrucao_normalizada:
            erros.append(f"a instrução da recepcao contém texto do regulamento: {linha[:60]}")
            break
    return erros


def verificar_tools() -> list[str]:
    from google.adk.tools import FunctionTool

    from aurora.agentes import recepcao

    erros: list[str] = []
    total = 0
    for agente in _agentes_da_arvore(recepcao):
        for ferramenta in agente.tools:
            if callable(ferramenta) and not hasattr(ferramenta, "_get_declaration"):
                ferramenta = FunctionTool(ferramenta)  # função solta, como em `regulamento`
            declaracao = ferramenta._get_declaration()
            if declaracao is None:
                continue
            # O ADK 2.x declara os parâmetros em `parameters_json_schema`; `parameters` fica vazio.
            parametros = dict((declaracao.parameters_json_schema or {}).get("properties") or {})
            if declaracao.parameters:
                parametros.update(declaracao.parameters.properties or {})
            total += len(parametros)
            for nome in parametros:
                if "apartamento" in nome.lower():
                    erros.append(f"{agente.name}.{declaracao.name} tem o parâmetro '{nome}'")
    if total == 0:  # evita aprovar sem ter lido nenhum parâmetro
        erros.append("nenhum parâmetro de tool encontrado; a checagem não conseguiu ler as declarações")
    return erros


# ----------------------------------------------------------------------- item 6


def _trechos_do_readme(linhas: list[str]) -> list[tuple[int, str, list[str]]]:
    """(linha do comentário, caminho, linhas do bloco) de cada `<!-- trecho: ... -->`."""
    trechos = []
    for numero, linha in enumerate(linhas):
        casou = PADRAO_TRECHO.match(linha.strip())
        if not casou:
            continue
        posicao = numero + 1
        while posicao < len(linhas) and not linhas[posicao].strip():
            posicao += 1
        if posicao >= len(linhas) or not linhas[posicao].startswith("```"):
            trechos.append((numero + 1, casou.group(1), []))
            continue
        bloco = []
        posicao += 1
        while posicao < len(linhas) and not linhas[posicao].startswith("```"):
            bloco.append(linhas[posicao])
            posicao += 1
        trechos.append((numero + 1, casou.group(1), bloco))
    return trechos


def _aparece_em_sequencia(procuradas: list[str], arquivo: list[str]) -> bool:
    tamanho = len(procuradas)
    return any(
        arquivo[i : i + tamanho] == procuradas for i in range(len(arquivo) - tamanho + 1)
    )


def verificar_readme() -> list[str]:
    caminho = RAIZ / "README.md"
    if not caminho.exists():
        return ["README.md não existe"]
    texto = caminho.read_text(encoding="utf-8")
    linhas = texto.splitlines()
    erros: list[str] = []

    titulos = [
        (len(m.group(1)), m.group(2).strip())
        for m in (re.match(r"^(#{1,6})\s+(.*)$", linha) for linha in linhas)
        if m
    ]
    secoes = [t for nivel, t in titulos if nivel == 2]
    for obrigatoria in SECOES_OBRIGATORIAS:
        if not any(s.lower() == obrigatoria.lower() for s in secoes):
            erros.append(f"seção '{obrigatoria}' ausente (nível ##)")
    for _, titulo in titulos:
        if titulo.lower() in TITULOS_DO_ENUNCIADO:
            erros.append(f"o README ainda traz o título do enunciado: '{titulo}'")
    if "Regra é regra" in texto:
        erros.append("o README ainda traz o título do enunciado: 'Regra é regra'")
    for achado in PADRAO_DADO_PESSOAL.finditer(texto):
        erros.append(f"possível dado pessoal ou caminho da máquina no README: '{achado.group(0)}'")
    if PADRAO_CHAVE.search(texto):
        erros.append("padrão de chave de API no README")

    # Variáveis do .env.example documentadas.
    exemplo = RAIZ / ".env.example"
    if exemplo.exists():
        for linha in exemplo.read_text(encoding="utf-8").splitlines():
            nome = linha.partition("=")[0].strip()
            if nome and f"`{nome}`" not in texto:
                erros.append(f"variável {nome} do .env.example não aparece no README")

    # Trechos de código.
    trechos = _trechos_do_readme(linhas)
    garantias_com_trecho: set[str] = set()
    inicio = next((i for i, l in enumerate(linhas) if l.strip() == "## Garantias"), None)
    if inicio is not None:
        fim = next((i for i in range(inicio + 1, len(linhas)) if linhas[i].startswith("## ")), len(linhas))
        for numero, _, _ in trechos:  # `numero` conta a partir de 1
            if not inicio < numero - 1 < fim:
                continue
            titulos_acima = [
                m.group(1)
                for m in (PADRAO_PASSO_GARANTIA.match(l) for l in linhas[inicio:numero])
                if m
            ]
            if titulos_acima:
                garantias_com_trecho.add(titulos_acima[-1])
    for garantia in GARANTIAS:
        if garantia not in garantias_com_trecho:
            erros.append(f"a garantia {garantia} não tem nenhum trecho '<!-- trecho: caminho -->'")

    cache: dict[str, list[str]] = {}
    for numero, arquivo, bloco in trechos:
        procuradas = _linhas_sem_vazias("\n".join(bloco))
        if not procuradas:
            erros.append(f"README linha {numero}: trecho de {arquivo} sem bloco de código")
            continue
        if any(linha in ("...", "…", "# ...", "# …") for linha in procuradas):
            erros.append(f"README linha {numero}: trecho de {arquivo} tem '...' no meio")
            continue
        destino = RAIZ / arquivo
        if not destino.is_file():
            erros.append(f"README linha {numero}: arquivo {arquivo} não existe")
            continue
        if arquivo not in cache:
            cache[arquivo] = _linhas_sem_vazias(destino.read_text(encoding="utf-8"))
        if not _aparece_em_sequencia(procuradas, cache[arquivo]):
            erros.append(
                f"README linha {numero}: o trecho abaixo não existe em {arquivo} "
                f"(linhas consecutivas e na mesma ordem):\n      "
                + "\n      ".join(procuradas[:4])
                + ("\n      ..." if len(procuradas) > 4 else "")
            )

    # Caminhos citados em crase.
    citados = sorted(set(PADRAO_CAMINHO_CITADO.findall(texto)))
    for citado in citados:
        if not (RAIZ / citado.rstrip("/")).exists():
            erros.append(f"caminho citado no README não existe: {citado}")

    return erros


# ----------------------------------------------------------------------- saída

ITENS = (
    ("1. google-adk fixado com == na série 2 (>= 2.2.0), igual no uv.lock", verificar_adk),
    (f"2. dados/ idêntico ao commit base {COMMIT_BASE}", verificar_dados),
    ("3. nenhum .env versionado, nenhuma chave de API versionada", verificar_segredos),
    ("4. agente principal com >= 2 especialistas e sem o regulamento nas instruções", verificar_agentes),
    ("5. nenhuma tool com parâmetro de apartamento", verificar_tools),
    ("6. README: seções, sem o enunciado, trechos e caminhos existentes", verificar_readme),
)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    falhou = False
    for descricao, verificacao in ITENS:
        try:
            erros = verificacao()
        except Exception as erro:  # a checagem não pode terminar sem dizer qual item quebrou
            erros = [f"não foi possível verificar: {type(erro).__name__}: {erro}"]
        if erros:
            falhou = True
            print(f"FALHA  {descricao}")
            for erro in erros:
                print(f"   - {erro}")
        else:
            print(f"OK     {descricao}")
    print()
    print("Repositório com falhas." if falhou else "Todos os itens OK.")
    return 1 if falhou else 0


if __name__ == "__main__":
    sys.exit(main())
