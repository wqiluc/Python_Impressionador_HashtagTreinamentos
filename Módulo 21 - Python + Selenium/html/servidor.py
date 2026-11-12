"""
servidor.py — o "back-end" do Selenium Lab, o site de treino do Módulo 21.

O site inteiro é estático (arquivos .html desta pasta), com UMA exceção:
o emissor de notas fiscais precisa devolver um PDF de verdade, gerado na hora.
Por isso existe este servidorzinho em vez de abrir os .html direto pelo file://
(além disso, cookies — aula 181 — só funcionam em http://).

Como usar:
    - pelos notebooks: `navegador.py` chama `iniciar()` sozinho, em segundo plano.
    - pelo terminal:   python servidor.py   -> abre http://localhost:8765 no seu navegador.
"""

import functools
import http.server
import re
import threading
import unicodedata
import urllib.parse
from datetime import datetime
from pathlib import Path

PASTA_SITE = Path(__file__).resolve().parent
PORTA_PADRAO = 8765

_servidor = None
_contador_notas = 0
_trava_contador = threading.Lock()


# ---------------------------------------------------------------------------
# PDF mínimo, escrito à mão (sem biblioteca nenhuma) — só texto, linhas e caixas
# ---------------------------------------------------------------------------
def _texto_pdf(texto):
    """Converte texto Python para uma string literal de PDF (encoding WinAnsi/cp1252)."""
    saida = []
    for byte in str(texto).encode("cp1252", errors="replace"):
        caractere = chr(byte)
        if caractere in "()\\":
            saida.append("\\" + caractere)
        elif byte < 32 or byte > 126:
            saida.append(f"\\{byte:03o}")
        else:
            saida.append(caractere)
    return "".join(saida)


def montar_pdf(comandos, largura=595, altura=842):
    """Recebe uma lista de comandos de desenho PDF e devolve os bytes de um PDF de 1 página."""
    conteudo = "\n".join(comandos).encode("latin-1")
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {largura} {altura}] "
            f"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>"
        ).encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
        b"<< /Length %d >>\nstream\n" % len(conteudo) + conteudo + b"\nendstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    posicoes = []
    for numero, objeto in enumerate(objetos, start=1):
        posicoes.append(len(pdf))
        pdf += f"{numero} 0 obj\n".encode() + objeto + b"\nendobj\n"
    inicio_xref = len(pdf)
    pdf += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for posicao in posicoes:
        pdf += f"{posicao:010d} 00000 n \n".encode()
    pdf += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n".encode()
    return bytes(pdf)


def _texto(x, y, texto, tamanho=10, negrito=False, cor=(0.12, 0.16, 0.22)):
    fonte = "/F2" if negrito else "/F1"
    r, g, b = cor
    return f"BT {r} {g} {b} rg {fonte} {tamanho} Tf {x} {y} Td ({_texto_pdf(texto)}) Tj ET"


def _caixa(x, y, largura, altura, preenchimento=None, borda=(0.82, 0.84, 0.88)):
    comandos = []
    if preenchimento:
        r, g, b = preenchimento
        comandos.append(f"{r} {g} {b} rg {x} {y} {largura} {altura} re f")
    r, g, b = borda
    comandos.append(f"0.8 w {r} {g} {b} RG {x} {y} {largura} {altura} re S")
    return "\n".join(comandos)


