<h1 align="center">Web Scraping com BeautifulSoup <img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/python/python-original.svg" height="45" /></h1>

<p align="center">
<img src="https://img.shields.io/badge/Jupyter-111827?style=flat-square&logo=jupyter&logoColor=F37626" height="28"/>
<img src="https://img.shields.io/badge/Python-111827?style=flat-square&logo=python&logoColor=3776AB" height="28"/>
<img src="https://img.shields.io/badge/BeautifulSoup4-4.15-306998?style=for-the-badge&logo=python&logoColor=FFD43B" height="28" alt="BeautifulSoup4"/>
<img src="https://img.shields.io/badge/Requests-2.34-2C5BB4?style=for-the-badge&logo=python&logoColor=white" height="28" alt="Requests"/>
<img src="https://img.shields.io/badge/pandas-3.0-150458?style=for-the-badge&logo=pandas&logoColor=white" height="28" alt="pandas"/>
<img src="https://img.shields.io/badge/Aulas-186%E2%80%93193-informational?style=for-the-badge" height="28" alt="Aulas"/>
</p>

<h2 align="left">🎯 O que este guia cobre: </h2>

Cheat sheet do **Módulo 22 — Web Scraping com BeautifulSoup**: tudo o que os 8 notebooks (`ipynb/186` → `ipynb/193`) ensinam, resumido em tabelas e trechos de código para consulta rápida. Os exemplos usam o **Soup Lab**, o site de treino local da pasta `html/`.

<p align="center"><img src="../img/186-mapa-do-modulo.png" width="820" alt="Mapa do módulo"></p>

| Pasta | Conteúdo |
|---|---|
| `ipynb/` | os 8 notebooks + `laboratorio.py` (sobe o site e monta as URLs) + `cores.py` |
| `html/` | o Soup Lab + `servidor.py` (páginas com charset, erros simulados e login) |
| `python/` | scripts: `190-ranking_criptomoedas.py` e `193-livraria_lab.py` |
| `spec/` | entradas (`pagina_exemplo.html`, `lista_desejos.xlsx`) e as planilhas geradas pelos notebooks |
| `img/` | 9 diagramas + 11 prints das páginas do Soup Lab |


---

<h2 align="left">▶️ Como rodar: </h2>

| Item | Caminho / versão |
|---|---|
| 🐍 Interpretador (`.venv`, Python 3.14.6) | `/Users/lucaspaguettipereira/Documents/GitHub/Python_Impressionador_HashtagTreinamentos/.venv/bin/python` |
| 📁 O mesmo, relativo à pasta do módulo | `../../.venv/bin/python` |
| 🥣 Bibliotecas na `.venv` | `beautifulsoup4 4.15.0` · `requests 2.34.2` · `lxml 6.1.1` · `soupsieve 2.9.1` · `pandas 3.0.5` · `openpyxl 3.1.5` |
| 🤖 Só na aula 192 (seção 7) | `selenium 4.52.0` + Google Chrome |
| 💻 VS Code / Jupyter | `Python: Select Interpreter` (e o kernel do notebook) → cole o caminho do interpretador acima |

```bash
# a partir da pasta do módulo
cd "Módulo 22 - Python e WebScraping com Beautifulsoup B64"
PY=../../.venv/bin/python

$PY html/servidor.py                                  # Soup Lab → http://localhost:8766
$PY python/190-ranking_criptomoedas.py                # ranking completo (HTML + API) → spec/ranking_criptomoedas.xlsx
$PY python/190-ranking_criptomoedas.py --real         # + uma requisição ao site real, numa aba à parte
$PY python/193-livraria_lab.py                        # miniprojeto (~40 s: respeita o Crawl-delay de 1 s)
$PY python/193-livraria_lab.py --pausa 0.2 --saida spec/relatorio_hoje.xlsx
```

> Os notebooks não precisam do servidor rodando à parte: `from laboratorio import pagina` sobe o Soup Lab sozinho na primeira chamada.

