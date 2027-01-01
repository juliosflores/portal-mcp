"""Monitor local de leitura. O histórico vive na memória até fechar a janela."""

import argparse
import asyncio
import queue
import re
import threading
import time
import tkinter as tk
from collections import deque

from mcp import Client

from portal_mcp import __version__
from portal_mcp.portal import Portal, achar_adb
from portal_mcp.servidor import criar

FUNDO, BLOCO, LINHA = "#091424", "#142840", "#2b465f"
TEXTO, CINZA, VERDE, AZUL, AMBAR = "#f4f9ff", "#aec5dc", "#55e3cb", "#8dbdff", "#ffcb86"
CONSULTAS = {
    "estado": {},
    "diagnostico": {},
    "quadros": {"segundos": 3},
    "video": {"segundos": 5},
    "testar_rede": {},
    "erros_recentes": {},
    "pronto_para_jogar": {},
}
DEMO = {
    "estado": """Conexao com o PC: Wi-Fi
Bateria: 74%, gastando bateria
Temperatura: CPU 42.0 C, GPU 39.0 C, bateria 32.0 C
Espaco: 3.4 GB livres de 6.3 GB
Wi-Fi: 5 GHz, sinal -55 dBm, 433 Mbps
Tela: ligada, Portal MCP
USB Hub: DualSense (controles e luz funcionam)
Desempenho: desligado""",
    "diagnostico": "Exemplo local. O aparelho não foi consultado.",
    "video": "Exemplo de camada de vídeo\n1280x720 em uma área de 1920x1080.",
    "testar_rede": "Exemplo de rede\nAté o roteador: média 12 ms, perda 0%.",
    "pronto_para_jogar": "Exemplo\nPronto para jogar.",
    "erros_recentes": "Exemplo de erros\nNenhum app fechou com erro.",
    "quadros": "Exemplo de apresentação\nPainel de 60 Hz e janela com 30 FPS.",
}


def interpretar(texto):
    campos = dict(linha.split(": ", 1) for linha in texto.splitlines() if ": " in linha)

    def valor(chave, padrao):
        achado = re.search(padrao, campos.get(chave, ""))
        return achado[1] if achado else None

    return {
        "Bateria": valor("Bateria", r"^(\d+)%"),
        "CPU": valor("Temperatura", r"\bCPU ([0-9]+(?:\.[0-9]+)?) C"),
        "Livre": valor("Espaco", r"^([\d.]+) GB"),
        "Sinal": valor("Wi-Fi", r"sinal (-[0-9]+) dBm"),
        "Conexão": campos.get("Conexao com o PC", "—"),
        "Tela": campos.get("Tela", "—"),
        "USB": campos.get("USB Hub", "—").split(" (")[0],
        "Desempenho": campos.get("Desempenho", "—"),
        "Sensores": campos.get("Temperatura", "—"),
    }


async def consultar(portal, nome):
    parametros = CONSULTAS[nome]
    async with Client(criar(portal)) as cliente:
        resposta = await cliente.call_tool(nome, parametros)
    if resposta.is_error:
        msg = resposta.content[0].text
        if "pausado" in msg.lower():
            raise ValueError("Pausa ativa. Retome o acesso no painel do Portal.")
        if "camada" in msg.lower() or "quadros" in msg.lower():
            raise ValueError("Sem dados suficientes. Confira se o app está visível e em reprodução.")
        raise ValueError("Consulta recusada. Confira a conexão, a autorização USB e o painel.")
    return resposta.content[0].text