def _moeda(valor):
    try:
        numero = float(str(valor).replace("R$", "").replace(".", "").replace(",", ".").strip() or 0)
    except ValueError:
        numero = 0.0
    return f"R$ {numero:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def gerar_pdf_nota(dados, numero):
    """Desenha uma NFS-e FICTÍCIA com os dados recebidos do formulário."""
    hoje = datetime.now().strftime("%d/%m/%Y %H:%M")
    codigo = f"{abs(hash((numero, dados.get('nome', '')))) % 10**8:08d}"
    c = []
    # cabeçalho
    c.append(_caixa(40, 742, 515, 70, preenchimento=(0.31, 0.27, 0.90), borda=(0.31, 0.27, 0.90)))
    c.append(_texto(56, 788, "PREFEITURA DE SELENÓPOLIS  (município fictício)", 9, cor=(0.85, 0.87, 1)))
    c.append(_texto(56, 766, "NOTA FISCAL DE SERVIÇOS ELETRÔNICA (NFS-e)", 13, True, cor=(1, 1, 1)))
    c.append(_texto(56, 750, "Selenium Lab · documento de treino, sem valor fiscal", 8, cor=(0.85, 0.87, 1)))
    c.append(_texto(445, 788, "Número da nota", 8, cor=(0.85, 0.87, 1)))
    c.append(_texto(445, 764, f"{numero:06d}", 18, True, cor=(1, 1, 1)))
    # metadados
    c.append(_caixa(40, 700, 515, 34, preenchimento=(0.96, 0.97, 1)))
    c.append(_texto(52, 721, "Data de emissão", 7, cor=(0.42, 0.45, 0.50)))
    c.append(_texto(52, 708, hoje, 10, True))
    c.append(_texto(220, 721, "Código de verificação", 7, cor=(0.42, 0.45, 0.50)))
    c.append(_texto(220, 708, codigo, 10, True))
    c.append(_texto(400, 721, "Inscrição municipal do tomador", 7, cor=(0.42, 0.45, 0.50)))
    c.append(_texto(400, 708, dados.get("inscricao", "-") or "-", 10, True))
    # prestador
    c.append(_texto(40, 680, "PRESTADOR DE SERVIÇOS", 9, True, cor=(0.31, 0.27, 0.90)))
    c.append(_caixa(40, 618, 515, 56))
    c.append(_texto(52, 656, "Selenium Lab Serviços de Automação Ltda (fictícia)", 10, True))
    c.append(_texto(52, 641, "CNPJ 00.000.000/0001-00  ·  Rua dos Seletores, 404 — Centro — Selenópolis/SL", 9))
    c.append(_texto(52, 627, "contato@seleniumlab.exemplo", 9, cor=(0.42, 0.45, 0.50)))
    # tomador
    c.append(_texto(40, 600, "TOMADOR DE SERVIÇOS", 9, True, cor=(0.31, 0.27, 0.90)))
    c.append(_caixa(40, 510, 515, 84))
    c.append(_texto(52, 576, dados.get("nome", ""), 11, True))
    c.append(_texto(52, 560, f"CPF/CNPJ: {dados.get('cnpj', '')}", 9))
    endereco = f"{dados.get('endereco', '')} — {dados.get('bairro', '')}"
    c.append(_texto(52, 545, f"Endereço: {endereco}", 9))
    c.append(_texto(52, 530, f"Município: {dados.get('municipio', '')}/{dados.get('uf', '')}   ·   CEP: {dados.get('cep', '')}", 9))
    c.append(_texto(52, 516, " ", 9))
    # discriminação
    c.append(_texto(40, 492, "DISCRIMINAÇÃO DOS SERVIÇOS", 9, True, cor=(0.31, 0.27, 0.90)))
    c.append(_caixa(40, 330, 515, 156))
    descricao = (dados.get("descricao", "") or "").replace("\r", "")
    linhas = []
    for paragrafo in descricao.split("\n"):
        palavras, atual = paragrafo.split(), ""
        for palavra in palavras:
            if len(atual) + len(palavra) + 1 > 92:
                linhas.append(atual)
                atual = palavra
            else:
                atual = f"{atual} {palavra}".strip()
        linhas.append(atual)
    for indice, linha in enumerate(linhas[:9]):
        c.append(_texto(52, 466 - indice * 15, linha, 10))
    # valores
    c.append(_texto(40, 306, "VALORES", 9, True, cor=(0.31, 0.27, 0.90)))
    c.append(_caixa(40, 240, 515, 60, preenchimento=(0.96, 0.97, 1)))
    c.append(_texto(52, 280, "Quantidade", 7, cor=(0.42, 0.45, 0.50)))
    c.append(_texto(52, 262, dados.get("quantidade", ""), 13, True))
    c.append(_texto(200, 280, "Valor unitário", 7, cor=(0.42, 0.45, 0.50)))
    c.append(_texto(200, 262, _moeda(dados.get("valor_unitario", "0")), 13, True))
    c.append(_texto(380, 280, "VALOR TOTAL DA NOTA", 7, True, cor=(0.31, 0.27, 0.90)))
    c.append(_texto(380, 260, _moeda(dados.get("valor_total", "0")), 16, True, cor=(0.31, 0.27, 0.90)))
    # rodapé
    c.append("0.8 w 0.82 0.84 0.88 RG 40 90 m 555 90 l S")
    c.append(_texto(40, 74, "Documento FICTÍCIO gerado pelo site de treino do Módulo 21 (Python + Selenium).", 8, cor=(0.42, 0.45, 0.50)))
    c.append(_texto(40, 62, "Não possui validade fiscal. Nenhum dado aqui corresponde a pessoas ou empresas reais.", 8, cor=(0.42, 0.45, 0.50)))
    return montar_pdf(c)


def _slug(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", texto).strip("_")[:40] or "cliente"


# ---------------------------------------------------------------------------
# Servidor HTTP
# ---------------------------------------------------------------------------
class ManipuladorSite(http.server.SimpleHTTPRequestHandler):
    """Serve os arquivos da pasta html/ + a rota /api/nota.pdf."""

    def log_message(self, *args):  # silencia o log de cada requisição
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path == "/api/nota.pdf":
            return self._responder_nota(url.query)
        return super().do_GET()

    def _responder_nota(self, query):
        global _contador_notas
        dados = {chave: valores[0] for chave, valores in urllib.parse.parse_qs(query).items()}
        with _trava_contador:
            _contador_notas += 1
            numero = _contador_notas
        pdf = gerar_pdf_nota(dados, numero)
        nome_arquivo = f"NFSe_{numero:04d}_{_slug(dados.get('nome', ''))}.pdf"
        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Disposition", f'inline; filename="{nome_arquivo}"')
        self.send_header("Content-Length", str(len(pdf)))
        self.end_headers()
        self.wfile.write(pdf)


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
    print(f"Selenium Lab no ar em {endereco}  (Ctrl+C para parar)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