| Página do Soup Lab | Aula | O que treina |
|---|---|---|
| `index.html` | 186 | primeira sopa, cartões com links |
| `noticias.html` | 187 | `find`/`find_all`, texto, atributos, links relativos |
| `vagas.html` | 188 | filtros (classes, `data-*`, texto, funções) e seletores CSS |
| `produto.html` | 189 · 192 | navegação pela árvore · JSON-LD e meta tags |
| `cripto.html` + `api/cripto.json` | 190 · 192 | classes geradas, números americanos/abreviados, lazy loading, API escondida |
| `ofertas.html` + `/erros/...` | 191 | campos faltando, status HTTP, timeout, codificação |
| `campeonato.html` · `arquivo/` · `login.html` | 192 | `read_html`, paginação, login com token |
| `livraria/` | 193 | miniprojeto: 3 páginas de vitrine + 35 páginas de livro (uma dá 404 de propósito) |

---

## 1️⃣ Como funciona · aula 186

<p align="center"><img src="../img/186-como-funciona.png" width="760" alt="Como funciona"></p>

```bash
pip install beautifulsoup4 requests lxml
```

```python
import requests
from bs4 import BeautifulSoup

resposta = requests.get(url, headers={"User-Agent": "..."}, timeout=10)
resposta.raise_for_status()                         # para na hora se for 4xx/5xx
sopa = BeautifulSoup(resposta.text, "html.parser")  # ou resposta.content (bytes: o BS4 descobre a codificação)

with open("spec/pagina_exemplo.html", encoding="utf-8") as arquivo:   # HTML salvo no computador
    sopa_local = BeautifulSoup(arquivo, "html.parser")
```

| Tipo de objeto | O que é | Exemplo |
|---|---|---|
| `BeautifulSoup` | o documento inteiro | `sopa` |
| `Tag` | uma tag | `sopa.h1` |
| `NavigableString` | um texto | `sopa.h1.string` |
| `Comment` | um comentário `<!-- -->` (o `get_text()` ignora) | `$<!-- -->0.12` → `"$0.12"` |

| Parser | Instalação | Quando usar |
|---|---|---|
| `"html.parser"` | já vem no Python | padrão do módulo — sem dependências |
| `"lxml"` | `pip install lxml` | um pouco mais rápido (10–30% no Soup Lab) e corrige melhor HTML quebrado |
| `"html5lib"` | `pip install html5lib` | imita o navegador; o mais lento (não instalado → `FeatureNotFound`) |

| BeautifulSoup | Selenium |
|---|---|
| lê HTML (não acessa a internet sozinho) | controla um navegador de verdade |
| não roda JavaScript | roda JavaScript, clica, rola, preenche |
| rápido e leve | lento e pesado |
| raspar páginas e tabelas | interagir com páginas dinâmicas |

---

## 2️⃣ Pegando informações · aula 187

<p align="center"><img src="../img/187-anatomia-da-tag.png" width="760" alt="Anatomia de uma tag"></p>

| Comando | Devolve |
|---|---|
| `sopa.find("article", class_="noticia")` | a **1ª** tag (ou `None`) |
| `sopa.find_all("article", class_="noticia")` | **lista** (vazia se não achar) |
| `tag.name` · `tag.attrs` | nome · dicionário de atributos |
| `tag["href"]` · `tag.get("href")` | valor (`KeyError` se faltar) · valor ou `None` |
| `tag["class"]` | **lista**: `["noticia", "destaque"]` |
| `tag.text` · `tag.get_text(" ", strip=True)` | todo o texto · com separador e sem espaços sobrando |
| `tag.string` | o texto **só se** a tag tiver um único filho (senão `None`) |
| `sopa.title.string` · `sopa.h1` | atalhos: a 1ª tag com aquele nome |

```python
from urllib.parse import urljoin

link_absoluto = urljoin(resposta.url, tag["href"])   # "noticia.html?id=101" → "http://localhost:8766/noticia.html?id=101"
data = tag.find("time")["datetime"]                  # prefira o atributo legível por máquina ao texto da tela
```

> 💡 `get_text(strip=True)` cola pedaços (`"Atualizado em11/12/2026"`). Use `get_text(" ", strip=True)`.

