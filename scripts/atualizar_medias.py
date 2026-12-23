#!/usr/bin/env python3
"""Coleta medias da temporada no CBS Sports, sem alterar dados.csv.

Uso:
    python scripts/atualizar_medias.py --teste
    python scripts/atualizar_medias.py --todos
"""

import argparse
import csv
import sys
from datetime import date

from atualizar_dados import (
    ROOT, URL_BASE, SLUGS_CBS_FIXOS, baixar_pagina,
    carregar_jogadores_cbs, criar_slug_jogador, extrair_tabelas,
    normalizar_sigla_time,
)

SAIDA = ROOT / "medias_temporada.csv"
CAMPOS = [
    "nome", "time", "temporada", "jogos", "minutos", "pts", "reb",
    "ast", "tpm", "stl", "blk", "situacao",
]
COLUNAS = {
    "jogos": "g", "minutos": "mpg", "pts": "ppg", "reb": "rpg",
    "ast": "apg", "tpm": "3pg", "stl": "spg", "blk": "bpg",
}
SLUGS_ESPECIAIS = {
    "Kevin Porter Jr.": "kevin-porter",
    "Dominick Barlow": "dom-barlow",
    "Ron Holland II": "ron-holland",
}
# Casos verificados manualmente nesta temporada. Reavaliar na proxima temporada.
INDISPONIVEIS_PERMITIDOS = {
    'Bradley Beal',
    'Dereck Lively II',
    'Donte Divincenzo',
    'Henri Veesaar',
    'Izaiyah Nelson',
    'Jaden Ivey',
    'Jamir Watkins',
    'Jayden Quaintance',
    'Jimmy Butler',
    'Jonathan Isaac',
    'Jordan Miller',
    'Kristaps Porzingis',
    'Mark Williams',
    'Moses Moody',
    'Mouhamed Gueye',
    'Naeqwan Tomlin',
    'Richie Saunders',
    'Shaedon Sharpe',
    'Thomas Sorber',
    'Tristan Vukcevic',
}


def temporada_cbs():
    hoje = date.today()
    return hoje.year if hoje.month >= 10 else hoje.year - 1


def extrair_media(conteudo_html, nome, ano):
    encontrou_tabela = False
    for tabela in extrair_tabelas(conteudo_html):
        if not tabela:
            continue
        cabecalhos = [str(c).split(" ", 1)[0].strip().lower() for c in tabela[0]]
        obrigatorios = ["year", "team", *COLUNAS.values()]
        if not all(coluna in cabecalhos for coluna in obrigatorios):
            continue
        encontrou_tabela = True
        indices = {campo: cabecalhos.index(coluna) for campo, coluna in COLUNAS.items()}
        idx_ano = cabecalhos.index("year")
        idx_time = cabecalhos.index("team")
        maior_indice = max(idx_ano, idx_time, *indices.values())
        linhas = [
            linha for linha in tabela[1:]
            if len(linha) > maior_indice and linha[idx_ano].strip() == str(ano)
        ]
        if len(linhas) != 1:
            raise ValueError(
                f"registro da temporada {ano} ausente ou ambiguo: {len(linhas)}"
            )
        linha = linhas[0]
        registro = {
            "nome": nome,
            "time": normalizar_sigla_time(linha[idx_time]),
            "temporada": ano,
            "situacao": "ok",
        }
        for campo, indice in indices.items():
            valor = str(linha[indice]).strip().replace(",", "")
            if valor in {"", "-", "--", "N/A"}:
                raise ValueError(f"estatistica indisponivel: {campo}")
            try:
                registro[campo] = int(valor) if campo == "jogos" else float(valor)
            except ValueError as erro:
                raise ValueError(f"valor invalido para {campo}: {valor}") from erro
        if registro["jogos"] <= 0:
            raise ValueError("quantidade de jogos invalida")
        if not 0 < registro["minutos"] <= 60:
            raise ValueError("media de minutos invalida")
        if any(registro[campo] < 0 for campo in COLUNAS):
            raise ValueError("estatistica negativa")
        return registro
    if not encontrou_tabela:
        raise ValueError("tabela de medias nao encontrada")
    raise ValueError("registro da temporada nao encontrado")


