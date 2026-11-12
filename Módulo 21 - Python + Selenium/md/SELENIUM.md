<h1 align="center">Python + Selenium <img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/selenium/selenium-original.svg" height="45" /></h1>

<p align="center">
<img src="https://img.shields.io/badge/Jupyter-111827?style=flat-square&logo=jupyter&logoColor=F37626" height="28"/>
<img src="https://img.shields.io/badge/Python-111827?style=flat-square&logo=python&logoColor=3776AB" height="28"/>
<img src="https://img.shields.io/badge/Selenium-4.52-43B02A?style=for-the-badge&logo=selenium&logoColor=white" height="28" alt="Selenium"/>
<img src="https://img.shields.io/badge/Safari-safaridriver-006CFF?style=for-the-badge&logo=safari&logoColor=white" height="28" alt="Safari"/>
<img src="https://img.shields.io/badge/Aulas-152%E2%80%93185-informational?style=for-the-badge" height="28" alt="Aulas"/>
</p>

<h2 align="left">🎯 O que este guia cobre: </h2>

Cheat sheet do **Módulo 21 — Python + Selenium**: tudo o que os 34 notebooks (`ipynb/152` → `ipynb/185`) ensinam, resumido em tabelas e trechos de código para consulta rápida. Os exemplos usam o **Selenium Lab**, o site de treino local da pasta `html/`.

<p align="center"><img src="../img/152-mapa-do-modulo.png" width="820" alt="Mapa do módulo"></p>

| Pasta | Conteúdo |
|---|---|
| `ipynb/` | os 34 notebooks + `navegador.py` (atalhos) + `cores.py` |
| `html/` | o site de treino + `servidor.py` (sobe o site e gera os PDFs de nota fiscal) |
| `python/` | scripts dos exercícios: `172-emitir_notas_fiscais.py`, `178-consulta_processos.py`, `183-envio_de_mensagens.py` |
| `spec/` | planilhas de entrada (`NotasEmitir.xlsx`, `Processos.xlsx`, `Contatos.xlsx`) e saídas geradas |
| `img/` | diagramas e prints usados nos notebooks |


---

<h2 align="left">▶️ Como rodar: </h2>

| Item | Caminho / versão |
|---|---|
| 🐍 Interpretador (`.venv`, Python 3.14.6) | `/Users/lucaspaguettipereira/Documents/GitHub/Python_Impressionador_HashtagTreinamentos/.venv/bin/python` |
| 📁 O mesmo, relativo à pasta do módulo | `../../.venv/bin/python` |
| 🧪 Selenium instalado na `.venv` | `4.52.0` |
| 🧭 `safaridriver` (já vem no macOS) | `/usr/bin/safaridriver` |
| 💻 VS Code / Jupyter | `Python: Select Interpreter` (e o kernel do notebook) → cole o caminho do interpretador acima |

```bash
# a partir da pasta do módulo
cd "Módulo 21 - Python + Selenium"
PY=../../.venv/bin/python

$PY html/servidor.py                                    # site de treino → http://localhost:8765
$PY python/172-emitir_notas_fiscais.py --headless       # exercício das notas fiscais
$PY python/178-consulta_processos.py --headless         # exercício da consulta de processos
$PY python/183-envio_de_mensagens.py --headless         # desafio de mensagens (ChatLab)
```

> Tire o `--headless` para ver o Chrome trabalhando na tela.

**🧭 Testando no Safari (Mac):**

```bash
safaridriver --enable    # só na 1ª vez (pede a senha do Mac)
                         # ou: Safari ▸ Ajustes ▸ Avançado ▸ "Mostrar recursos para desenvolvedores web"
                         #     e depois Desenvolvedor ▸ "Permitir Automação Remota"

$PY -c "from selenium import webdriver; n = webdriver.Safari(); n.get('https://www.python.org'); print(n.title); n.quit()"
```