---

## 3️⃣ Regras de busca · aula 188

<p align="center"><img src="../img/188-regras-de-busca.png" width="760" alt="Regras de busca"></p>

```python
sopa.find_all(name, attrs, recursive, string, limit, **kwargs)
```

| Filtro | Exemplo |
|---|---|
| nome / lista de nomes | `find_all("h3")` · `find_all(["h3", "h4"])` |
| `id` / `class_` | `find(id="total-vagas")` · `find_all("div", class_="vaga")` |
| várias classes | `class_="vaga"` casa com `"vaga destaque remoto"`; para exigir todas: `select("div.vaga.remoto")` |
| atributos com hífen | `find_all(attrs={"data-nivel": "Pleno"})` |
| tem o atributo? | `find_all(attrs={"data-salario": True})` |
| regex | `find_all(href=re.compile(r"vaga\.html\?id=\d+"))` |
| texto | `find_all(string="Remoto")` · `find(string=re.compile("Python")).parent` |
| função | `find_all(lambda tag: tag.name == "div" and "encerrada" not in tag.get("class", []))` |
| quantidade / profundidade | `find_all("li", limit=3)` · `find_all("li", recursive=False)` |

> Filtros diferentes juntos = **E** · lista dentro de um filtro = **OU**.

| Seletor CSS (`select` → lista · `select_one` → 1º ou `None`) | Significa |
|---|---|
| `div.vaga` · `#total-vagas` · `div.vaga.remoto` | tag + classe · id · as duas classes |
| `div.vaga:not(.encerrada)` | sem a classe |
| `ul.tecnologias > li` · `div.vaga li` | filho direto · descendente |
| `[data-salario]` · `a[href^="vaga.html"]` · `a[href$=".pdf"]` · `[class*="esq"]` | tem o atributo · começa com · termina com · contém |
| `li:nth-of-type(2)` · `li:first-child` | posição |
| `p:-soup-contains("Atualizado")` | contém o texto (extensão do soupsieve) |

| `find` / `find_all` | `select` / `select_one` |
|---|---|
| filtros com regex e funções | sintaxe curta, igual ao DevTools e ao Selenium |
| bom para lógica complexa | bom para estrutura (filho, irmão, `:not`) |

---

## 4️⃣ Parents e contents · aula 189

<p align="center"><img src="../img/189-arvore-genealogica.png" width="760" alt="Árvore genealógica"></p>

| Direção | Propriedade (1 passo, inclui textos) | Método (com filtro, só tags) |
|---|---|---|
| ⬇️ filhos | `.contents` (lista) · `.children` (iterador) | `find(...)` · `find_all(..., recursive=False)` |
| ⬇️ descendentes | `.descendants` | `find_all(...)` |
| ⬆️ pai / ancestrais | `.parent` · `.parents` | `find_parent(...)` · `find_parents(...)` |
| ↔️ irmãos | `.next_sibling` · `.previous_sibling` | `find_next_sibling(...)` · `find_previous_sibling(...)` |
| ⏩ no documento | `.next_element` · `.previous_element` | `find_next(...)` · `find_all_next(...)` |
| 🧵 textos | `.string` · `.strings` · `.stripped_strings` | — |

```python
ficha = {th.get_text(strip=True): th.find_next_sibling("td").get_text(strip=True)
         for th in sopa.select("table.ficha th")}                       # tabela rótulo → valor

dimensoes = dict(zip([dt.text for dt in dl.find_all("dt")], [dd.text for dd in dl.find_all("dd")]))
caminho = [li.get_text(strip=True) for li in sopa.select("nav.breadcrumb li")]
cartao = sopa.find(string=re.compile("bateria")).find_parent("div", class_="avaliacao-cliente")   # do texto até o cartão
```

> ⚠️ `.next_sibling` costuma ser um `"\n"` (a quebra de linha entre as tags). Os métodos `find_*` pulam esses textos.

---

## 5️⃣ Sites reais · aula 190

<p align="center"><img src="../img/190-carregamento-preguicoso.png" width="760" alt="Lazy loading"></p>