def coletar(nome, cbs_id, ano):
    slug = (
        SLUGS_ESPECIAIS.get(nome)
        or SLUGS_CBS_FIXOS.get(nome)
        or criar_slug_jogador(nome)
    )
    url = f"{URL_BASE}/nba/players/{cbs_id}/{slug}/career-stats/"
    pagina, url_final = baixar_pagina(url, f"Medias: {nome}")
    if not url_final.rstrip("/").endswith("/career-stats"):
        raise ValueError(f"redirecionamento inesperado: {url_final}")
    return extrair_media(pagina, nome, ano)


def registro_indisponivel(nome, ano):
    return {
        "nome": nome, "time": "", "temporada": ano,
        **{campo: "" for campo in COLUNAS},
        "situacao": "indisponivel",
    }


def main():
    parser = argparse.ArgumentParser()
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--teste", action="store_true", help="Testa 3 jogadores sem gravar")
    grupo.add_argument("--todos", action="store_true", help="Coleta todos e grava CSV validado")
    args = parser.parse_args()

    jogadores = carregar_jogadores_cbs()
    ano = temporada_cbs()
    if args.teste:
        nomes = ["Paul George", "Tyrese Maxey", "Michael Porter Jr."]
        if any(nome not in jogadores for nome in nomes):
            raise SystemExit("Jogadores do teste nao encontrados no cadastro")
    else:
        nomes = list(jogadores)

    resultados = []
    erros = []
    for nome in nomes:
        try:
            item = coletar(nome, jogadores[nome], ano)
            resultados.append(item)
            print(f"OK: {nome}: {item['jogos']} jogos, {item['pts']} PPG")
        except Exception as erro:
            mensagem = f"{nome}: {erro}"
            erros.append(mensagem)
            print(f"AVISO: {mensagem}", file=sys.stderr)
            if args.todos:
                ausencia = (
                    nome in INDISPONIVEIS_PERMITIDOS
                    and isinstance(erro, ValueError)
                    and (
                        str(erro) == "valor invalido para jogos: —"
                        or str(erro) == f"registro da temporada {ano} ausente ou ambiguo: 0"
                    )
                )
                if not ausencia:
                    raise SystemExit("Falha inesperada; CSV anterior preservado: " + mensagem)
                resultados.append(registro_indisponivel(nome, ano))

    pendentes = {
        registro["nome"] for registro in resultados
        if registro["situacao"] == "indisponivel"
    }
    validos = sum(registro["situacao"] == "ok" for registro in resultados)
    print(f"Temporada CBS: {ano}; validos: {validos}/{len(nomes)}; pendentes: {len(pendentes)}")

    if args.teste:
        if erros or len(resultados) != len(nomes):
            raise SystemExit("Teste falhou; nenhum arquivo foi alterado")
        print("Teste concluido; nenhum arquivo foi alterado.")
        return

    # Somente os tres casos conhecidos podem ficar indisponiveis.
    # Se algum deles voltar a ter dados validos, isso tambem e aceito.
    if not pendentes.issubset(INDISPONIVEIS_PERMITIDOS):
        raise SystemExit("Pendencias inesperadas; CSV anterior preservado")
    if len(resultados) != len(nomes):
        raise SystemExit("Quantidade incorreta; CSV anterior preservado")
    if len({registro["nome"] for registro in resultados}) != len(nomes):
        raise SystemExit("Nomes duplicados; CSV anterior preservado")
    if validos + len(pendentes) != len(nomes):
        raise SystemExit("Situacoes inconsistentes; CSV anterior preservado")

    temporario = SAIDA.with_suffix(".csv.tmp")
    with temporario.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS, delimiter=";", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(resultados)
    temporario.replace(SAIDA)
    print(f"Arquivo criado: {SAIDA.name} ({len(resultados)} jogadores)")
    print(f"Medias validas: {validos}; indisponiveis: {len(pendentes)}")
    if pendentes:
        print("Pendentes: " + ", ".join(sorted(pendentes)))
    print("dados.csv nao foi alterado por este script.")


if __name__ == "__main__":
    main()