| Safari × Chrome | Diferença |
|---|---|
| `webdriver.Safari()` | usa o `safaridriver` do sistema — não precisa baixar nada |
| Sem `--headless` | o Safari **sempre** abre a janela |
| Sem `ChromeOptions` | `prefs` de download, `--user-data-dir` e CDP (print da página inteira) são só do Chrome |
| Uma sessão por vez | não dá para abrir dois `webdriver.Safari()` ao mesmo tempo |

---

## 1️⃣ Instalação e configuração · aulas 153–154

```bash
pip install selenium      # 4.6+ já traz o Selenium Manager (baixa o chromedriver sozinho)
```

```python
from selenium import webdriver

opcoes = webdriver.ChromeOptions()
opcoes.add_argument("--headless=new")            # sem janela
opcoes.add_argument("--window-size=1366,900")    # obrigatório no headless (padrão é ~756×556)
navegador = webdriver.Chrome(options=opcoes)
```

| Opção | Efeito |
|---|---|
| `--headless=new` | roda sem janela (servidor, Colab, agendado) |
| `--window-size=L,A` | tamanho da janela |
| `--lang=pt-BR` | idioma — muda o formato de datas nos campos `date` |
| `--user-data-dir=PASTA` | perfil próprio: guarda logins/cookies (aula 181) |
| `--incognito` / `--disable-notifications` | anônimo / sem pop-up de notificações |
| `add_experimental_option("prefs", {...})` | downloads, PDF (aula 171) |
| `add_experimental_option("detach", True)` | o navegador fica aberto quando o script termina |
| `add_experimental_option("excludeSwitches", ["enable-automation"])` | remove o aviso "controlado por software" |
| **Colab:** `--no-sandbox`, `--disable-dev-shm-usage` | necessários no servidor Linux do Colab |

**Atalho do módulo (`ipynb/navegador.py`):**

```python
from navegador import abrir_navegador, pagina, PASTA_SPEC
navegador = abrir_navegador()                    # headless=, largura=, altura=, pasta_download=, perfil=
navegador.get(pagina("loja.html"))               # → http://localhost:8765/loja.html
```

---

## 2️⃣ Navegação · aula 155

| Comando | Faz |
|---|---|
| `navegador.get(url)` | abre a URL e espera carregar |
| `navegador.title` / `navegador.current_url` | título da aba / endereço atual |
| `navegador.page_source` | HTML atual (depois do JavaScript) |
| `back()` / `forward()` / `refresh()` | voltar / avançar / recarregar |
| `close()` | fecha **a aba atual** |
| `quit()` | fecha **tudo** — use sempre no fim (`try/finally`) |

---

## 3️⃣ Localizadores · aulas 156–162

<p align="center"><img src="../img/156-localizadores.png" width="760" alt="Localizadores"></p>

```python
from selenium.webdriver.common.by import By
elemento = navegador.find_element(By.ID, "titulo-loja")      # um (erro se não achar)
elementos = navegador.find_elements(By.CLASS_NAME, "preco")  # lista (vazia se não achar)
```

| `By.` | Exemplo | Observação |
|---|---|---|
| `ID` | `"titulo-loja"` | primeira escolha |
| `NAME` | `"categoria"` | comum em formulários |
| `CLASS_NAME` | `"nome-produto"` | **uma** classe — com espaço dá `InvalidSelectorException` |
| `TAG_NAME` | `"h1"` | devolve a primeira |
| `LINK_TEXT` / `PARTIAL_LINK_TEXT` | `"Emissor de Notas"` | só `<a>`, pelo texto visível |
| `CSS_SELECTOR` | `"#produto-4 .preco"` | curto e rápido |
| `XPATH` | `"//article[@data-id='2']/h3"` | o mais poderoso: texto, pai, irmãos |

**XPath em uma tabela:**

| Expressão | Significa |
|---|---|
| `//tag` | qualquer `tag` na página |
| `[@attr='v']` / `[@attr]` | filtro por atributo / tem o atributo |
| `[text()='x']` / `[contains(text(),'x')]` | texto exato / contém |
| `[contains(@class,'x')]` / `[starts-with(@id,'x')]` | atributo contém / começa com |
| `[normalize-space()='x']` | texto sem espaços nas pontas |
| `(//xpath)[n]` / `[last()]` | n-ésimo resultado / último |
| `..` / `ancestor::section` | pai / ancestral |
| `following-sibling::div` / `preceding-sibling::span` | irmãos |
| `.//h3` | **dentro do elemento atual** (sem o ponto, busca na página inteira!) |

