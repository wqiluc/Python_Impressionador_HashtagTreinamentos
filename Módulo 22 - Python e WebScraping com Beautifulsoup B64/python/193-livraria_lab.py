"""
193-livraria_lab.py — versão em script do miniprojeto da aula 193.

Raspa a Livraria Lab inteira (vitrine paginada + página de cada livro), monta o catálogo, cruza com a
lista de desejos (spec/lista_desejos.xlsx) e grava um relatório em Excel com 4 abas:
Lista de desejos · Catálogo · Por categoria · Problemas.

Boas práticas aplicadas: respeita o robots.txt (permissão e Crawl-delay), se identifica com um
User-Agent honesto, usa uma Session, trata erros livro a livro (um 404 não derruba o robô) e registra
cada problema numa aba própria.

Como rodar (a partir da pasta do módulo):
    python python/193-livraria_lab.py                       # pausa do robots.txt (1 s) · ~40 s
    python python/193-livraria_lab.py --pausa 0.2           # mais rápido (só no laboratório!)
    python python/193-livraria_lab.py --saida spec/relatorio_hoje.xlsx
"""

import argparse
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from bs4 import BeautifulSoup

from cores import *

PASTA_MODULO = Path(__file__).resolve().parent.parent
PASTA_SPEC = PASTA_MODULO / "spec"

sys.path.insert(0, str(PASTA_MODULO / "html"))
import servidor  # noqa: E402  (sobe o site de treino)

ROBO = "SoupLabBot"
ESTRELAS = {"uma": 1, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5}
COLUNAS_CATALOGO = ["ID", "Código", "Título", "Autor", "Categoria", "Ano", "Páginas", "Preço", "Estrelas",
                    "Avaliações", "Em estoque", "Estoque", "Sinopse", "Link"]


# ── utilidades ───────────────────────────────────────────────────────────────────────────────────────

def preco_para_float(texto):
    try:
        return float(texto.replace("R$", "").replace(".", "").replace(",", ".").strip())
    except (AttributeError, ValueError):
        return None