| Problema | Solução |
|---|---|
| classes geradas (`sc-4984dd93-0 kKpPOn`) | ancorar em estrutura, **texto do cabeçalho**, classes com significado e `data-*` |
| colunas podem mudar de lugar | `indice = {th.get_text(strip=True): i for i, th in enumerate(thead.find_all("th"))}` |
| `$67,412.08` (formato americano) | `float(texto.replace("$", "").replace(",", ""))` |
| `$1.33T` · `19.79M BTC` (abreviado) | dicionário `{"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}` |
| sinal só no ícone | `-valor if celula.find(class_="icone-baixa") else valor` |
| linhas esqueleto (lazy loading) | contar células por linha; completar pela API (192) ou Selenium (192) |
| site real muda sem avisar | `try/except` em volta da extração; usar a API oficial para uso recorrente |

```python
from collections import Counter
Counter(len(linha.find_all("td")) for linha in tabela.tbody.find_all("tr"))   # {10: 10, 5: 10} → metade é esqueleto
```

---

## 6️⃣ Tratando erros · aula 191

<p align="center"><img src="../img/191-mapa-de-erros.png" width="760" alt="Mapa de erros"></p>

| Status | Significa | O que fazer |
|---|---|---|
| `200` | ok | raspar |
| `403` | bloqueado (ex.: sem `User-Agent`) | identificar-se com `headers` |
| `404` | não existe | registrar e seguir |
| `429` | muitas requisições | esperar (`Retry-After`) e tentar de novo |
| `503` | servidor sobrecarregado | tentar de novo com espera crescente |

```python
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

estrategia = Retry(total=4, backoff_factor=0.3, status_forcelist=[429, 500, 502, 503, 504],
                   respect_retry_after_header=True, allowed_methods=["GET"])
sessao = requests.Session()
sessao.headers.update({"User-Agent": "Mozilla/5.0 ..."})
sessao.mount("http://", HTTPAdapter(max_retries=estrategia))
sessao.mount("https://", HTTPAdapter(max_retries=estrategia))

try:
    resposta = sessao.get(url, timeout=(3, 10))     # (conectar, ler)
    resposta.raise_for_status()
except requests.Timeout:
    ...
except requests.HTTPError as erro:
    print(erro.response.status_code)
```

```python
def texto(elemento, seletor, padrao=None):           # extração segura: valor padrão em vez de AttributeError
    achado = elemento.select_one(seletor)
    return achado.get_text(" ", strip=True) if achado else padrao

texto(cartao, "h3.nome, h4.titulo-produto")          # vírgula = alternativas de layout
```

| Codificação | Quando |
|---|---|
| `resposta.encoding` | o que o servidor declarou (sem `charset` em `text/html`, o requests chuta ISO-8859-1 → `Ã§Ã£`) |
| `resposta.encoding = resposta.apparent_encoding` | não sabe a codificação: o requests adivinha pelos bytes |
| `BeautifulSoup(resposta.content, ...)` | passa os bytes e deixa o BS4 descobrir (lê o `<meta charset>`) |

---

## 7️⃣ Outras técnicas · aula 192

<p align="center"><img src="../img/192-qual-tecnica.png" width="760" alt="Qual técnica usar"></p>

| Situação | Técnica |
|---|---|
| `<table>` simples | `pd.read_html(StringIO(resposta.text), attrs={"id": "classificacao"})` · `match="Gols"` |
| várias páginas | loop: raspar → `sopa.select_one("a.proxima")` → `urljoin` → até não haver "Próxima" |
| dados por JavaScript | aba **Network** do DevTools → `requests.get(".../api/cripto.json").json()` |
| produto, artigo, receita | `json.loads(sopa.find("script", type="application/ld+json").string)` · `sopa.find("meta", property="og:title")["content"]` |
| login | `Session` → ler o `<form>` (com o token escondido) → `sessao.post(action, data=campos)` |
| JavaScript pesado | Selenium carrega e rola → `BeautifulSoup(navegador.page_source, "html.parser")` |
| sempre | `robots.txt` + pausas |

