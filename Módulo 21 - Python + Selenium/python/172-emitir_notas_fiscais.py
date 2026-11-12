"""
172-emitir_notas_fiscais.py — versão em script do exercício das aulas 170 a 172.

Lê spec/NotasEmitir.xlsx, faz login no emissor de NFS-e do site de treino (Selenium Lab),
emite uma nota por linha, baixa os PDFs em spec/notas_emitidas/ e grava
spec/NotasEmitidas_Relatorio.xlsx com o status de cada nota.

Como rodar (a partir da pasta do módulo):
    python python/172-emitir_notas_fiscais.py              # com janela
    python python/172-emitir_notas_fiscais.py --headless   # sem janela
"""

import argparse
import sys
import time
from pathlib import Path

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.select import Select
from selenium.webdriver.support.ui import WebDriverWait

from cores import *

PASTA_MODULO = Path(__file__).resolve().parent.parent
PASTA_SPEC = PASTA_MODULO / "spec"
PASTA_NOTAS = PASTA_SPEC / "notas_emitidas"

sys.path.insert(0, str(PASTA_MODULO / "html"))
import servidor  # noqa: E402  (sobe o site de treino)

CAMPOS_TEXTO = {
    "nome": "Cliente",
    "cnpj": "CPF/CNPJ",
    "inscricao": "Inscrição Municipal",
    "endereco": "Endereço",
    "bairro": "Bairro",
    "municipio": "Município",
    "cep": "CEP",
    "descricao": "Descrição",
    "quantidade": "Quantidade",
}


def formatar_moeda(valor):
    return f"{float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def abrir_navegador(headless, pasta_download):
    opcoes = webdriver.ChromeOptions()
    if headless:
        opcoes.add_argument("--headless=new")
    opcoes.add_argument("--window-size=1366,900")
    opcoes.add_argument("--lang=pt-BR")
    opcoes.add_experimental_option("prefs", {
        "download.default_directory": str(pasta_download),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True,
        "profile.default_content_setting_values.automatic_downloads": 1,
    })
    return webdriver.Chrome(options=opcoes)


def fazer_login(navegador, url_base, usuario="aluno", senha="lab123"):
    navegador.get(f"{url_base}/nf_login.html")
    navegador.find_element(By.ID, "usuario").send_keys(usuario)
    navegador.find_element(By.ID, "senha").send_keys(senha)
    navegador.find_element(By.ID, "botao-entrar").click()
    WebDriverWait(navegador, 10).until(EC.url_contains("nf_emissao"))


def preencher_nota(navegador, linha):
    for campo_id, coluna in CAMPOS_TEXTO.items():
        campo = navegador.find_element(By.ID, campo_id)
        campo.clear()
        campo.send_keys(str(linha[coluna]))
    for campo_id, coluna in [("valor-unitario", "Valor Unitário"), ("valor-total", "Valor Total")]:
        campo = navegador.find_element(By.ID, campo_id)
        campo.clear()
        campo.send_keys(formatar_moeda(linha[coluna]))
    Select(navegador.find_element(By.ID, "uf")).select_by_value(linha["UF"])


def esperar_download(pasta, arquivos_antes, timeout=30):
    limite = time.time() + timeout
    while time.time() < limite:
        novos = set(pasta.glob("*.pdf")) - arquivos_antes
        if novos and not list(pasta.glob("*.crdownload")):
            return novos.pop()
        time.sleep(0.2)
    raise TimeoutError(f"Nenhum download terminou em {timeout} s")


def emitir_nota(navegador, linha, pasta):
    preencher_nota(navegador, linha)
    antes = set(pasta.glob("*.pdf"))
    navegador.find_element(By.ID, "botao-gerar").click()
    return esperar_download(pasta, antes)


def main():
    parser = argparse.ArgumentParser(description="Emite as NFS-e da planilha no site de treino.")
    parser.add_argument("--headless", action="store_true", help="roda sem abrir a janela do Chrome")
    args = parser.parse_args()

    notas = pd.read_excel(
        PASTA_SPEC / "NotasEmitir.xlsx",
        dtype={"Inscrição Municipal": str, "CEP": str, "CPF/CNPJ": str},
    ).fillna("")

    PASTA_NOTAS.mkdir(exist_ok=True)
    for pdf_antigo in PASTA_NOTAS.glob("*.pdf"):
        pdf_antigo.unlink()

    url_base = servidor.iniciar()
    navegador = abrir_navegador(args.headless, PASTA_NOTAS.resolve())
    resultados = []
    try:
        fazer_login(navegador, url_base)
        print(f"{VerdeClaro}Login realizado.{Reset} {CinzaClaro}Emitindo {len(notas)} notas...{Reset}")
        for indice, linha in notas.iterrows():
            inicio = time.perf_counter()
            try:
                pdf = emitir_nota(navegador, linha, PASTA_NOTAS)
                status, arquivo, cor = "Emitida", pdf.name, VerdeClaro
            except (WebDriverException, TimeoutError) as erro:
                status, arquivo, cor = f"Erro: {type(erro).__name__}", "", VermelhoClaro
            duracao = round(time.perf_counter() - inicio, 2)
            resultados.append({"Status": status, "Arquivo": arquivo, "Tempo (s)": duracao})
            print(f"  [{indice + 1}/{len(notas)}] {cor}{status:<8}{Reset} {linha['Cliente']} ({duracao} s)")
    finally:
        navegador.quit()

    relatorio = pd.concat([notas[["Cliente", "CPF/CNPJ", "Município", "UF", "Valor Total"]], pd.DataFrame(resultados)], axis=1)
    relatorio.to_excel(PASTA_SPEC / "NotasEmitidas_Relatorio.xlsx", index=False)
    emitidas = (relatorio["Status"] == "Emitida").sum()
    print(f"{VerdeClaro}{emitidas}/{len(notas)} notas emitidas.{Reset} {CinzaClaro}Relatório: spec/NotasEmitidas_Relatorio.xlsx{Reset}")


if __name__ == "__main__":
    main()
