"""
183-envio_de_mensagens.py — versão em script do desafio da aula 183.

Lê spec/Contatos.xlsx e envia uma mensagem personalizada para cada contato,
gravando spec/Contatos_Resultado.xlsx com o status de cada envio.

Dois modos:
    python python/183-envio_de_mensagens.py                 # ChatLab (site de treino, padrão)
    python python/183-envio_de_mensagens.py --headless      # ChatLab sem janela
    python python/183-envio_de_mensagens.py --whatsapp      # WhatsApp Web de verdade (leia o aviso abaixo)

⚠️ Modo --whatsapp:
    - Use só com contatos que AUTORIZARAM receber mensagens (opt-in / LGPD).
    - Envio em massa viola os termos de uso e pode BANIR o número. O script faz pausas
      aleatórias de 8 a 20 s entre mensagens; não diminua.
    - Para empresas e alto volume, use a API oficial (WhatsApp Business Platform).
    - Os seletores do WhatsApp Web mudam com frequência: se o botão de enviar não for
      encontrado, inspecione a página e atualize SELETOR_ENVIAR_WHATSAPP (aula 182).
    - O login é feito pelo QR Code na primeira vez; a sessão fica guardada na pasta de
      perfil (fora do repositório), então nas próximas execuções não precisa escanear.
"""

import argparse
import random
import sys
import time
import urllib.parse
from pathlib import Path

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from cores import *

PASTA_MODULO = Path(__file__).resolve().parent.parent
PASTA_SPEC = PASTA_MODULO / "spec"
PERFIL_WHATSAPP = Path.home() / ".automacoes" / "perfil_whatsapp"   # fora do repositório, de propósito

sys.path.insert(0, str(PASTA_MODULO / "html"))
import servidor  # noqa: E402  (sobe o site de treino)

MODELO = (
    "Olá, {primeiro_nome}! 👋\n"
    "Sua vaga na turma de Automação com Python foi confirmada ✅\n"
    "As aulas começam segunda, às 19h."
)

SELETOR_ENVIAR_WHATSAPP = (By.XPATH, "//button[@aria-label='Enviar'] | //span[@data-icon='send']")
SELETOR_ERRO_WHATSAPP = (By.XPATH, "//*[contains(text(), 'não está no WhatsApp') or contains(text(), 'is not on WhatsApp')]")


def montar_mensagem(nome):
    return MODELO.format(primeiro_nome=nome.split()[0])


def abrir_navegador(headless=False, perfil=None):
    opcoes = webdriver.ChromeOptions()
    if headless:
        opcoes.add_argument("--headless=new")
    opcoes.add_argument("--window-size=1366,900")
    opcoes.add_argument("--lang=pt-BR")
    if perfil:
        Path(perfil).mkdir(parents=True, exist_ok=True)
        opcoes.add_argument(f"--user-data-dir={perfil}")
    return webdriver.Chrome(options=opcoes)


# ----------------------------------------------------------------------------- ChatLab
def enviar_chatlab(navegador, url_base, telefone, texto, timeout=15):
    navegador.get(f"{url_base}/chat.html?telefone={telefone}&texto={urllib.parse.quote(texto)}")
    espera = WebDriverWait(navegador, timeout)
    espera.until(EC.any_of(
        EC.element_to_be_clickable((By.ID, "botao-enviar")),
        EC.visibility_of_element_located((By.ID, "erro-numero")),
    ))
    if navegador.find_element(By.ID, "erro-numero").is_displayed():
        return "Número inválido"

    enviadas_antes = len(navegador.find_elements(By.CSS_SELECTOR, ".mensagem-chat.enviada"))
    navegador.find_element(By.ID, "botao-enviar").click()
    espera.until(lambda nav: len(nav.find_elements(By.CSS_SELECTOR, ".mensagem-chat.enviada")) > enviadas_antes
                 and nav.find_elements(By.CSS_SELECTOR, ".mensagem-chat.enviada .status-envio")[-1].text == "✓✓")
    return "Enviada"


# ----------------------------------------------------------------------------- WhatsApp Web
def enviar_whatsapp(navegador, telefone, texto, timeout=60):
    navegador.get(f"https://web.whatsapp.com/send?phone={telefone}&text={urllib.parse.quote(texto)}")
    espera = WebDriverWait(navegador, timeout)
    espera.until(EC.any_of(
        EC.element_to_be_clickable(SELETOR_ENVIAR_WHATSAPP),
        EC.visibility_of_element_located(SELETOR_ERRO_WHATSAPP),
    ))
    if navegador.find_elements(*SELETOR_ERRO_WHATSAPP):
        return "Número sem WhatsApp"
    navegador.find_element(*SELETOR_ENVIAR_WHATSAPP).click()
    time.sleep(3)   # dá tempo da mensagem sair antes de trocar de conversa
    return "Enviada"


def main():
    parser = argparse.ArgumentParser(description="Envia mensagens personalizadas para os contatos da planilha.")
    parser.add_argument("--whatsapp", action="store_true", help="usa o WhatsApp Web de verdade (padrão: ChatLab)")
    parser.add_argument("--headless", action="store_true", help="ChatLab sem janela (não vale para o WhatsApp)")
    args = parser.parse_args()

    contatos = pd.read_excel(PASTA_SPEC / "Contatos.xlsx", dtype=str)

    if args.whatsapp:
        print(f"{AmareloClaro}⚠️  Modo WhatsApp Web: {len(contatos)} mensagens serão enviadas de verdade.{Reset}")
        print(f"{CinzaClaro}Confirme que todos os contatos autorizaram receber esta mensagem.{Reset}")
        if input("Digite ENVIAR para continuar: ").strip() != "ENVIAR":
            print("Cancelado.")
            return
        navegador = abrir_navegador(headless=False, perfil=PERFIL_WHATSAPP)
        navegador.get("https://web.whatsapp.com")
        input("Se for a 1ª vez, escaneie o QR Code. Quando as conversas aparecerem, aperte ENTER...")
        enviar = lambda contato: enviar_whatsapp(navegador, contato["Telefone"], montar_mensagem(contato["Nome"]))
        pausa = lambda: time.sleep(random.uniform(8, 20))
    else:
        url_base = servidor.iniciar()
        navegador = abrir_navegador(headless=args.headless)
        enviar = lambda contato: enviar_chatlab(navegador, url_base, contato["Telefone"], montar_mensagem(contato["Nome"]))
        pausa = lambda: time.sleep(random.uniform(0.3, 0.8))

    resultados = []
    try:
        for indice, contato in contatos.iterrows():
            try:
                status = enviar(contato)
            except TimeoutException:
                status = "Erro: tempo esgotado"
            except WebDriverException as erro:
                status = f"Erro: {type(erro).__name__}"
            cor = VerdeClaro if status == "Enviada" else VermelhoClaro
            resultados.append({"Status": status, "Horário": time.strftime("%H:%M:%S")})
            print(f"  [{indice + 1}/{len(contatos)}] {contato['Nome']:<17} {cor}{status}{Reset}")
            pausa()
    finally:
        navegador.quit()

    relatorio = pd.concat([contatos, pd.DataFrame(resultados)], axis=1)
    relatorio.to_excel(PASTA_SPEC / "Contatos_Resultado.xlsx", index=False)
    enviadas = (relatorio["Status"] == "Enviada").sum()
    print(f"{VerdeClaro}{enviadas}/{len(contatos)} mensagens enviadas.{Reset} {CinzaClaro}Relatório: spec/Contatos_Resultado.xlsx{Reset}")


if __name__ == "__main__":
    main()