**CSS em uma tabela:** `#id` · `.classe` · `.a.b` (duas classes) · `[attr='v']` · `[attr*='v']` (contém) · `[attr^='v']` (começa) · `pai > filho` · `ancestral descendente` · `:nth-child(n)` · `:not(...)`

**Localizadores relativos:** `locate_with(By.TAG_NAME, "button").to_right_of(caixa)` (`above`, `below`, `to_left_of`, `near`).

**Busca aninhada (aula 162):** para listas de cards, percorra cada card e busque **dentro** dele — `zip` de listas paralelas desalinha quando algum campo é opcional.

```python
for card in navegador.find_elements(By.CLASS_NAME, "produto"):
    nome = card.find_element(By.CLASS_NAME, "nome-produto").text
    antigos = card.find_elements(By.CLASS_NAME, "preco-antigo")   # opcional → lista
    preco_antigo = antigos[0].text if antigos else None
```

---

## 4️⃣ Lendo informação · aula 160

| Comando | Devolve |
|---|---|
| `.text` | texto **visível** ("" se escondido; respeita `text-transform`) |
| `.get_attribute("textContent")` | texto do HTML, mesmo escondido |
| `.get_attribute("value")` | o que está digitado num campo |
| `.get_attribute("href")` | URL completa · `get_dom_attribute("href")` = como está no HTML |
| `.get_attribute("data-id")` | atributos `data-*` |
| `.is_displayed()` / `.is_enabled()` / `.is_selected()` | visível / habilitado / marcado |
| `.tag_name` · `.size` · `.location` · `.value_of_css_property("color")` | tag, tamanho, posição, estilo |

---

## 5️⃣ Formulários · aulas 163–169

| Campo | Como preencher |
|---|---|
| texto, e-mail, senha, URL | `campo.clear(); campo.send_keys("texto")` |
| teclas especiais | `send_keys(Keys.ENTER / TAB / BACKSPACE / ARROW_DOWN ...)` |
| máscara (celular, CPF) | mande só os dígitos — a máscara formata |
| `date` / `time` / `datetime-local` | digite no formato da **tela** (`"15/03/2001"` em pt-BR) — o `value` fica ISO |
| `month` (pt-BR) | `send_keys("mar", Keys.TAB, "2026")` |
| `color` | `send_keys("#10b981")` |
| `number` | `clear()` + `send_keys("3")` ou `Keys.ARROW_UP` |
| `textarea` | `"\n"` quebra linha |
| `contenteditable` | `send_keys(...)`; leia com `.text` |
| radio | `click()` |
| checkbox | `if el.is_selected() != desejado: el.click()` |
| checkbox "estilizado" (escondido) | clique no `span`/`label` visível |
| arquivo | `send_keys(str(caminho.resolve()))` — **nunca** `click()`; vários: `"\n".join(caminhos)` |
| slider (`range`) | setas (exato) · `ActionChains` arrastando (aproximado) · JS + `dispatchEvent` (exato) |
| `datalist` | digite o valor completo |
| autocomplete | digite → **espere** a sugestão → clique nela |

```python
from selenium.webdriver.support.select import Select
caixa = Select(navegador.find_element(By.ID, "estado"))
caixa.select_by_visible_text("Pernambuco")   # ou select_by_value("PE") / select_by_index(3)
caixa.first_selected_option.text             # .options · .all_selected_options · .is_multiple
```

> Select **dependente** (cidade depois do estado): espere `EC.element_to_be_clickable` antes de escolher.

---

## 6️⃣ ActionChains · aula 173

```python
from selenium.webdriver import ActionChains
ActionChains(navegador).move_to_element(menu).pause(0.3).click(item).perform()
```