class Monitor:
    def __init__(self, raiz, demo=False):
        self.raiz, self.demo = raiz, demo
        self.portal = None if demo else Portal(achar_adb())
        self.fila = queue.Queue()
        self.historico = deque(maxlen=60)
        self.auto = tk.BooleanVar(master=raiz, value=False)
        self.ocupado = False
        self.agenda = None
        self.ultimo_relatorio = None
        self.botoes = []
        self.valores = {}
        raiz.title("Portal MCP   /   Monitor local")
        raiz.configure(bg=FUNDO)
        raiz.minsize(850, 610)
        self.conteudo = tk.Frame(raiz, bg=FUNDO, padx=26, pady=18)
        self.conteudo.pack(fill="both", expand=True)
        topo = self.faixa()
        self.label(topo, "PORTAL MCP    /    " + __version__, 11, VERDE, True).pack(side="left")
        self.status = self.label(topo, "Demonstração" if demo else "Aguardando", 11, CINZA)
        self.status.pack(side="right")
        self.label(self.conteudo, "Monitor do Portal", 24, TEXTO, True).pack(anchor="w", pady=(6, 12))
        cartas = self.faixa()
        for i, (titulo, cor) in enumerate([("Bateria", VERDE), ("CPU", AMBAR), ("Livre", AZUL), ("Sinal", TEXTO)]):
            cartas.columnconfigure(i, weight=1, uniform="medida")
            caixa = tk.Frame(cartas, bg=BLOCO, padx=15, pady=12)
            caixa.grid(row=0, column=i, sticky="ew", padx=(0, 8 if i < 3 else 0))
            self.label(caixa, titulo.upper(), 10, CINZA, True).pack(anchor="w")
            self.valores[titulo] = self.label(caixa, "—", 21, cor, True)
            self.valores[titulo].pack(anchor="w")
        self.detalhes = self.label(self.conteudo, "Aguardando leitura", 11, CINZA)
        self.detalhes.pack(fill="x", pady=(12, 8))
        cabecalho = self.faixa()
        self.label(cabecalho, "CPU   /   °C", 10, AMBAR, True).pack(side="left")
        self.amostras = self.label(cabecalho, "Últimas 60 leituras", 10, CINZA)
        self.amostras.pack(side="right")
        self.grafico = tk.Canvas(self.conteudo, height=106, bg=BLOCO, highlightthickness=0)
        self.grafico.pack(fill="both", expand=True, pady=(4, 10))
        self.grafico.bind("<Configure>", lambda _: self.desenhar())
        barra = self.faixa()
        for nome, titulo in [
            ("estado", "Atualizar"),
            ("diagnostico", "Diagnóstico"),
            ("quadros", "Quadros · 3 s"),
            ("video", "Vídeo · 5 s"),
            ("testar_rede", "Rede"),
            ("erros_recentes", "Erros"),
            ("pronto_para_jogar", "Jogar"),
        ]:
            principal = nome == "estado"
            botao = tk.Button(
                barra,
                text=titulo,
                command=lambda n=nome: self.pedir(n),
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                bd=0,
                padx=14,
                pady=7,
                fg=FUNDO if principal else TEXTO,
                bg=VERDE if principal else LINHA,
                activebackground=AZUL,
                activeforeground=FUNDO,
                cursor="hand2",
            )
            botao.pack(side="left", padx=(0, 7))
            self.botoes.append(botao)
        tk.Checkbutton(
            barra,
            text="Atualizar a cada 10 s",
            variable=self.auto,
            command=self.programar,
            bg=FUNDO,
            fg=CINZA,
            selectcolor=BLOCO,
            activebackground=FUNDO,
            activeforeground=TEXTO,
            font=("Segoe UI", 10),
            bd=0,
        ).pack(side="right")
        saida = self.faixa()
        saida.pack_configure(pady=(12, 5))
        self.relatorio = tk.Text(
            saida,
            bg=BLOCO,
            fg=TEXTO,
            height=9,
            width=1,
            font=("Segoe UI", 11),
            padx=12,
            pady=9,
            bd=0,
            wrap="word",
            state="disabled",
        )
        rolagem = tk.Scrollbar(saida, command=self.relatorio.yview)
        rolagem.pack(side="right", fill="y")
        self.relatorio.configure(yscrollcommand=rolagem.set)
        self.relatorio.pack(fill="x", expand=True)
        rodape = (
            "Modo de demonstração   /   Dados fictícios"
            if demo
            else "Somente leitura   /   Histórico local temporário   /   F5 para atualizar"
        )
        self.label(self.conteudo, rodape, 10, CINZA).pack(anchor="w")
        raiz.bind("<F5>", lambda _: self.pedir("estado"))
        raiz.update_idletasks()
        raiz.minsize(max(850, raiz.winfo_reqwidth()), max(610, raiz.winfo_reqheight()))
        raiz.after(100, self.receber)
        self.pedir("estado")

    def label(self, pai, texto, tamanho, cor, forte=False):
        return tk.Label(
            pai,
            text=texto,
            bg=pai["bg"],
            fg=cor,
            font=("Segoe UI", tamanho, "bold" if forte else "normal"),
            anchor="w",
            justify="left",
            padx=0,
            pady=0,
        )

    def faixa(self):
        quadro = tk.Frame(self.conteudo, bg=FUNDO)
        quadro.pack(fill="x")
        return quadro

    def programar(self):
        if self.agenda is not None:
            self.raiz.after_cancel(self.agenda)
            self.agenda = None
        if self.auto.get() and not self.ocupado:
            self.agenda = self.raiz.after(10000, lambda: self.pedir("estado", automatica=True))

    def pedir(self, nome, automatica=False):
        if self.ocupado or nome not in CONSULTAS:
            return
        self.ocupado = True
        self.automatica = automatica
        self.programar()
        self.status.config(text="Consultando…", fg=CINZA)
        for botao in self.botoes:
            botao.config(state="disabled")

        def tarefa():
            try:
                texto = DEMO[nome] if self.demo else asyncio.run(consultar(self.portal, nome))
                self.fila.put((nome, texto, True))
            except ValueError as erro:
                self.fila.put((nome, str(erro), False))
            except Exception:
                self.fila.put((nome, "Não foi possível consultar. Confira o diagnóstico da instalação.", False))

        threading.Thread(target=tarefa, daemon=True).start()

    def receber(self):
        self.raiz.after(100, self.receber)
        try:
            nome, texto, ok = self.fila.get_nowait()
        except queue.Empty:
            return
        self.ocupado = False
        for botao in self.botoes:
            botao.config(state="normal")
        if ok:
            self.status.config(
                text=("Exemplo" if self.demo else "Leitura concluída") + "   " + time.strftime("%H:%M:%S"), fg=VERDE
            )
            if nome == "estado":
                dados = interpretar(texto)
                for chave, unidade in [("Bateria", "%"), ("CPU", " °C"), ("Livre", " GB"), ("Sinal", " dBm")]:
                    self.valores[chave].config(text=dados[chave] + unidade if dados[chave] else "—")
                self.detalhes.config(
                    text=f"{dados['Conexão']}   /   Tela {dados['Tela'][:44]}   /   USB {dados['USB']}   /   Desempenho {dados['Desempenho']}"
                )
                if dados["CPU"]:
                    self.historico.append((time.strftime("%H:%M:%S"), float(dados["CPU"])))
                    self.desenhar()
        else:
            self.auto.set(False)
            self.status.config(text="Atualização interrompida", fg=AMBAR)
            self.detalhes.config(text="Dados anteriores. Use Atualizar para consultar novamente.")
        if not ok or not self.automatica or self.ultimo_relatorio in (None, "estado"):
            self.ultimo_relatorio = nome if ok else None
            self.relatorio.config(state="normal")
            self.relatorio.delete("1.0", "end")
            self.relatorio.insert("1.0", time.strftime("%H:%M:%S") + "   /   " + nome.upper() + "\n" + texto)
            self.relatorio.config(state="disabled")
        self.programar()

    def desenhar(self):
        c = self.grafico
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if not self.historico or w < 120 or h < 80:
            c.create_text(w / 2, h / 2, text="Sem amostras", fill=CINZA)
            return
        valores = [v for _, v in self.historico]
        minimo, maximo = min(valores) - 2, max(valores) + 2
        self.amostras.config(text=f"{len(valores)} de 60   /   Última às {self.historico[-1][0]}")
        for y, v in [(12, maximo), (h - 23, minimo)]:
            c.create_text(7, y, text=f"{v:.1f}", fill=CINZA, anchor="w")
            c.create_line(52, y, w - 20, y, fill=LINHA)
        pontos = [
            (56 + i * (w - 84) / max(1, len(valores) - 1), 12 + (maximo - v) * (h - 35) / (maximo - minimo))
            for i, v in enumerate(valores)
        ]
        if len(pontos) > 1:
            c.create_line(*[n for p in pontos for n in p], fill=AMBAR, width=2)
        x, y = pontos[-1]
        c.create_oval(x - 4, y - 4, x + 4, y + 4, fill=AMBAR, outline="")
        c.create_text(53, h - 10, text=self.historico[0][0], fill=CINZA, anchor="w")
        if len(pontos) > 1:
            c.create_text(w - 20, h - 10, text=self.historico[-1][0], fill=CINZA, anchor="e")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Usar somente dados fictícios, sem acessar o ADB")
    args = parser.parse_args()
    root = tk.Tk()
    Monitor(root, args.demo)
    root.mainloop()
