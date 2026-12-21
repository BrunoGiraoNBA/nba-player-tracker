import csv
import html
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARQUIVO_JOGADORES_CBS = ROOT / "jogadores_cbs.json"
ARQUIVO_DADOS_ATUAL = ROOT / "dados.csv"
ARQUIVO_SAIDA = ROOT / "dados.csv"
ARQUIVO_RELATORIO = ROOT / "relatorio_atualizacao.txt"

QUANTIDADE_JOGOS = 10
PAUSA_ENTRE_JOGADORES = 0.35
PAUSA_ENTRE_TENTATIVAS = 3
MAXIMO_TENTATIVAS = 3
TIMEOUT_HTTP = 45
URL_BASE = "https://www.cbssports.com"

COLUNAS_SAIDA = [
    "nome", "time", "data", "adversario", "minutos",
    "pts", "reb", "ast", "tpm", "stl", "blk",
]

HEADERS_HTTP = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;"
        "q=0.9,image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}

TIMES_CBS = {
    "ATL": {"sigla_cbs": "ATL", "slug": "atlanta-hawks", "nome": "Atlanta Hawks"},
    "BOS": {"sigla_cbs": "BOS", "slug": "boston-celtics", "nome": "Boston Celtics"},
    "BRK": {"sigla_cbs": "BKN", "slug": "brooklyn-nets", "nome": "Brooklyn Nets"},
    "CHI": {"sigla_cbs": "CHI", "slug": "chicago-bulls", "nome": "Chicago Bulls"},
    "CHO": {"sigla_cbs": "CHA", "slug": "charlotte-hornets", "nome": "Charlotte Hornets"},
    "CLE": {"sigla_cbs": "CLE", "slug": "cleveland-cavaliers", "nome": "Cleveland Cavaliers"},
    "DAL": {"sigla_cbs": "DAL", "slug": "dallas-mavericks", "nome": "Dallas Mavericks"},
    "DEN": {"sigla_cbs": "DEN", "slug": "denver-nuggets", "nome": "Denver Nuggets"},
    "DET": {"sigla_cbs": "DET", "slug": "detroit-pistons", "nome": "Detroit Pistons"},
    "GSW": {"sigla_cbs": "GS", "slug": "golden-state-warriors", "nome": "Golden State Warriors"},
    "HOU": {"sigla_cbs": "HOU", "slug": "houston-rockets", "nome": "Houston Rockets"},
    "IND": {"sigla_cbs": "IND", "slug": "indiana-pacers", "nome": "Indiana Pacers"},
    "LAC": {"sigla_cbs": "LAC", "slug": "los-angeles-clippers", "nome": "Los Angeles Clippers"},
    "LAL": {"sigla_cbs": "LAL", "slug": "los-angeles-lakers", "nome": "Los Angeles Lakers"},
    "MEM": {"sigla_cbs": "MEM", "slug": "memphis-grizzlies", "nome": "Memphis Grizzlies"},
    "MIA": {"sigla_cbs": "MIA", "slug": "miami-heat", "nome": "Miami Heat"},
    "MIL": {"sigla_cbs": "MIL", "slug": "milwaukee-bucks", "nome": "Milwaukee Bucks"},
    "MIN": {"sigla_cbs": "MIN", "slug": "minnesota-timberwolves", "nome": "Minnesota Timberwolves"},
    "NOP": {"sigla_cbs": "NO", "slug": "new-orleans-pelicans", "nome": "New Orleans Pelicans"},
    "NYK": {"sigla_cbs": "NY", "slug": "new-york-knicks", "nome": "New York Knicks"},
    "OKC": {"sigla_cbs": "OKC", "slug": "oklahoma-city-thunder", "nome": "Oklahoma City Thunder"},
    "ORL": {"sigla_cbs": "ORL", "slug": "orlando-magic", "nome": "Orlando Magic"},
    "PHI": {"sigla_cbs": "PHI", "slug": "philadelphia-76ers", "nome": "Philadelphia 76ers"},
    "PHO": {"sigla_cbs": "PHO", "slug": "phoenix-suns", "nome": "Phoenix Suns"},
    "POR": {"sigla_cbs": "POR", "slug": "portland-trail-blazers", "nome": "Portland Trail Blazers"},
    "SAC": {"sigla_cbs": "SAC", "slug": "sacramento-kings", "nome": "Sacramento Kings"},
    "SAS": {"sigla_cbs": "SA", "slug": "san-antonio-spurs", "nome": "San Antonio Spurs"},
    "TOR": {"sigla_cbs": "TOR", "slug": "toronto-raptors", "nome": "Toronto Raptors"},
    "UTA": {"sigla_cbs": "UTA", "slug": "utah-jazz", "nome": "Utah Jazz"},
    "WAS": {"sigla_cbs": "WAS", "slug": "washington-wizards", "nome": "Washington Wizards"},
}

NOMES_ADVERSARIOS = {
    "ATL": "Atlanta", "BOS": "Boston", "BKN": "Brooklyn", "BRK": "Brooklyn",
    "CHA": "Charlotte", "CHO": "Charlotte", "CHI": "Chicago", "CLE": "Cleveland",
    "DAL": "Dallas", "DEN": "Denver", "DET": "Detroit", "GS": "Golden State",
    "GSW": "Golden State", "HOU": "Houston", "IND": "Indiana", "LAC": "LA Clippers",
    "LAL": "LA Lakers", "MEM": "Memphis", "MIA": "Miami", "MIL": "Milwaukee",
    "MIN": "Minnesota", "NO": "New Orleans", "NOP": "New Orleans", "NY": "New York",
    "NYK": "New York", "OKC": "Oklahoma City", "ORL": "Orlando", "PHI": "Philadelphia",
    "PHO": "Phoenix", "PHX": "Phoenix", "POR": "Portland", "SA": "San Antonio",
    "SAS": "San Antonio", "SAC": "Sacramento", "TOR": "Toronto", "UTA": "Utah",
    "UTAH": "Utah", "WAS": "Washington",
}