| Ação | Uso |
|---|---|
| `move_to_element` | menus que abrem com hover |
| `double_click` / `context_click` | duplo clique / botão direito |
| `click_and_hold(...).pause(s).release()` | "segure para confirmar" |
| `drag_and_drop(origem, destino)` / `drag_and_drop_by_offset` | arrastar |
| `key_down(Keys.SHIFT).send_keys("x").key_up(Keys.SHIFT)` | atalhos (`Keys.COMMAND` no Mac, `Keys.CONTROL` no Windows) |
| `scroll_to_element` / `scroll_by_amount` | rolagem |

> **Dropdown que não é `<select>`** (div/li): `Select` dá `UnexpectedTagNameException` — clique para abrir e clique na opção pelo texto.

---

## 7️⃣ Alertas · aula 174

```python
alerta = WebDriverWait(navegador, 10).until(EC.alert_is_present())
alerta.text; alerta.accept(); alerta.dismiss(); alerta.send_keys("texto")   # prompt
```

Alerta aberto e não tratado → `UnexpectedAlertPresentException`. Modal feito em HTML **não** é alerta: use `find_element`.

---

## 8️⃣ Abas e janelas · aula 175

<p align="center"><img src="../img/175-abas-e-janelas.png" width="760" alt="Abas e janelas"></p>

```python
principal = navegador.current_window_handle
abas_antes = navegador.window_handles
botao.click()
WebDriverWait(navegador, 10).until(EC.number_of_windows_to_be(len(abas_antes) + 1))
navegador.switch_to.window([h for h in navegador.window_handles if h not in abas_antes][0])
...
navegador.close()                       # fecha a aba atual
navegador.switch_to.window(principal)   # obrigatório — senão NoSuchWindowException
navegador.switch_to.new_window("tab")   # abre uma aba sua
```

---

## 9️⃣ Esperas · aula 176

<p align="center"><img src="../img/176-tipos-de-espera.png" width="760" alt="Tipos de espera"></p>

```python
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
botao = WebDriverWait(navegador, 10).until(EC.element_to_be_clickable((By.ID, "confirmar")))
```

| Condição (`EC.`) | Espera até |
|---|---|
| `presence_of_element_located` | existir no HTML |
| `visibility_of_element_located` | estar visível |
| `element_to_be_clickable` | visível e habilitado |
| `invisibility_of_element_located` | sumir (overlay de carregamento) |
| `text_to_be_present_in_element` | o texto conter algo |
| `alert_is_present` · `number_of_windows_to_be` | alerta · nº de abas |
| `url_contains` · `title_contains` | navegação |
| `frame_to_be_available_and_switch_to_it` | iframe pronto (e entra nele) |
| `any_of(c1, c2)` | qualquer uma das condições |
| `lambda nav: ...` | regra personalizada |

`time.sleep` = espera às cegas (só para pausas entre itens de lote). `implicitly_wait` = global, só para "existir" — não misture com `WebDriverWait`.

---

## 🔟 Downloads · aulas 170–172

```python
opcoes.add_experimental_option("prefs", {
    "download.default_directory": str(pasta.resolve()),   # caminho ABSOLUTO
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "plugins.always_open_pdf_externally": True,           # baixa o PDF em vez de abrir no visualizador
    "profile.default_content_setting_values.automatic_downloads": 1,
})
```

Espere o download terminar comparando a pasta antes/depois e ignorando `*.crdownload`. Leia planilhas com `dtype=str` em colunas de **código** (CPF, CNPJ, CEP, inscrição) — senão viram `float`.

---

## 1️⃣1️⃣ Prints e janela · aulas 179–180

| Comando | Faz |
|---|---|
| `save_screenshot("x.png")` | print da área visível |
| `elemento.screenshot("x.png")` | print de um elemento |
| `get_screenshot_as_png()` / `_as_base64()` | bytes / base64 |
| CDP `Page.captureScreenshot` + `captureBeyondViewport` | página inteira no Chrome (Firefox: `get_full_page_screenshot_as_file`) |
| `get_window_size()` · `set_window_size(l, a)` | tamanho (mínimo ~500 px de largura) |
| `maximize_window()` | no headless vira 800×600 — use `--window-size` |
| `mobileEmulation` | emula celular de verdade (largura, densidade, user agent) |

