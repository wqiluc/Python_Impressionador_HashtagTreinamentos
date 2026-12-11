"""
servidor.py — o "back-end" do Soup Lab, o site de treino do Módulo 22 (BeautifulSoup).

Quase tudo no site é estático (arquivos .html desta pasta). O servidor existe por três motivos:
    1. servir as páginas por http:// com o cabeçalho `charset=utf-8` (o `requests` depende dele
       para decodificar os acentos — aula 191 mostra o que acontece quando ele falta);
    2. simular os ERROS que aparecem na raspagem de sites reais (aula 191):
       página lenta, instável (503), bloqueada para robôs (403), limite de acessos (429)...;
    3. ter um LOGIN de verdade, com token escondido e cookie de sessão (aula 192).

Rotas especiais (todo o resto é arquivo estático):
    /erros/instavel?chave=X&falhas=N   -> 503 nas N primeiras tentativas de cada chave, depois 200
    /erros/lento?segundos=S            -> espera S segundos (máx. 10) antes de responder
    /erros/protegido                   -> 403 se o User-Agent for o padrão do requests (ou vazio)
    /erros/limite?chave=X              -> 429 (com Retry-After) na 1ª tentativa de cada chave
    /erros/sem-charset                 -> HTML em UTF-8 SEM charset no cabeçalho (acentos quebram)
    /login.html (GET)                  -> formulário com um token escondido, novo a cada acesso
    /login (POST)                      -> confere usuário/senha/token e grava o cookie de sessão
    /assinantes.html                   -> só abre com o cookie de sessão; sem ele, volta ao login

Como usar:
    - pelos notebooks: `laboratorio.py` chama `iniciar()` sozinho, em segundo plano.
    - pelo terminal:   python servidor.py   -> Soup Lab em http://localhost:8766
"""

import functools
import http.server
import secrets
import threading
import time
import urllib.parse
from http.cookies import SimpleCookie
from pathlib import Path

PASTA_SITE = Path(__file__).resolve().parent
PORTA_PADRAO = 8766  # o Selenium Lab (módulo 21) usa a 8765 — assim os dois podem rodar juntos

USUARIO_LAB = "aluno"
SENHA_LAB = "soup123"

_servidor = None
_trava = threading.Lock()
_tentativas = {}          # contador por (rota, chave) para as rotas de erro
_tokens_login = set()     # tokens escondidos já entregues no formulário de login
_sessoes = set()          # cookies de sessão válidos


def _pagina_simples(titulo, corpo, codigo=""):
    """HTML mínimo usado pelas rotas dinâmicas (erros e respostas simples)."""
    selo = f'<p class="codigo-http">HTTP {codigo}</p>' if codigo else ""
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <title>{titulo} · Soup Lab</title>
  <link rel="stylesheet" href="/estilo.css">
</head>
<body>
  <main class="container pagina-erro">
    {selo}
    <h1 id="titulo">{titulo}</h1>
    {corpo}
    <p><a href="/index.html">← Voltar ao início do Soup Lab</a></p>
  </main>