# Excecoes confirmadas em que o slug do CBS nao e derivado diretamente do nome cadastrado.
SLUGS_CBS_FIXOS = {
    "Moritz Wagner": "moe-wagner",
    "Jabari Smith Jr.": "jabari-smith",
    "Lu Dort": "luguentz-dort",
    "Herb Jones": "herbert-jones",
    "Shai Gilgeous-Alexander": "shai-gilgeous-alexander",
}


class LeitorTabelasHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tabelas = []
        self.tabela_atual = None
        self.linha_atual = None
        self.celula_atual = None
        self.dentro_tabela = False
        self.dentro_linha = False
        self.dentro_celula = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "table":
            self.dentro_tabela = True
            self.tabela_atual = []
        elif tag == "tr" and self.dentro_tabela:
            self.dentro_linha = True
            self.linha_atual = []
        elif tag in ("th", "td") and self.dentro_tabela and self.dentro_linha:
            self.dentro_celula = True
            self.celula_atual = []
        elif tag == "br" and self.dentro_celula:
            self.celula_atual.append(" ")

    def handle_data(self, data):
        if self.dentro_celula and self.celula_atual is not None:
            self.celula_atual.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ("th", "td") and self.dentro_celula:
            texto = html.unescape(" ".join(self.celula_atual))
            texto = re.sub(r"\s+", " ", texto).strip()
            if self.linha_atual is not None:
                self.linha_atual.append(texto)
            self.celula_atual = None
            self.dentro_celula = False
        elif tag == "tr" and self.dentro_linha:
            if self.linha_atual:
                self.tabela_atual.append(self.linha_atual)
            self.linha_atual = None
            self.dentro_linha = False
        elif tag == "table" and self.dentro_tabela:
            if self.tabela_atual:
                self.tabelas.append(self.tabela_atual)
            self.tabela_atual = None
            self.dentro_tabela = False


def remover_acentos(texto):
    normalizado = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in normalizado if not unicodedata.combining(c))


def criar_slug_jogador(nome):
    texto = remover_acentos(nome).lower().replace("'", "").replace(".", "").replace("’", "")
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    return re.sub(r"-+", "-", texto).strip("-")


def normalizar_nome_para_comparacao(nome):
    return re.sub(r"[^a-z0-9]+", "", remover_acentos(nome).lower())


def normalizar_sigla_time(sigla):
    sigla = str(sigla).strip().upper()
    conversoes = {
        "BKN": "BRK", "CHA": "CHO", "NO": "NOP", "NY": "NYK",
        "PHX": "PHO", "SA": "SAS", "UTAH": "UTA", "GS": "GSW",
    }
    return conversoes.get(sigla, sigla)


def normalizar_cabecalho(texto):
    texto = remover_acentos(html.unescape(str(texto))).lower()
    texto = re.sub(r"\s+", "", texto)
    texto = re.sub(r"[^a-z0-9%]", "", texto)
    substituicoes = {
        "date": "date", "opponent": "opp", "opp": "opp", "result": "result",
        "min": "min", "minutes": "min", "minminutes": "min", "minmin": "min", "minutesmin": "min",
        "pts": "pts", "points": "pts", "ptspoints": "pts", "ptspts": "pts", "pointstotalpts": "pts",
        "reb": "reb", "rebounds": "reb", "rebtotalrebounds": "reb", "rebreb": "reb", "reboundstotalreb": "reb",
        "ast": "ast", "assists": "ast", "asttotalassists": "ast", "asttotalast": "ast", "assistsast": "ast",
        "stl": "stl", "steals": "stl", "stltotalsteals": "stl", "stltotalstl": "stl", "stealsstl": "stl",
        "blk": "blk", "blocks": "blk", "blktotalblocks": "blk", "blktotalblk": "blk", "blocksblk": "blk",
        "3fgm": "3fgm", "3pm": "3fgm", "3ptm": "3fgm", "3fgm3fgm": "3fgm",
        "3fgmthreepointfieldgoalsmade": "3fgm", "threepointfieldgoalsmade": "3fgm",
        "threepointersmade": "3fgm",
    }
    return substituicoes.get(texto, texto)


def valor_celula(linha, indice):
    if indice is None or indice < 0 or indice >= len(linha):
        return ""
    return str(linha[indice]).strip()


def localizar_coluna(cabecalhos, candidatos):
    candidatos_normalizados = {normalizar_cabecalho(c) for c in candidatos}
    for indice, cabecalho in enumerate(cabecalhos):
        if normalizar_cabecalho(cabecalho) in candidatos_normalizados:
            return indice
    return None


def numero_inteiro(valor):
    texto = str(valor).strip()
    if not texto or texto.upper() in {"-", "--", "N/A", "DNP", "INACTIVE"}:
        return 0
    busca = re.search(r"-?\d+(?:\.\d+)?", texto)
    return int(float(busca.group())) if busca else 0