---

## 1️⃣2️⃣ Cookies e logins · aula 181

```python
cookies = navegador.get_cookies()                        # salvar em JSON
navegador.get(url_do_site)                               # precisa estar no domínio
for c in cookies: navegador.add_cookie(c)                # devolver
navegador.refresh()                                      # logado sem senha
```

Alternativa completa: `--user-data-dir` (perfil persistente — QR Code do WhatsApp Web). **Cookies e perfis = senha**: nunca suba para o Git.

---

## 1️⃣3️⃣ JavaScript · aula 184

| JS via `execute_script` | Uso |
|---|---|
| `return document.title` | ler qualquer coisa da página |
| `window.scrollTo(0, document.body.scrollHeight)` | rolar até o fim (scroll infinito: repetir até a altura parar de crescer) |
| `arguments[0].scrollIntoView({block:'center'})` | rolar até um elemento |
| `arguments[0].click()` | clique forçado — último recurso |
| `arguments[0].value = v; arguments[0].dispatchEvent(new Event('input', {bubbles:true}))` | definir valor exato |
| `return [...document.querySelectorAll('.post')].map(p => ({...}))` | extrair dados em massa num comando |

---

## 1️⃣4️⃣ iFrames · aula 185

```python
navegador.switch_to.frame("frame-cadastro")                    # id/name, WebElement ou índice
navegador.switch_to.frame(navegador.find_element(By.ID, "frame-termos"))   # iframe dentro de iframe
navegador.switch_to.parent_frame()                              # sobe um nível
navegador.switch_to.default_content()                           # volta à página principal
```

`NoSuchElementException` com seletor certo = suspeite de iframe.

---

## 🚨 Erros mais comuns · aula 169

| Exceção | Causa típica | Solução |
|---|---|---|
| `NoSuchElementException` | seletor errado, não carregou, iframe | DevTools, `WebDriverWait`, `switch_to.frame` |
| `ElementNotInteractableException` | escondido / tamanho zero | interagir com o elemento visível |
| `ElementClickInterceptedException` | overlay/banner por cima | esperar sumir, fechar, rolar |
| `StaleElementReferenceException` | a página recarregou | encontrar o elemento de novo |
| `TimeoutException` | condição nunca ficou verdadeira | revisar condição/timeout |
| `UnexpectedTagNameException` | `Select` em `div` | clicar para abrir + clicar na opção |
| `InvalidSelectorException` | XPath quebrado, classe com espaço | revisar sintaxe |
| `NoAlertPresentException` / `UnexpectedAlertPresentException` | alerta ausente / esquecido | `EC.alert_is_present()` / tratar o alerta |
| `NoSuchWindowException` | fechou a aba e não trocou | `switch_to.window(...)` |

---

## 🛡️ Seletores que sobrevivem a atualizações · aula 182

<p align="center"><img src="../img/182-seletores-robustos.png" width="760" alt="Seletores robustos"></p>

1. Prefira `data-testid` → `id` → `name`/`aria-label` → texto (`contains(normalize-space(), ...)`) → classes → **nunca** XPath absoluto.
2. Guarde os seletores **num lugar só** (dicionário ou Page Object).
3. Use listas de seletores com fallback e registre qual funcionou.
4. Print + e-mail quando algo quebrar.

---

## 🧭 Boas práticas e ética

| Prática | Por quê |
|---|---|
| Termos de uso e APIs oficiais primeiro | automação pode ser proibida; API é mais estável |
| Pausas em lotes | não sobrecarregar servidores |
| Senhas fora do código | variáveis de ambiente / arquivos fora do Git |
| Mensagens só com opt-in (aula 183) | LGPD + risco de banimento no WhatsApp |
| `try/except` específico + relatório | um erro não derruba o lote; você sabe o que reprocessar |
