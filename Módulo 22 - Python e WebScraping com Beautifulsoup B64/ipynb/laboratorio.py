"""
laboratorio.py — atalhos usados pelos notebooks do Módulo 22 (Web Scraping com BeautifulSoup).

Centraliza o que se repetiria em todo notebook:
    1. subir o site de treino (pasta ../html) num servidor local, em segundo plano;
    2. montar a URL de uma página do site;
    3. guardar os caminhos das pastas do módulo (spec/, img/...).

Uso típico:
    import requests
    from bs4 import BeautifulSoup
    from laboratorio import pagina

    resposta = requests.get(pagina("noticias.html"))
    sopa = BeautifulSoup(resposta.text, "html.parser")
"""

import sys
from pathlib import Path

PASTA_MODULO = Path(__file__).resolve().parent.parent
PASTA_SITE = PASTA_MODULO / "html"
PASTA_SPEC = PASTA_MODULO / "spec"
PASTA_IMG = PASTA_MODULO / "img"

sys.path.insert(0, str(PASTA_SITE))
import servidor as _servidor_site  # noqa: E402  (html/servidor.py)


def pagina(caminho=""):
    """Devolve a URL completa de uma página do Soup Lab (e sobe o servidor, se preciso)."""
    return f"{_servidor_site.iniciar()}/{caminho}"