def interpretar_data(texto):
    texto = re.sub(r"\s+", " ", str(texto).strip().replace(".", ""))
    for formato in ("%b %d, %Y", "%B %d, %Y", "%m/%d/%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            pass
    hoje = date.today()
    for formato in ("%b %d", "%B %d", "%m/%d"):
        try:
            candidato = datetime.strptime(texto, formato).date().replace(year=hoje.year)
            if candidato > hoje:
                candidato = candidato.replace(year=hoje.year - 1)
            return candidato
        except ValueError:
            pass
    return None


def formatar_data_br(data_jogo):
    return data_jogo.strftime("%d/%m/%Y")


def limpar_adversario(texto):
    texto = re.sub(r"\s+", " ", html.unescape(str(texto))).strip()
    texto = re.sub(r"^(vs\.?|at|@)\s*", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\s+(W|L)\s+.*$", "", texto, flags=re.IGNORECASE).strip()
    sigla = re.sub(r"[^A-Z]", "", remover_acentos(texto).upper())
    if sigla in NOMES_ADVERSARIOS:
        return NOMES_ADVERSARIOS[sigla]
    for dados_time in TIMES_CBS.values():
        if normalizar_nome_para_comparacao(texto) == normalizar_nome_para_comparacao(dados_time["nome"]):
            return NOMES_ADVERSARIOS.get(dados_time["sigla_cbs"], texto)
    return texto


def baixar_pagina(url, descricao, aceitar_404=False, maximo_tentativas=None):
    tentativas = maximo_tentativas or MAXIMO_TENTATIVAS
    ultimo_erro = None
    for tentativa in range(1, tentativas + 1):
        try:
            print(f"    {descricao} (tentativa {tentativa}/{tentativas})")
            req = urllib.request.Request(url, headers=HEADERS_HTTP)
            with urllib.request.urlopen(req, timeout=TIMEOUT_HTTP) as resposta:
                conteudo = resposta.read().decode("utf-8", errors="ignore")
                url_final = resposta.geturl()
                status = resposta.status
            if status != 200:
                raise RuntimeError(f"HTTP inesperado: {status}")
            if len(conteudo) < 10000:
                raise RuntimeError(f"Pagina recebida com conteudo insuficiente ({len(conteudo)} caracteres).")
            return conteudo, url_final
        except urllib.error.HTTPError as erro:
            ultimo_erro = erro
            print(f"    Falha HTTP {erro.code}: {erro.reason}")
            if aceitar_404 and erro.code == 404 and tentativa == tentativas:
                return None, None
        except (urllib.error.URLError, TimeoutError, RuntimeError) as erro:
            ultimo_erro = erro
            print(f"    Falha: {erro}")
        if tentativa < tentativas:
            espera = PAUSA_ENTRE_TENTATIVAS * tentativa
            print(f"    Aguardando {espera} segundos antes de tentar novamente.")
            time.sleep(espera)
    raise RuntimeError(f"Nao foi possivel baixar {url}: {ultimo_erro}")


def extrair_tabelas(conteudo):
    leitor = LeitorTabelasHTML()
    leitor.feed(conteudo)
    leitor.close()
    return leitor.tabelas


def encontrar_melhor_tabela(tabelas, cabecalhos_desejados):
    melhor = {"tabela": None, "numero": None, "linha_cabecalho": None, "pontuacao": -1, "cabecalhos": []}
    desejos = {normalizar_cabecalho(x) for x in cabecalhos_desejados}
    for numero, tabela in enumerate(tabelas, start=1):
        for indice, linha in enumerate(tabela):
            encontrados = {normalizar_cabecalho(c) for c in linha if str(c).strip()}
            pontuacao = len(encontrados.intersection(desejos))
            if pontuacao > melhor["pontuacao"]:
                melhor = {
                    "tabela": tabela,
                    "numero": numero,
                    "linha_cabecalho": indice,
                    "pontuacao": pontuacao,
                    "cabecalhos": linha,
                }
    return melhor


def carregar_jogadores_cbs():
    with ARQUIVO_JOGADORES_CBS.open("r", encoding="utf-8") as arquivo:
        jogadores = json.load(arquivo)
    if not isinstance(jogadores, dict):
        raise ValueError("jogadores_cbs.json precisa ser um objeto JSON.")
    return {str(n).strip(): str(i).strip() for n, i in jogadores.items() if str(n).strip() and str(i).strip()}


def detectar_separador_csv(caminho):
    with caminho.open("r", encoding="utf-8-sig", newline="") as arquivo:
        primeira = arquivo.readline()
    return ";" if primeira.count(";") >= primeira.count(",") else ","


def carregar_dados_anteriores():
    separador = detectar_separador_csv(ARQUIVO_DADOS_ATUAL)
    por_jogador = {}
    with ARQUIVO_DADOS_ATUAL.open("r", encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=separador)
        campos = {str(c).strip().lower(): c for c in (leitor.fieldnames or [])}
        faltantes = [c for c in COLUNAS_SAIDA if c not in campos]
        if faltantes:
            raise ValueError("dados.csv possui colunas ausentes: " + ", ".join(faltantes))
        for original in leitor:
            linha = {campo: str(original.get(campos[campo], "")).strip() for campo in COLUNAS_SAIDA}
            nome = linha["nome"]
            if not nome:
                continue
            linha["time"] = normalizar_sigla_time(linha["time"])
            for campo in ("minutos", "pts", "reb", "ast", "tpm", "stl", "blk"):
                linha[campo] = numero_inteiro(linha[campo])
            if interpretar_data(linha["data"]) is not None:
                por_jogador.setdefault(nome, []).append(linha)
    for nome, linhas in por_jogador.items():
        linhas.sort(key=lambda x: interpretar_data(x["data"]), reverse=True)
        por_jogador[nome] = linhas[:QUANTIDADE_JOGOS]
    return por_jogador


def carregar_times_dos_jogadores(dados_anteriores):
    exatos = {}
    normalizados = {}
    for nome, linhas in dados_anteriores.items():
        if not linhas:
            continue
        sigla = normalizar_sigla_time(linhas[0].get("time", ""))
        if nome and sigla:
            exatos[nome] = sigla
            normalizados[normalizar_nome_para_comparacao(nome)] = sigla
    return exatos, normalizados


def localizar_time_do_jogador(nome, exatos, normalizados):
    return exatos.get(nome) or normalizados.get(normalizar_nome_para_comparacao(nome))


def extrair_time_do_perfil_cbs(conteudo, nome):
    titulo_match = re.search(r"<title[^>]*>(.*?)</title>", conteudo, flags=re.IGNORECASE | re.DOTALL)
    titulo = html.unescape(titulo_match.group(1)) if titulo_match else ""
    titulo = re.sub(r"\s+", " ", titulo).strip()
    titulo_normalizado = normalizar_nome_para_comparacao(titulo)
    for sigla, dados_time in TIMES_CBS.items():
        if normalizar_nome_para_comparacao(dados_time["nome"]) in titulo_normalizado:
            return sigla
    raise RuntimeError(f"Nao foi possivel identificar o time de {nome}. Titulo CBS: {titulo or 'sem titulo'}")


def descobrir_time_do_jogador_cbs(nome, cbs_id, slug_conhecido=None):
    slug = slug_conhecido or SLUGS_CBS_FIXOS.get(nome) or criar_slug_jogador(nome)
    urls = [
        f"{URL_BASE}/nba/players/{cbs_id}/{slug}/",
        f"{URL_BASE}/nba/players/{cbs_id}/",
    ]
    ultimo_erro = None
    for url in urls:
        try:
            conteudo, url_final = baixar_pagina(url, "Baixando perfil para identificar time")
            sigla = normalizar_sigla_time(extrair_time_do_perfil_cbs(conteudo, nome))
            if sigla not in TIMES_CBS:
                raise RuntimeError(f"Time identificado sem configuracao: {sigla}")
            print(f"    Time identificado: {sigla} | {TIMES_CBS[sigla]['nome']} | {url_final}")
            return sigla
        except Exception as erro:
            ultimo_erro = erro
    raise RuntimeError(f"Nao foi possivel identificar o time de {nome}: {ultimo_erro}")


def montar_url_schedule(sigla):
    dados = TIMES_CBS[normalizar_sigla_time(sigla)]
    return f"{URL_BASE}/nba/teams/{dados['sigla_cbs'].lower()}/{dados['slug']}/schedule/"


def extrair_schedule(conteudo):
    tabelas = extrair_tabelas(conteudo)
    resultado = encontrar_melhor_tabela(tabelas, {"date", "opp", "result"})
    tabela, indice = resultado["tabela"], resultado["linha_cabecalho"]
    if tabela is None or indice is None or resultado["pontuacao"] < 3:
        raise RuntimeError(
            "Tabela do calendario sem date/opp/result completos. "
            f"Tabelas encontradas: {len(tabelas)}. Colunas reconhecidas: {resultado['pontuacao']}."
        )
    cabecalhos = tabela[indice]
    idx_data = localizar_coluna(cabecalhos, {"date"})
    idx_opp = localizar_coluna(cabecalhos, {"opp"})
    idx_result = localizar_coluna(cabecalhos, {"result"})
    jogos, datas = [], set()
    for linha in tabela[indice + 1:]:
        resultado_texto = valor_celula(linha, idx_result)
        if not re.match(r"^\s*[WL]\b", resultado_texto, flags=re.IGNORECASE):
            continue
        data_jogo = interpretar_data(valor_celula(linha, idx_data))
        if data_jogo is None or data_jogo in datas:
            continue
        adversario = limpar_adversario(valor_celula(linha, idx_opp))
        if adversario:
            jogos.append({"data": data_jogo, "adversario": adversario, "resultado": resultado_texto})
            datas.add(data_jogo)
    jogos.sort(key=lambda x: x["data"], reverse=True)
    return jogos[:QUANTIDADE_JOGOS]


def baixar_schedule_com_validacao(sigla):
    url = montar_url_schedule(sigla)
    ultimo_erro = None
    for tentativa in range(1, MAXIMO_TENTATIVAS + 1):
        try:
            print(f"    Baixando calendario (tentativa {tentativa}/{MAXIMO_TENTATIVAS})")
            req = urllib.request.Request(url, headers=HEADERS_HTTP)
            with urllib.request.urlopen(req, timeout=TIMEOUT_HTTP) as resposta:
                conteudo = resposta.read().decode("utf-8", errors="ignore")
            if len(conteudo) < 10000:
                raise RuntimeError("Pagina recebida com conteudo insuficiente.")
            jogos = extrair_schedule(conteudo)
            if len(jogos) != QUANTIDADE_JOGOS:
                raise RuntimeError(f"Foram encontrados {len(jogos)} jogos; esperado {QUANTIDADE_JOGOS}.")
            return jogos
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, RuntimeError) as erro:
            ultimo_erro = erro
            print(f"    Falha: {erro}")
        if tentativa < MAXIMO_TENTATIVAS:
            espera = PAUSA_ENTRE_TENTATIVAS * tentativa
            print(f"    Aguardando {espera} segundos antes de tentar novamente.")
            time.sleep(espera)
    raise RuntimeError(f"Nao foi possivel carregar o calendario de {sigla}: {ultimo_erro}")


def carregar_schedules(times_necessarios):
    schedules, erros = {}, []
    for indice, sigla in enumerate(sorted(times_necessarios), start=1):
        print(f"\n[TIME {indice}/{len(times_necessarios)}] {sigla}")
        try:
            jogos = baixar_schedule_com_validacao(sigla)
            schedules[sigla] = jogos
            print(f"    OK: {len(jogos)} jogos concluidos.")
        except Exception as erro:
            mensagem = f"Falha no calendario de {sigla}: {erro}"
            print(f"    ERRO: {mensagem}")
            erros.append(mensagem)
    return schedules, erros


def extrair_slug_canonico(url_final, cbs_id):
    caminho = urllib.parse.urlparse(url_final).path.rstrip("/")
    partes = [p for p in caminho.split("/") if p]
    try:
        posicao = partes.index("players")
        id_url = partes[posicao + 1]
        slug = partes[posicao + 2]
    except (ValueError, IndexError) as erro:
        raise RuntimeError(f"Nao foi possivel extrair slug canonico de {url_final}") from erro
    if str(id_url) != str(cbs_id):
        raise RuntimeError(f"CBS redirecionou ID {cbs_id} para ID {id_url}.")
    return slug


def localizar_tabela_game_log(conteudo):
    tabelas = extrair_tabelas(conteudo)
    resultado = encontrar_melhor_tabela(
        tabelas, {"date", "opp", "result", "min", "pts", "reb", "ast", "stl", "blk", "3fgm"}
    )
    tabela, indice = resultado["tabela"], resultado["linha_cabecalho"]
    if tabela is None or indice is None or resultado["pontuacao"] < 9:
        cabecalhos = " | ".join(str(x) for x in resultado.get("cabecalhos", [])) or "nenhum"
        raise RuntimeError(
            "Tabela do game log invalida. "
            f"Tabelas HTML encontradas: {len(tabelas)}. "
            f"Colunas reconhecidas: {resultado['pontuacao']}. "
            f"Melhores cabecalhos: {cabecalhos}."
        )
    return tabela, indice


def extrair_game_log(conteudo):
    tabela, indice = localizar_tabela_game_log(conteudo)
    cabecalhos = tabela[indice]
    indices = {
        "data": localizar_coluna(cabecalhos, {"date"}),
        "adversario": localizar_coluna(cabecalhos, {"opp"}),
        "minutos": localizar_coluna(cabecalhos, {"min"}),
        "pts": localizar_coluna(cabecalhos, {"pts"}),
        "reb": localizar_coluna(cabecalhos, {"reb"}),
        "ast": localizar_coluna(cabecalhos, {"ast"}),
        "stl": localizar_coluna(cabecalhos, {"stl"}),
        "blk": localizar_coluna(cabecalhos, {"blk"}),
        "tpm": localizar_coluna(cabecalhos, {"3fgm"}),
    }
    faltantes = [k for k, v in indices.items() if v is None]
    if faltantes:
        raise RuntimeError("Colunas ausentes no game log: " + ", ".join(faltantes))
    jogos = {}
    for linha in tabela[indice + 1:]:
        data_jogo = interpretar_data(valor_celula(linha, indices["data"]))
        if data_jogo is None:
            continue
        estatisticas = {
            "data": data_jogo,
            "adversario": limpar_adversario(valor_celula(linha, indices["adversario"])),
            "minutos": numero_inteiro(valor_celula(linha, indices["minutos"])),
            "pts": numero_inteiro(valor_celula(linha, indices["pts"])),
            "reb": numero_inteiro(valor_celula(linha, indices["reb"])),
            "ast": numero_inteiro(valor_celula(linha, indices["ast"])),
            "tpm": numero_inteiro(valor_celula(linha, indices["tpm"])),
            "stl": numero_inteiro(valor_celula(linha, indices["stl"])),
            "blk": numero_inteiro(valor_celula(linha, indices["blk"])),
        }
        anterior = jogos.get(data_jogo)
        if anterior is None or estatisticas["minutos"] >= anterior["minutos"]:
            jogos[data_jogo] = estatisticas
    if not jogos:
        raise RuntimeError("A tabela do game log foi encontrada, mas nenhuma data valida foi extraida.")
    return jogos


def tentar_baixar_game_log_validado(url, descricao):
    ultimo_erro = None
    for tentativa in range(1, MAXIMO_TENTATIVAS + 1):
        try:
            print(f"    {descricao} (tentativa {tentativa}/{MAXIMO_TENTATIVAS})")
            req = urllib.request.Request(url, headers=HEADERS_HTTP)
            with urllib.request.urlopen(req, timeout=TIMEOUT_HTTP) as resposta:
                conteudo = resposta.read().decode("utf-8", errors="ignore")
                url_final = resposta.geturl()
            if len(conteudo) < 10000:
                raise RuntimeError("Pagina recebida com conteudo insuficiente.")
            extrair_game_log(conteudo)
            return conteudo, url_final
        except urllib.error.HTTPError as erro:
            ultimo_erro = erro
            print(f"    Falha HTTP {erro.code}: {erro.reason}")
        except (urllib.error.URLError, TimeoutError, RuntimeError) as erro:
            ultimo_erro = erro
            print(f"    Falha: {erro}")
        if tentativa < MAXIMO_TENTATIVAS:
            espera = PAUSA_ENTRE_TENTATIVAS * tentativa
            print(f"    Aguardando {espera} segundos antes de tentar novamente.")
            time.sleep(espera)
    raise RuntimeError(str(ultimo_erro))


def descobrir_slug_canonico(nome, cbs_id):
    slug_inicial = SLUGS_CBS_FIXOS.get(nome) or criar_slug_jogador(nome)
    urls_perfil = [
        f"{URL_BASE}/nba/players/{cbs_id}/{slug_inicial}/",
        f"{URL_BASE}/nba/players/{cbs_id}/",
    ]
    ultimo_erro = None
    for url in urls_perfil:
        try:
            _, url_final = baixar_pagina(url, "Descobrindo slug canonico")
            return extrair_slug_canonico(url_final, cbs_id)
        except Exception as erro:
            ultimo_erro = erro
    raise RuntimeError(f"Nao foi possivel descobrir slug canonico: {ultimo_erro}")


def baixar_game_log(nome, cbs_id):
    slug_inicial = SLUGS_CBS_FIXOS.get(nome) or criar_slug_jogador(nome)
    slugs = [slug_inicial]
    erros = []

    # Primeiro usa o slug conhecido/derivado.
    url = f"{URL_BASE}/nba/players/{cbs_id}/{slug_inicial}/game-log/"
    try:
        conteudo, url_final = tentar_baixar_game_log_validado(url, "Baixando game log")
        if urllib.parse.urlparse(url_final).path.rstrip("/").endswith("/game-log"):
            return conteudo
    except Exception as erro:
        erros.append(f"slug '{slug_inicial}': {erro}")

    # Depois tenta descobrir um slug diferente pelo perfil completo.
    try:
        slug_canonico = descobrir_slug_canonico(nome, cbs_id)
        if slug_canonico not in slugs:
            slugs.append(slug_canonico)
            print(f"    Slug canonico: {slug_canonico}")
            url = f"{URL_BASE}/nba/players/{cbs_id}/{slug_canonico}/game-log/"
            conteudo, url_final = tentar_baixar_game_log_validado(url, "Baixando game log canonico")
            if urllib.parse.urlparse(url_final).path.rstrip("/").endswith("/game-log"):
                return conteudo
    except Exception as erro:
        erros.append(f"slug canonico: {erro}")

    raise RuntimeError("Nao foi possivel obter um game log valido. " + " || ".join(erros))


def cruzar_jogador_com_schedule(nome, sigla_time, schedule, game_log):
    linhas = []
    for jogo_time in schedule:
        estatisticas = game_log.get(jogo_time["data"])
        linha = {
            "nome": nome,
            "time": sigla_time,
            "data": formatar_data_br(jogo_time["data"]),
            "adversario": jogo_time["adversario"],
            "minutos": 0,
            "pts": 0,
            "reb": 0,
            "ast": 0,
            "tpm": 0,
            "stl": 0,
            "blk": 0,
        }
        if estatisticas is not None:
            for campo in ("minutos", "pts", "reb", "ast", "tpm", "stl", "blk"):
                linha[campo] = estatisticas[campo]
        linhas.append(linha)
    return linhas


def cruzar_com_historico_de_transferencia(nome, sigla_time, schedule, game_log, dados_anteriores):
    """Preserva jogos do time antigo e inclui apenas jogos posteriores a ultima data.

    Mantem o campo time historico por jogo; nao atribui retroativamente
    partidas do time novo ao jogador antes de sua transferencia.
    """
    anteriores = dados_anteriores.get(nome, [])
    equipes = {normalizar_sigla_time(l["time"]) for l in anteriores if l.get("time")}
    if not equipes or equipes == {sigla_time}:
        return cruzar_jogador_com_schedule(nome, sigla_time, schedule, game_log)

    por_data = {interpretar_data(l["data"]): dict(l) for l in anteriores}
    por_data.pop(None, None)
    ultima_data = max(por_data) if por_data else date.min
    for jogo in schedule:
        dia = jogo["data"]
        if dia <= ultima_data:
            continue
        linha = {
            "nome": nome, "time": sigla_time, "data": formatar_data_br(dia),
            "adversario": jogo["adversario"], "minutos": 0,
            "pts": 0, "reb": 0, "ast": 0, "tpm": 0, "stl": 0, "blk": 0,
        }
        por_data[dia] = linha
    for dia, linha in por_data.items():
        estatisticas = game_log.get(dia)
        if estatisticas:
            for campo in ("minutos", "pts", "reb", "ast", "tpm", "stl", "blk"):
                linha[campo] = estatisticas[campo]
    return [por_data[d] for d in sorted(por_data, reverse=True)[:QUANTIDADE_JOGOS]]


def obter_fallback_anterior(nome, sigla_time, dados_anteriores):
    linhas = dados_anteriores.get(nome, [])
    if len(linhas) != QUANTIDADE_JOGOS:
        raise RuntimeError(
            f"dados.csv anterior possui {len(linhas)} linhas de {nome}; esperado {QUANTIDADE_JOGOS}."
        )
    resultado = []
    for original in linhas:
        linha = {campo: original[campo] for campo in COLUNAS_SAIDA}
        linha["nome"] = nome
        # Preserva o time anterior se existir; usa o time identificado apenas se estiver vazio.
        linha["time"] = normalizar_sigla_time(linha.get("time") or sigla_time)
        resultado.append(linha)
    return resultado


def gravar_csv_atomico(linhas):
    temporario = ARQUIVO_SAIDA.with_suffix(".csv.tmp")
    with temporario.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS_SAIDA, delimiter=";", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(linhas)
    temporario.replace(ARQUIVO_SAIDA)


def gravar_relatorio(qtd_json, processados, linhas, zeros, erros, avisos, fallbacks):
    esperado = qtd_json * QUANTIDADE_JOGOS
    ok = processados == qtd_json and linhas == esperado and not erros
    conteudo = [
        "NBA PLAYER TRACKER",
        "RELATORIO DE ATUALIZACAO",
        "=" * 70,
        "",
        f"Data da execucao: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}",
        "",
        f"Jogadores em jogadores_cbs.json: {qtd_json}",
        f"Jogadores incluidos no resultado: {processados}",
        f"Jogadores mantidos pelo fallback: {fallbacks}",
        f"Linhas geradas: {linhas}",
        f"Linhas esperadas: {esperado}",
        f"Linhas com MIN = 0: {zeros}",
        f"Erros encontrados: {len(erros)}",
        f"Avisos encontrados: {len(avisos)}",
        "",
        f"VALIDACAO {esperado} LINHAS: " + ("OK" if ok else "FALHOU"),
        "",
        "IMPORTANTE:",
        "Quando o CBS falha temporariamente para um jogador, as 10 linhas anteriores desse jogador sao preservadas.",
        "dados.csv somente e atualizado apos validacao estrutural completa.",
        "",
        "=" * 70,
        "ERROS",
        "=" * 70,
    ]
    conteudo.extend(erros or ["Nenhum erro encontrado."])
    conteudo.extend(["", "=" * 70, "AVISOS", "=" * 70])
    conteudo.extend(avisos or ["Nenhum aviso encontrado."])
    ARQUIVO_RELATORIO.write_text("\n".join(conteudo), encoding="utf-8")


def validar_resultado(linhas, jogadores):
    erros = []
    esperado = len(jogadores) * QUANTIDADE_JOGOS
    if len(linhas) != esperado:
        erros.append(f"Quantidade total incorreta: {len(linhas)}; esperado {esperado}.")
    contagem = {}
    registros = set()
    for linha in linhas:
        nome = linha["nome"]
        contagem[nome] = contagem.get(nome, 0) + 1
        chave = (nome, linha["data"])
        if chave in registros:
            erros.append(f"Registro duplicado: {nome} | {linha['data']}.")
        registros.add(chave)
    for nome in jogadores:
        quantidade = contagem.get(nome, 0)
        if quantidade != QUANTIDADE_JOGOS:
            erros.append(f"{nome}: {quantidade} linhas; esperado {QUANTIDADE_JOGOS}.")
    nomes_inesperados = sorted(set(contagem) - set(jogadores))
    for nome in nomes_inesperados:
        erros.append(f"Jogador inesperado no resultado: {nome}.")
    return erros


def ordenar_linhas(linhas):
    grupos = {}
    for linha in linhas:
        grupos.setdefault(linha["nome"], []).append(linha)
    resultado = []
    for nome in sorted(grupos, key=lambda x: remover_acentos(x).lower()):
        grupos[nome].sort(key=lambda x: interpretar_data(x["data"]) or date.min, reverse=True)
        resultado.extend(grupos[nome])
    return resultado


def main():
    print("\n" + "=" * 70)
    print("NBA PLAYER TRACKER")
    print("ATUALIZACAO COMPLETA DOS JOGADORES")
    print("=" * 70)

    jogadores_cbs = carregar_jogadores_cbs()
    dados_anteriores = carregar_dados_anteriores()
    total = len(jogadores_cbs)
    esperado = total * QUANTIDADE_JOGOS
    print(f"\nJogadores encontrados em jogadores_cbs.json: {total}")
    print(f"Quantidade esperada de linhas: {esperado}")

    times_exatos, times_normalizados = carregar_times_dos_jogadores(dados_anteriores)
    preparados, erros, avisos, descobertos = [], [], [], {}

    print("\n" + "=" * 70 + "\nETAPA 0 - IDENTIFICACAO DOS TIMES\n" + "=" * 70)
    # TRANSFERENCIAS_AUTOMATICAS_V1
    for indice, (nome, cbs_id) in enumerate(jogadores_cbs.items(), start=1):
        print(f"\n[IDENTIFICACAO {indice}/{total}] {nome}")
        anterior = localizar_time_do_jogador(nome, times_exatos, times_normalizados)
        anterior = normalizar_sigla_time(anterior) if anterior else None
        try:
            sigla = descobrir_time_do_jogador_cbs(nome, cbs_id)
            descobertos[nome] = sigla
            if anterior and anterior != sigla:
                aviso = f"TRANSFERENCIA DETECTADA: {nome}: {anterior} -> {sigla}"
                avisos.append(aviso)
                print(f" {aviso}")
        except Exception as erro:
            if anterior in TIMES_CBS:
                sigla = anterior
                aviso = f"{nome}: consulta ao CBS falhou ({erro}); mantendo time anterior {anterior}."
                avisos.append(aviso)
                print(f" AVISO: {aviso}")
            else:
                mensagem = f"{nome}: nao foi possivel identificar o time: {erro}"
                print(f" ERRO: {mensagem}")
                erros.append(mensagem)
                continue
        if sigla not in TIMES_CBS:
            mensagem = f"{nome}: time sem configuracao CBS: {sigla}."
            print(f"    ERRO: {mensagem}")
            erros.append(mensagem)
            continue
        preparados.append({"nome": nome, "cbs_id": cbs_id, "time": sigla})

    times_necessarios = {j["time"] for j in preparados}
    print("\n" + "=" * 70 + "\nRESULTADO DA IDENTIFICACAO\n" + "=" * 70)
    print(f"Jogadores no JSON: {total}")
    print(f"Jogadores com time identificado: {len(preparados)}")
    print(f"Jogadores identificados diretamente no CBS: {len(descobertos)}")
    print(f"Times diferentes encontrados: {len(times_necessarios)}")

    print("\n" + "=" * 70 + "\nETAPA 1 - CALENDARIOS DOS TIMES\n" + "=" * 70)
    schedules, erros_schedules = carregar_schedules(times_necessarios)
    erros.extend(erros_schedules)
    times_faltantes = sorted(times_necessarios - set(schedules))
    if times_faltantes:
        mensagem = "Atualizacao interrompida porque faltaram calendarios: " + ", ".join(times_faltantes)
        erros.append(mensagem)
        gravar_relatorio(total, 0, 0, 0, erros, avisos, 0)
        raise RuntimeError(mensagem)

    print("\n" + "=" * 70 + "\nETAPA 2 - GAME LOGS DOS JOGADORES\n" + "=" * 70)
    linhas_finais = []
    processados = 0
    fallbacks = 0

    for indice, jogador in enumerate(preparados, start=1):
        nome, cbs_id, sigla = jogador["nome"], jogador["cbs_id"], jogador["time"]
        print(f"\n[JOGADOR {indice}/{len(preparados)}] {nome} | {sigla}")
        try:
            conteudo = baixar_game_log(nome, cbs_id)
            game_log = extrair_game_log(conteudo)
            linhas = cruzar_com_historico_de_transferencia(
                nome, sigla, schedules[sigla], game_log, dados_anteriores
            )
            if len(linhas) != QUANTIDADE_JOGOS:
                raise RuntimeError(f"Foram geradas {len(linhas)} linhas; esperado {QUANTIDADE_JOGOS}.")
            zeros_jogador = sum(1 for linha in linhas if linha["minutos"] == 0)
            print(f"    OK: {len(linhas)} linhas | jogos no game log: {len(game_log)} | MIN=0: {zeros_jogador}")
        except Exception as erro_cbs:
            try:
                linhas = obter_fallback_anterior(nome, sigla, dados_anteriores)
                fallbacks += 1
                aviso = (
                    f"{nome}: CBS indisponivel nesta execucao ({erro_cbs}). "
                    f"Foram mantidas as {QUANTIDADE_JOGOS} linhas anteriores do dados.csv."
                )
                avisos.append(aviso)
                print(f"    AVISO: {aviso}")
            except Exception as erro_fallback:
                mensagem = f"{nome}: falha no CBS ({erro_cbs}) e fallback indisponivel ({erro_fallback})."
                erros.append(mensagem)
                print(f"    ERRO: {mensagem}")
                time.sleep(PAUSA_ENTRE_JOGADORES)
                continue
        linhas_finais.extend(linhas)
        processados += 1
        time.sleep(PAUSA_ENTRE_JOGADORES)

    linhas_ordenadas = ordenar_linhas(linhas_finais)
    erros.extend(validar_resultado(linhas_ordenadas, jogadores_cbs))
    zeros = sum(1 for linha in linhas_ordenadas if linha["minutos"] == 0)
    gravar_relatorio(total, processados, len(linhas_ordenadas), zeros, erros, avisos, fallbacks)

    print("\n" + "=" * 70 + "\nRESULTADO FINAL\n" + "=" * 70)
    print(f"Jogadores no JSON: {total}")
    print(f"Jogadores incluidos no resultado: {processados}")
    print(f"Jogadores mantidos pelo fallback: {fallbacks}")
    print(f"Linhas geradas: {len(linhas_ordenadas)}")
    print(f"Linhas esperadas: {esperado}")
    print(f"Linhas com MIN = 0: {zeros}")
    print(f"Erros registrados: {len(erros)}")
    print(f"Avisos registrados: {len(avisos)}")
    print(f"\nRelatorio gerado: {ARQUIVO_RELATORIO.name}")

    sucesso = (
        len(preparados) == total
        and processados == total
        and len(linhas_ordenadas) == esperado
        and not erros
    )
    if not sucesso:
        print("\n" + "=" * 70)
        print("ATENCAO: A VALIDACAO NAO FOI CONCLUIDA.")
        print("Consulte relatorio_atualizacao.txt.")
        print("=" * 70)
        raise RuntimeError("A atualizacao terminou com quantidade incompleta de jogadores ou linhas.")

    gravar_csv_atomico(linhas_ordenadas)
    print(f"Arquivo atualizado: {ARQUIVO_SAIDA.name}")
    print("dados.csv atualizado com sucesso.")
    print("\n" + "=" * 70)
    print(f"VALIDACAO CONCLUIDA: {esperado} LINHAS GERADAS!")
    if fallbacks:
        print(f"ATENCAO: {fallbacks} jogador(es) mantido(s) com dados da execucao anterior.")
    print("=" * 70)


if __name__ == "__main__":
    main()