def reais(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def criar_sessao():
    sessao = requests.Session()
    sessao.headers["User-Agent"] = f"{ROBO}/1.0 (miniprojeto Python Impressionador)"
    return sessao


def baixar_sopa(sessao, url):
    resposta = sessao.get(url, timeout=10)
    resposta.raise_for_status()
    # .content (bytes): o BeautifulSoup descobre a codificação sozinho (aula 191)
    return BeautifulSoup(resposta.content, "html.parser"), resposta.url


# ── passo 1 e 2: robots.txt e vitrine ────────────────────────────────────────────────────────────────

def ler_regras(url_base, url_inicial):
    regras = RobotFileParser(f"{url_base}/robots.txt")
    regras.read()
    return regras.can_fetch(ROBO, url_inicial), regras.crawl_delay(ROBO)


def extrair_card(card, url_base):
    link = card.select_one("h3 a")
    classes_estrelas = card.select_one("p.estrelas")["class"]
    return {
        "ID": int(card["data-id"]),
        "Título": link.get("title") or link.get_text(strip=True),
        "Autor": card.select_one("p.autor").get_text(strip=True),
        "Estrelas": next((ESTRELAS[classe] for classe in classes_estrelas if classe in ESTRELAS), None),
        "Preço": preco_para_float(card.select_one("p.preco").text),
        "Em estoque": "em-estoque" in card.select_one("p.disponibilidade")["class"],
        "Link": urljoin(url_base, link["href"]),
    }


def raspar_vitrine(sessao, url_inicial, pausa, limite_de_paginas=20):
    """Percorre a paginação. Devolve (livros, total anunciado pelo site, contagem por categoria do site)."""
    livros, url, visitadas = [], url_inicial, []
    total_no_site, categorias_site = None, {}
    while url and url not in visitadas and len(visitadas) < limite_de_paginas:
        sopa, url_atual = baixar_sopa(sessao, url)
        visitadas.append(url)
        if total_no_site is None:
            total_no_site = int(sopa.select_one("#total-livros").text)
            categorias_site = {li.find_all("span")[0].text: int(li.select_one(".qtd").text)
                               for li in sopa.select(".categorias li")}
        cards = sopa.select("article.livro")
        livros += [extrair_card(card, url_atual) for card in cards]
        print(f"  {AmareloClaro}{sopa.select_one('.paginacao .atual').text}{Reset}: {VerdeClaro}{len(cards)} livros{Reset}")
        proxima = sopa.select_one("a.proxima")
        url = urljoin(url_atual, proxima["href"]) if proxima else None
        time.sleep(pausa)
    return livros, total_no_site, categorias_site


# ── passo 3: página de cada livro ────────────────────────────────────────────────────────────────────

def extrair_detalhes(sessao, url):
    sopa, _ = baixar_sopa(sessao, url)
    ficha = {th.get_text(strip=True): th.find_next_sibling("td").get_text(strip=True)
             for th in sopa.select("table.ficha-livro th")}

    ano = ficha.get("Ano de publicação original", "")
    paginas = ficha.get("Páginas")
    estoque = re.search(r"\((\d+) disponíve", ficha.get("Disponibilidade", ""))
    return {
        "Código": ficha.get("Código"),
        "Categoria": ficha.get("Categoria") or sopa.select("nav.breadcrumb li")[-2].get_text(strip=True),
        "Ano": int(ano) if ano.isdigit() else None,
        "Páginas": int(paginas) if paginas else None,
        "Estoque": int(estoque.group(1)) if estoque else 0,
        "Avaliações": int(ficha.get("Avaliações", 0)),
        "Sinopse": sopa.select_one("#sinopse p").get_text(strip=True),
    }


def raspar_detalhes(sessao, livros, pausa):
    detalhes, problemas = [], []
    for numero, livro in enumerate(livros, start=1):
        rotulo = f"{CinzaEscuro}[{numero:02d}/{len(livros)}]{Reset}"
        try:
            info = extrair_detalhes(sessao, livro["Link"])
        except requests.HTTPError as erro:
            codigo = erro.response.status_code
            problemas.append({"Título": livro["Título"], "Problema": f"página do livro deu HTTP {codigo}", "Link": livro["Link"]})
            print(f"  {rotulo} {VermelhoClaro}✘ {livro['Título']} — HTTP {codigo}{Reset}")
            info = {}
        except (requests.RequestException, AttributeError, ValueError) as erro:
            problemas.append({"Título": livro["Título"], "Problema": f"{type(erro).__name__}: {erro}", "Link": livro["Link"]})
            print(f"  {rotulo} {VermelhoClaro}✘ {livro['Título']} — {type(erro).__name__}{Reset}")
            info = {}
        else:
            avisos = [campo for campo in ("Ano", "Páginas") if info[campo] is None]
            for campo in avisos:
                problemas.append({"Título": livro["Título"], "Problema": f"campo '{campo}' ausente ou desconhecido", "Link": livro["Link"]})
            if avisos:
                print(f"  {rotulo} {AmareloClaro}! {livro['Título']}{Reset} {CinzaEscuro}(sem {', '.join(avisos)}){Reset}")
        detalhes.append({"ID": livro["ID"], **info})
        time.sleep(pausa)
    return detalhes, pd.DataFrame(problemas, columns=["Título", "Problema", "Link"])


# ── passos 4 a 6: catálogo, análises e lista de desejos ─────────────────────────────────────────────

def montar_catalogo(livros, detalhes):
    catalogo = pd.DataFrame(livros).merge(pd.DataFrame(detalhes), on="ID", how="left", validate="one_to_one")[COLUNAS_CATALOGO]
    for coluna in ["Ano", "Páginas", "Estoque", "Avaliações"]:
        catalogo[coluna] = catalogo[coluna].astype("Int64")
    catalogo["Valor em estoque"] = catalogo["Preço"] * catalogo["Estoque"].fillna(0)
    return catalogo


def resumir_por_categoria(catalogo):
    return (catalogo.fillna({"Categoria": "(sem detalhes)"}).groupby("Categoria")
            .agg(Livros=("ID", "count"), **{"Preço médio": ("Preço", "mean")}, **{"Estrelas (média)": ("Estrelas", "mean")},
                 Esgotados=("Em estoque", lambda s: int((~s).sum())), **{"Valor em estoque": ("Valor em estoque", "sum")})
            .round(2).sort_values("Livros", ascending=False))


def status_do_desejo(linha):
    if pd.isna(linha["Preço"]):
        return "❓ Não encontrado"
    if not linha["Em estoque"]:
        return "⛔ Esgotado"
    if linha["Preço"] <= linha["Preço máximo"]:
        return "✅ Comprar"
    return "⏳ Aguardar"


def cruzar_desejos(catalogo, desejos):
    lista = desejos.merge(catalogo[["Título", "Autor", "Preço", "Em estoque", "Estoque", "Link"]], on="Título", how="left", validate="many_to_one")
    lista["Diferença"] = (lista["Preço máximo"] - lista["Preço"]).round(2)
    lista["Status"] = lista.apply(status_do_desejo, axis=1)
    return lista[["Título", "Autor", "Preço máximo", "Preço", "Diferença", "Estoque", "Status", "Link"]]


# ── passo 7: Excel ───────────────────────────────────────────────────────────────────────────────────

def ajustar_larguras(arquivo_excel):
    for planilha in arquivo_excel.sheets.values():
        for coluna in planilha.columns:
            maior = max(len(str(celula.value)) if celula.value is not None else 0 for celula in coluna)
            planilha.column_dimensions[coluna[0].column_letter].width = min(maior + 2, 60)


def salvar_relatorio(caminho, abas):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(caminho, engine="openpyxl") as arquivo:
        for nome, tabela in abas.items():
            tabela.to_excel(arquivo, sheet_name=nome, index=False)
        ajustar_larguras(arquivo)


# ── programa principal ───────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Raspa a Livraria Lab e cruza o catálogo com a lista de desejos.")
    parser.add_argument("--pausa", type=float, default=None,
                        help="segundos entre requisições (padrão: o Crawl-delay do robots.txt)")
    parser.add_argument("--saida", default="spec/livraria_lab_relatorio.xlsx",
                        help="planilha de saída, relativa à pasta do módulo (padrão: %(default)s)")
    args = parser.parse_args()

    inicio = time.perf_counter()
    url_base = servidor.iniciar()
    url_inicial = f"{url_base}/livraria/index.html"

    permitido, crawl_delay = ler_regras(url_base, url_inicial)
    if not permitido:
        print(f"{VermelhoClaro}O robots.txt não permite que o {ROBO} acesse a livraria. Nada foi raspado.{Reset}")
        sys.exit(1)
    pausa = args.pausa if args.pausa is not None else (crawl_delay or 0.5)
    print(f"{CinzaClaro}robots.txt:{Reset} {VerdeClaro}permitido{Reset} · {CinzaClaro}pausa entre requisições:{Reset} {AmareloClaro}{pausa} s{Reset}")

    sessao = criar_sessao()

    print(f"\n{AzulClaro}📚 Vitrine{Reset}")
    livros, total_no_site, categorias_site = raspar_vitrine(sessao, url_inicial, pausa)
    cor = VerdeClaro if len(livros) == total_no_site else VermelhoClaro
    print(f"  {CinzaClaro}Conferência:{Reset} {cor}{len(livros)} de {total_no_site} livros{Reset}")

    print(f"\n{AzulClaro}📖 Páginas dos livros{Reset} {CinzaEscuro}(só os casos com problema aparecem aqui){Reset}")
    detalhes, problemas = raspar_detalhes(sessao, livros, pausa)

    catalogo = montar_catalogo(livros, detalhes)
    por_categoria = resumir_por_categoria(catalogo)
    lista = cruzar_desejos(catalogo, pd.read_excel(PASTA_SPEC / "lista_desejos.xlsx"))

    categorias_robo = catalogo["Categoria"].value_counts().to_dict()
    diferencas = {c: (q, categorias_robo.get(c, 0)) for c, q in categorias_site.items() if q != categorias_robo.get(c, 0)}

    caminho = PASTA_MODULO / args.saida
    salvar_relatorio(caminho, {"Lista de desejos": lista, "Catálogo": catalogo,
                               "Por categoria": por_categoria.reset_index(), "Problemas": problemas})

    print(f"\n{AzulClaro}📊 Resumo{Reset}")
    print(f"  {CinzaClaro}Livros no catálogo:{Reset}     {VerdeClaro}{len(catalogo)}{Reset}")
    print(f"  {CinzaClaro}Problemas registrados:{Reset}  {AmareloClaro}{len(problemas)}{Reset}")
    print(f"  {CinzaClaro}Categorias site × robô:{Reset} "
          f"{(VerdeClaro + 'tudo bate') if not diferencas else (AmareloClaro + str(diferencas))}{Reset}")
    print(f"  {CinzaClaro}Valor total em estoque:{Reset} {VerdeClaro}{reais(catalogo['Valor em estoque'].sum())}{Reset}")

    print(f"\n{AzulClaro}💝 Lista de desejos{Reset}")
    for _, desejo in lista.iterrows():
        preco = reais(desejo["Preço"]) if pd.notna(desejo["Preço"]) else "—"
        print(f"  {desejo['Status']:<17} {desejo['Título']:<18} {CinzaEscuro}{preco:>9} (máx. {reais(desejo['Preço máximo'])}){Reset}")

    comprar = lista[lista["Status"].str.contains("Comprar")]
    print(f"\n{VerdeClaro}🛒 Comprar agora: {len(comprar)} livro(s), economizando {reais(comprar['Diferença'].sum())} em relação ao limite.{Reset}")
    print(f"{VerdeClaro}Relatório salvo:{Reset} {AzulClaro}{args.saida}{Reset} "
          f"{CinzaClaro}· {time.perf_counter() - inicio:.1f} s{Reset}")


if __name__ == "__main__":
    main()
