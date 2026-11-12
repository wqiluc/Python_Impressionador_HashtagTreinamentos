"""
navegador.py — atalhos usados pelos notebooks do Módulo 21 (Python + Selenium).

Centraliza duas coisas que se repetiriam em todo notebook:
    1. subir o site de treino (pasta ../html) num servidor local;
    2. abrir o Chrome já configurado (tamanho da janela, modo invisível, pasta de download, perfil).

Uso típico:
    from navegador import abrir_navegador, pagina
    navegador = abrir_navegador()
    navegador.get(pagina("loja.html"))
"""

import os
import sys
from pathlib import Path

from selenium import webdriver

PASTA_MODULO = Path(__file__).resolve().parent.parent
PASTA_SITE = PASTA_MODULO / "html"
PASTA_SPEC = PASTA_MODULO / "spec"
PASTA_IMG = PASTA_MODULO / "img"

sys.path.insert(0, str(PASTA_SITE))
import servidor as _servidor_site  # noqa: E402  (html/servidor.py)


def pagina(caminho=""):
    """Devolve a URL completa de uma página do site de treino (e sobe o servidor, se preciso)."""
    return f"{_servidor_site.iniciar()}/{caminho}"


def criar_opcoes(headless=None, largura=1366, altura=900, pasta_download=None, perfil=None):
    """Monta as ChromeOptions usadas no módulo.

    headless       -> True roda sem abrir janela. None = lê a variável de ambiente SELENIUM_HEADLESS.
    largura/altura -> tamanho inicial da janela.
    pasta_download -> se informada, baixa arquivos (inclusive PDFs) direto nessa pasta, sem perguntar.
    perfil         -> pasta de perfil do Chrome (guarda cookies/logins entre execuções).
    """
    if headless is None:
        headless = os.getenv("SELENIUM_HEADLESS", "0") == "1"

    opcoes = webdriver.ChromeOptions()
    if headless:
        opcoes.add_argument("--headless=new")
    opcoes.add_argument(f"--window-size={largura},{altura}")
    opcoes.add_argument("--lang=pt-BR")

    if pasta_download:
        pasta_download = Path(pasta_download).resolve()
        pasta_download.mkdir(parents=True, exist_ok=True)
        opcoes.add_experimental_option("prefs", {
            "download.default_directory": str(pasta_download),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "plugins.always_open_pdf_externally": True,
        })

    if perfil:
        opcoes.add_argument(f"--user-data-dir={Path(perfil).resolve()}")

    return opcoes


def abrir_navegador(**configuracoes):
    """Abre o Chrome com as opções de `criar_opcoes` e devolve o driver pronto para usar."""
    return webdriver.Chrome(options=criar_opcoes(**configuracoes))