</body>
</html>
"""


class ManipuladorSite(http.server.SimpleHTTPRequestHandler):
    server_version = "SoupLab/1.0"
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".txt": "text/plain; charset=utf-8",
        ".svg": "image/svg+xml",
    }

    def log_message(self, formato, *args):  # silencia o log de cada acesso (polui os notebooks)
        pass

    def send_error(self, code, message=None, explain=None):
        """Troca a página de erro padrão (em inglês) por uma no visual do Soup Lab."""
        titulo, explicacao = {
            404: ("Página não encontrada", "O endereço pedido não existe no Soup Lab."),
            405: ("Método não permitido", "Esta página não aceita esse tipo de requisição."),
        }.get(code, ("Erro no servidor", message or "Algo deu errado."))
        self._responder(code, _pagina_simples(titulo, f"<p>{explicacao}</p>", code))

    # ------------------------------------------------------------------ utilidades
    def _responder(self, status, corpo, tipo="text/html; charset=utf-8", cabecalhos=None):
        dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        for nome, valor in (cabecalhos or {}).items():
            self.send_header(nome, valor)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(dados)

    def _redirecionar(self, destino, cabecalhos=None):
        self._responder(303, "", cabecalhos={"Location": destino, **(cabecalhos or {})})

    def _contar(self, rota, chave):
        with _trava:
            _tentativas[(rota, chave)] = _tentativas.get((rota, chave), 0) + 1
            return _tentativas[(rota, chave)]

    def _logado(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        return "sessao_lab" in cookie and cookie["sessao_lab"].value in _sessoes

    # ------------------------------------------------------------------ GET
    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        parametros = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        rota_especial = self.ROTAS_GET.get(url.path)
        if rota_especial:
            return rota_especial(self, url.path, parametros)
        if url.path == "/assinantes.html" and not self._logado():
            return self._redirecionar("/login.html")
        return super().do_GET()  # arquivo estático da pasta html/

    def _rota_instavel(self, rota, parametros):
        falhas = int(parametros.get("falhas", 2))
        tentativa = self._contar(rota, parametros.get("chave", "padrao"))
        if tentativa <= falhas:
            return self._responder(503, _pagina_simples(
                "Serviço temporariamente indisponível",
                f"<p>O servidor está sobrecarregado. Tente de novo em instantes. (tentativa {tentativa})</p>", 503))
        return self._responder(200, _pagina_simples(
            "Relatório diário", f'<p id="resultado">Página carregada na tentativa {tentativa}.</p>'))

    def _rota_lenta(self, rota, parametros):
        segundos = min(float(parametros.get("segundos", 3)), 10)
        time.sleep(segundos)
        return self._responder(200, _pagina_simples(
            "Página lenta", f'<p id="resultado">Respondi depois de {segundos:g} segundos.</p>'))

    def _rota_protegida(self, rota, parametros):
        agente = self.headers.get("User-Agent", "")
        if not agente or "python-requests" in agente.lower():
            return self._responder(403, _pagina_simples(
                "Acesso negado",
                "<p>Robôs sem identificação não são bem-vindos. Envie um <code>User-Agent</code>.</p>", 403))
        return self._responder(200, _pagina_simples(
            "Cotação do dia",
            '<p>Dólar Lab: <span id="cotacao">R$ 5,4321</span> <small>(valor fictício)</small></p>'))

    def _rota_limite(self, rota, parametros):
        tentativa = self._contar(rota, parametros.get("chave", "padrao"))
        if tentativa == 1:
            return self._responder(429, _pagina_simples(
                "Muitas requisições", "<p>Calma! Espere um pouco antes de tentar de novo.</p>", 429),
                cabecalhos={"Retry-After": "1"})
        return self._responder(200, _pagina_simples(
            "Dados liberados", f'<p id="resultado">Acesso liberado na tentativa {tentativa}.</p>'))

    def _rota_sem_charset(self, rota, parametros):
        corpo = _pagina_simples(
            "Programação em ação",
            '<p id="frase">Atenção: informações, ações e opções com acentuação — ç, ã, é, ô!</p>')
        return self._responder(200, corpo, tipo="text/html")  # <- sem "; charset=utf-8" de propósito

    def _rota_login(self, rota, parametros):
        token = secrets.token_hex(8)
        with _trava:
            _tokens_login.add(token)
        mensagem = ('<p class="alerta-erro" id="mensagem">Usuário, senha ou token inválidos.</p>'
                    if parametros.get("erro") else "")
        modelo = (PASTA_SITE / "login.html").read_text(encoding="utf-8")
        return self._responder(200, modelo.replace("{{TOKEN}}", token).replace("{{MENSAGEM}}", mensagem))

    ROTAS_GET = {
        "/erros/instavel": _rota_instavel,
        "/erros/lento": _rota_lenta,
        "/erros/protegido": _rota_protegida,
        "/erros/limite": _rota_limite,
        "/erros/sem-charset": _rota_sem_charset,
        "/login.html": _rota_login,
    }

    # ------------------------------------------------------------------ POST
    def do_POST(self):
        rota = urllib.parse.urlsplit(self.path).path
        tamanho = int(self.headers.get("Content-Length", 0))
        formulario = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(tamanho).decode("utf-8")).items()}

        if rota == "/login":
            with _trava:
                token_ok = formulario.get("token") in _tokens_login
                _tokens_login.discard(formulario.get("token"))  # cada token vale para UMA tentativa
            if token_ok and formulario.get("usuario") == USUARIO_LAB and formulario.get("senha") == SENHA_LAB:
                sessao = secrets.token_hex(16)
                with _trava:
                    _sessoes.add(sessao)
                return self._redirecionar("/assinantes.html", {
                    "Set-Cookie": f"sessao_lab={sessao}; Path=/; HttpOnly; SameSite=Lax"})
            return self._redirecionar("/login.html?erro=1")

        self._responder(405, _pagina_simples("Método não permitido", "<p>Use GET nesta página.</p>", 405))


def iniciar(porta=PORTA_PADRAO):
    """Sobe o servidor em segundo plano (uma vez só) e devolve a URL base do site."""
    global _servidor
    if _servidor is None:
        manipulador = functools.partial(ManipuladorSite, directory=str(PASTA_SITE))
        try:
            _servidor = http.server.ThreadingHTTPServer(("localhost", porta), manipulador)
        except OSError:  # porta ocupada (ex.: outro notebook com o site no ar) -> o SO escolhe outra
            _servidor = http.server.ThreadingHTTPServer(("localhost", 0), manipulador)
        threading.Thread(target=_servidor.serve_forever, daemon=True).start()
    return f"http://localhost:{_servidor.server_port}"


if __name__ == "__main__":
    endereco = iniciar()
    print(f"Soup Lab no ar em {endereco}  (Ctrl+C para parar)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