```python
campos = {campo["name"]: campo.get("value", "") for campo in formulario.find_all("input") if campo.get("name")}
campos["usuario"], campos["senha"] = "aluno", os.getenv("SOUP_LAB_SENHA", "soup123")   # senha fora do código
logado = sessao.post(urljoin(resposta.url, formulario["action"]), data=campos, timeout=10)
```

```python
from urllib.robotparser import RobotFileParser

regras = RobotFileParser("http://localhost:8766/robots.txt")
regras.read()
regras.can_fetch("SoupLabBot", url)     # True / False
regras.crawl_delay("SoupLabBot")        # segundos de pausa pedidos (ou None)
```

---

## 8️⃣ Miniprojeto · aula 193

<p align="center"><img src="../img/193-fluxo-miniprojeto.png" width="760" alt="Fluxo do miniprojeto"></p>

| Passo | Técnica | Aula |
|---|---|---|
| 1 · Preparar | `RobotFileParser` + `Session` com `User-Agent` honesto | 192 |
| 2 · Card → dict | `select_one`, atributo `title`, estrelas e estoque lidos da **classe** | 187–188 |
| 3 · Paginação | seguir `a.proxima` + `time.sleep(pausa)` | 192 |
| 4 · Cada livro | ficha `th` → `td`, regex no estoque, `try/except` por livro | 189 · 191 |
| 5 · Catálogo | `merge(how="left")` + conferências entre fontes (vitrine × ficha, categorias) | — |
| 6 · Análises | `groupby().agg(...)`, `Int64` para inteiros com vazio | — |
| 7 · Desejos | `merge` com `spec/lista_desejos.xlsx` → ✅ Comprar · ⏳ Aguardar · ⛔ Esgotado · ❓ Não encontrado | — |
| 8 · Excel | `ExcelWriter` com 4 abas + larguras ajustadas | — |

---

## 🚨 Erros mais comuns

| Erro | Causa provável | Solução |
|---|---|---|
| `AttributeError: 'NoneType' object has no attribute ...` | o `find` não achou nada | conferir o seletor; `if tag:` ou função segura |
| `KeyError: 'href'` | o atributo não existe naquela tag | `tag.get("href")` |
| `SyntaxError` ao usar `class=` | `class` é palavra reservada do Python | `class_=` ou `attrs={"class": ...}` |
| lista vazia, mas o dado aparece no navegador | o conteúdo vem por JavaScript | API escondida ou Selenium (aula 192) |
| `Ã§Ã£` no lugar de acentos | servidor sem `charset` | `resposta.content` ou `apparent_encoding` |
| `403 Forbidden` | sem `User-Agent` de navegador | `headers={"User-Agent": ...}` |
| `ValueError: could not convert string to float` | `"Consulte"`, `"R$ 1.299,90"` | conversão protegida com `try/except` |
| `FeatureNotFound` | parser não instalado | `pip install lxml` (ou use `"html.parser"`) |
| `FileNotFoundError` no `read_html` | passou o HTML como texto (o pandas 3 trata como caminho de arquivo) | `pd.read_html(StringIO(html))` |
| código quebrou do nada num site real | o site mudou classes/estrutura | inspecionar de novo (F12) e ajustar os seletores |

---

## 🧭 Boas práticas e ética

| Prática | Por quê |
|---|---|
| API oficial primeiro | mais estável e permitida; raspagem é o plano B |
| Ler os termos de uso e o `robots.txt` | o site diz o que pode e o ritmo que aceita |
| Pausas (`time.sleep`) e uma `Session` | não sobrecarregar o servidor; reaproveitar a conexão |
| `User-Agent` honesto em robôs próprios | quem administra o site sabe quem está acessando |
| `timeout` sempre | um site travado não trava o seu programa |
| Erros registrados, não engolidos | um `None` pode ser normal… ou o site ter mudado |
| Dados pessoais só com base legal (LGPD) | dado público não é dado livre |
| Senhas fora do código | variáveis de ambiente / arquivos fora do Git |
