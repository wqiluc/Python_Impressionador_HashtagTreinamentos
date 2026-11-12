"""
178-consulta_processos.py — versão em script do exercício das aulas 177 e 178.

Lê spec/Processos.xlsx, consulta cada processo no portal de consulta processual do
site de treino (Selenium Lab) e grava spec/Processos_Resultado.xlsx com a situação de cada um.

Fluxo de cada consulta: menu de hover (ActionChains) → formulário → alerta de confirmação
→ nova janela com o resultado → espera o resultado carregar → lê → fecha a janela.

Como rodar (a partir da pasta do módulo):
    python python/178-consulta_processos.py              # com janela
    python python/178-consulta_processos.py --headless   # sem janela
"""

import argparse
import sys
import time
from pathlib import Path

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.select import Select
from selenium.webdriver.support.ui import WebDriverWait

from cores import *

PASTA_MODULO = Path(__file__).resolve().parent.parent
PASTA_SPEC = PASTA_MODULO / "spec"

sys.path.insert(0, str(PASTA_MODULO / "html"))
import servidor  # noqa: E402  (sobe o site de treino)


def abrir_navegador(headless):
    opcoes = webdriver.ChromeOptions()
    if headless:
        opcoes.add_argument("--headless=new")
    opcoes.add_argument("--window-size=1366,900")
    opcoes.add_argument("--lang=pt-BR")
    return webdriver.Chrome(options=opcoes)


def escolher_estado(navegador, url_base, uf):
    navegador.get(f"{url_base}/consulta.html")
    ActionChains(navegador).move_to_element(navegador.find_element(By.ID, "gatilho-estados")).perform()
    WebDriverWait(navegador, 5).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, f".opcao-estado[data-uf='{uf}']"))
    ).click()


def preencher_consulta(navegador, linha):
    navegador.find_element(By.ID, "nome").send_keys(linha["Nome"])
    navegador.find_element(By.ID, "advogado").send_keys(linha["Advogado"])
    navegador.find_element(By.ID, "numero").send_keys(linha["Processo"])
    Select(navegador.find_element(By.ID, "cidade")).select_by_visible_text(linha["Cidade"])


def ler_resultado(navegador, timeout=15):
    status = WebDriverWait(navegador, timeout).until(EC.visibility_of_element_located((By.ID, "status-processo")))
    encontrado = status.get_attribute("data-status") == "encontrado"
    resultado = {"Status": "Encontrado" if encontrado else "Não encontrado",
                 "Situação": "", "Vara": "", "Última movimentação": ""}
    if encontrado:
        resultado["Situação"] = navegador.find_element(By.ID, "situacao").text
        resultado["Vara"] = navegador.find_element(By.ID, "vara").text
        resultado["Última movimentação"] = navegador.find_element(By.ID, "ultima-movimentacao").text
    return resultado


def consultar_processo(navegador, url_base, linha):
    escolher_estado(navegador, url_base, linha["UF"])
    preencher_consulta(navegador, linha)

    janela_formulario = navegador.current_window_handle
    janelas_antes = navegador.window_handles
    navegador.find_element(By.ID, "botao-pesquisar").click()
    WebDriverWait(navegador, 5).until(EC.alert_is_present()).accept()

    WebDriverWait(navegador, 5).until(EC.number_of_windows_to_be(len(janelas_antes) + 1))
    navegador.switch_to.window([j for j in navegador.window_handles if j not in janelas_antes][0])
    try:
        return ler_resultado(navegador)
    finally:
        navegador.close()
        navegador.switch_to.window(janela_formulario)


def main():
    parser = argparse.ArgumentParser(description="Consulta os processos da planilha no portal de treino.")
    parser.add_argument("--headless", action="store_true", help="roda sem abrir a janela do Chrome")
    args = parser.parse_args()

    processos = pd.read_excel(PASTA_SPEC / "Processos.xlsx", dtype=str)
    url_base = servidor.iniciar()
    navegador = abrir_navegador(args.headless)
    resultados = []
    try:
        for indice, linha in processos.iterrows():
            inicio = time.perf_counter()
            try:
                resultado = consultar_processo(navegador, url_base, linha)
                cor = VerdeClaro if resultado["Status"] == "Encontrado" else AmareloClaro
            except WebDriverException as erro:
                resultado = {"Status": f"Erro: {type(erro).__name__}", "Situação": "", "Vara": "", "Última movimentação": ""}
                cor = VermelhoClaro
            resultado["Tempo (s)"] = round(time.perf_counter() - inicio, 1)
            resultados.append(resultado)
            print(f"  [{indice + 1}/{len(processos)}] {linha['Processo']} → {cor}{resultado['Status']}{Reset} {resultado['Situação']}")
    finally:
        navegador.quit()

    relatorio = pd.concat([processos, pd.DataFrame(resultados)], axis=1)
    relatorio.to_excel(PASTA_SPEC / "Processos_Resultado.xlsx", index=False)
    print(f"{VerdeClaro}Consulta concluída.{Reset} {CinzaClaro}Resultado: spec/Processos_Resultado.xlsx{Reset}")
    print(relatorio["Status"].value_counts().to_string())


if __name__ == "__main__":
    main()
