"""
190-ranking_criptomoedas.py — versão em script da aula 190 (com a "API escondida" da aula 192).

Raspa o ranking do CriptoLab (cripto.html) em duas etapas:
    1. As 10 linhas completas vêm do HTML, com BeautifulSoup (colunas achadas pelo texto do cabeçalho).
    2. As linhas esqueleto (11 a 20), que o site só preenche com JavaScript quando o usuário rola a
       página, são completadas com a mesma API que o JavaScript usa (api/cripto.json), ligando cada
       linha ao seu registro pelo atributo data-id.
Resultado: as 20 moedas completas em spec/ranking_criptomoedas.xlsx, com a coluna "Origem" dizendo de
onde veio cada linha.

Com --real, faz também UMA requisição ao CoinMarketCap (site real) e grava as linhas completas numa
aba à parte. Se o site estiver fora do ar ou tiver mudado de estrutura, o script avisa e segue.

Como rodar (a partir da pasta do módulo):
    python python/190-ranking_criptomoedas.py
    python python/190-ranking_criptomoedas.py --real
    python python/190-ranking_criptomoedas.py --saida spec/ranking_hoje.xlsx
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

from cores import *

PASTA_MODULO = Path(__file__).resolve().parent.parent
PASTA_SPEC = PASTA_MODULO / "spec"

sys.path.insert(0, str(PASTA_MODULO / "html"))
import servidor  # noqa: E402  (sobe o site de treino)

CABECALHOS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}
MULTIPLICADORES = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}
URL_REAL = "https://coinmarketcap.com/"


# ── conversões de texto (formato americano / abreviado / sinal no ícone) ─────────────────────────────

def dolar_para_float(texto):
    # "$67,412.08" -> 67412.08
    return float(texto.replace("$", "").replace(",", "").strip())


def abreviado_para_float(texto):
    # "$1.33T" -> 1330000000000.0  |  "19.79M BTC" -> 19790000.0
    numero = texto.replace("$", "").replace(",", "").split()[0]
    if numero[-1] in MULTIPLICADORES:
        return float(numero[:-1]) * MULTIPLICADORES[numero[-1]]
    return float(numero)


def variacao_para_float(celula, classe_queda):
    # o texto é sempre positivo: o sinal vem da classe do ícone ("and valor" evita -0.0)
    valor = float(celula.get_text(strip=True).replace("%", "").replace(",", ""))
    return -valor if celula.find(class_=classe_queda) and valor else valor


# ── raspagem ─────────────────────────────────────────────────────────────────────────────────────────

def baixar_sopa(url):
    resposta = requests.get(url, headers=CABECALHOS, timeout=15)
    resposta.raise_for_status()
    return BeautifulSoup(resposta.text, "html.parser"), resposta


def ler_tabela(sopa):
    tabela = sopa.find("table")
    cabecalho = [th.get_text(strip=True) for th in tabela.thead.find_all("th")]
    indice = {nome: posicao for posicao, nome in enumerate(cabecalho)}
    return indice, tabela.tbody.find_all("tr")


def extrair_linha_completa(linha, indice, url_pagina):
    celulas = linha.find_all("td")

    def texto(coluna):
        return celulas[indice[coluna]].get_text(strip=True)

    return {
        "Rank": int(texto("#")),
        "Nome": linha.find("p", class_="nome-moeda").get_text(strip=True),
        "Símbolo": linha.find("p", class_="simbolo-moeda").get_text(strip=True),
        "Preço (US$)": dolar_para_float(texto("Preço")),
        "1h %": variacao_para_float(celulas[indice["1h %"]], "icone-baixa"),
        "24h %": variacao_para_float(celulas[indice["24h %"]], "icone-baixa"),
        "7d %": variacao_para_float(celulas[indice["7d %"]], "icone-baixa"),
        "Valor de mercado (US$)": abreviado_para_float(texto("Valor de mercado")),
        "Volume 24h (US$)": abreviado_para_float(texto("Volume (24h)")),
        "Oferta circulante": abreviado_para_float(texto("Oferta circulante")),
        "Link": urljoin(url_pagina, linha.find("a")["href"]),
        "Origem": "HTML",
    }


def completar_pela_api(esqueleto, registros_api, url_pagina):
    # a linha esqueleto só tem nome, símbolo e preço arredondado; o data-id liga a linha ao registro da API
    registro = registros_api[esqueleto["data-id"]]
    return {
        "Rank": registro["rank"],
        "Nome": registro["nome"],
        "Símbolo": registro["simbolo"],
        "Preço (US$)": registro["preco"],
        "1h %": registro["variacao_1h"],
        "24h %": registro["variacao_24h"],
        "7d %": registro["variacao_7d"],
        "Valor de mercado (US$)": registro["valor_mercado"],
        "Volume 24h (US$)": registro["volume_24h"],
        "Oferta circulante": registro["oferta_circulante"],
        "Link": urljoin(url_pagina, esqueleto.find("a")["href"]),
        "Origem": "API",
    }


def raspar_criptolab(url_base):
    sopa, resposta = baixar_sopa(f"{url_base}/cripto.html")
    indice, linhas = ler_tabela(sopa)

    completas = [linha for linha in linhas if len(linha.find_all("td")) == len(indice)]
    esqueletos = [linha for linha in linhas if "linha-esqueleto" in linha.get("class", [])]
    moedas = [extrair_linha_completa(linha, indice, resposta.url) for linha in completas]
    print(f"{CinzaClaro}HTML:{Reset} {VerdeClaro}{len(completas)} linhas completas{Reset} · "
          f"{AmareloClaro}{len(esqueletos)} linhas esqueleto{Reset}")

    if esqueletos:
        api = requests.get(f"{url_base}/api/cripto.json", headers=CABECALHOS, timeout=15)
        api.raise_for_status()
        registros_api = {registro["id"]: registro for registro in api.json()["dados"]}
        moedas += [completar_pela_api(linha, registros_api, resposta.url) for linha in esqueletos]
        print(f"{CinzaClaro}API: {Reset}{VerdeClaro}{len(esqueletos)} linhas completadas{Reset} "
              f"{CinzaEscuro}(api/cripto.json · {len(registros_api)} registros){Reset}")

    return pd.DataFrame(moedas).sort_values("Rank").reset_index(drop=True)


def raspar_site_real():
    """Uma requisição ao site real. Devolve um DataFrame (vazio se algo der errado)."""
    try:
        sopa, _ = baixar_sopa(URL_REAL)
        coletado_em = datetime.now().strftime("%d/%m/%Y %H:%M")
        indice, linhas = ler_tabela(sopa)
        moedas = []
        for linha in linhas:
            celulas = linha.find_all("td")
            if len(celulas) != len(indice):
                continue  # linha esqueleto: o resto da tabela só chega com JavaScript
            moedas.append({
                "Rank": int(celulas[indice["#"]].get_text(strip=True)),
                "Nome": linha.find("p", class_="coin-item-name").get_text(strip=True),
                "Símbolo": linha.find("p", class_="coin-item-symbol").get_text(strip=True),
                "Preço (US$)": dolar_para_float(celulas[indice["Price"]].get_text(strip=True)),
                "24h %": variacao_para_float(celulas[indice["24h %"]], "icon-Caret-down"),
                "Valor de mercado (US$)": abreviado_para_float(celulas[indice["Market Cap"]].get_text(strip=True)),
                "Coletado em": coletado_em,
            })
        print(f"{CinzaClaro}Site real:{Reset} {VerdeClaro}{len(moedas)} moedas completas{Reset} "
              f"{CinzaEscuro}de {len(linhas)} linhas no HTML · {coletado_em}{Reset}")
        return pd.DataFrame(moedas)
    except requests.RequestException as erro:
        print(f"{VermelhoClaro}Site real indisponível:{Reset} {type(erro).__name__} — {erro}")
    except (AttributeError, KeyError, ValueError, IndexError) as erro:
        print(f"{VermelhoClaro}A estrutura do site real mudou:{Reset} {type(erro).__name__} — {erro}")
    return pd.DataFrame()


# ── saída ────────────────────────────────────────────────────────────────────────────────────────────

def imprimir_ranking(ranking):
    print(f"\n{AmareloClaro}{'#':>3}  {'Moeda':<22} {'Preço (US$)':>14} {'24h %':>8}  {'Valor de mercado':>16}  Origem{Reset}")
    for _, moeda in ranking.iterrows():
        cor = VerdeClaro if moeda["24h %"] >= 0 else VermelhoClaro
        seta = "▲" if moeda["24h %"] >= 0 else "▼"
        nome = f"{moeda['Nome']} ({moeda['Símbolo']})"
        preco = f"{moeda['Preço (US$)']:,.2f}" if moeda["Preço (US$)"] >= 1 else f"{moeda['Preço (US$)']:.6f}"
        mercado = f"{moeda['Valor de mercado (US$)'] / 1e9:,.2f} bi"
        print(f"{moeda['Rank']:>3}  {nome:<22} {preco:>14} {cor}{seta} {abs(moeda['24h %']):>5.2f}%{Reset}  "
              f"{mercado:>16}  {CinzaEscuro}{moeda['Origem']}{Reset}")


def main():
    parser = argparse.ArgumentParser(description="Raspa o ranking de criptomoedas do CriptoLab (e, opcionalmente, do site real).")
    parser.add_argument("--real", action="store_true", help="também tenta o top do CoinMarketCap (uma requisição)")
    parser.add_argument("--saida", default="spec/ranking_criptomoedas.xlsx",
                        help="planilha de saída, relativa à pasta do módulo (padrão: %(default)s)")
    args = parser.parse_args()

    url_base = servidor.iniciar()
    print(f"{CinzaClaro}Soup Lab no ar em{Reset} {AzulClaro}{url_base}{Reset}\n")

    ranking = raspar_criptolab(url_base)
    imprimir_ranking(ranking)

    real = raspar_site_real() if args.real else pd.DataFrame()

    caminho = PASTA_MODULO / args.saida
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(caminho) as arquivo:
        ranking.to_excel(arquivo, sheet_name="Ranking CriptoLab", index=False)
        if not real.empty:
            real.to_excel(arquivo, sheet_name="Site real (fotografia)", index=False)

    abas = "1 aba" if real.empty else "2 abas"
    print(f"\n{VerdeClaro}Ranking salvo:{Reset} {AzulClaro}{args.saida}{Reset} "
          f"{CinzaClaro}({len(ranking)} moedas · {abas}){Reset}")


if __name__ == "__main__":
    main()
