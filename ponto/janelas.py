"""Janelas na tela (tkinter): pergunta do art. 70, credenciais e resumo final."""
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from .util import RODAPE, br

FONTE = ("Segoe UI", 11)


def _janela(titulo):
    root = tk.Tk()
    root.title(titulo)
    root.attributes("-topmost", True)
    root.resizable(False, False)
    return root


def _rodape(root):
    tk.Label(root, text=RODAPE, font=("Segoe UI", 8), fg="#777").pack(side="bottom", pady=(6, 6))


def _centralizar(root):
    root.update_idletasks()
    w, h = root.winfo_width(), root.winfo_height()
    x = (root.winfo_screenwidth() - w) // 2
    y = (root.winfo_screenheight() - h) // 3
    root.geometry(f"+{x}+{y}")


def perguntar_art70(data_falta, alerta_feriado: bool, prazo: datetime, usados_ano: int):
    """Devolve 'sim', 'nao' ou None (sem resposta até o prazo)."""
    resposta = {"v": None}
    root = _janela("Bot do Ponto: falta no dia útil anterior")
    frm = tk.Frame(root, padx=24, pady=18)
    frm.pack()
    tk.Label(frm, text=f"Foi registrada falta em {br(data_falta)}.", font=("Segoe UI", 12, "bold")).pack(anchor="w")
    tk.Label(frm, text="Deseja pedir o abono pelo art. 70 da LC 56/2004 (motivo particular relevante)?",
             font=FONTE, wraplength=460, justify="left").pack(anchor="w", pady=(8, 4))
    tk.Label(frm, text=f"Abonos pelo art. 70 já usados no ano: {usados_ano} de 6 (máximo 1 por mês).",
             font=FONTE, fg="#444").pack(anchor="w")
    if alerta_feriado:
        tk.Label(frm, text=("Atenção: a falta é véspera ou dia seguinte a feriado ou ponto facultativo. "
                            "O Decreto 10.317/2022 exige comprovação robusta nesses casos. "
                            "Sem resposta, o bot pedirá desconto no banco de horas."),
                 font=FONTE, fg="#A32D2D", wraplength=460, justify="left").pack(anchor="w", pady=(8, 0))
    else:
        tk.Label(frm, text="Sem resposta até o prazo, o bot pedirá o abono pelo art. 70.",
                 font=FONTE, fg="#444").pack(anchor="w", pady=(8, 0))
    lbl = tk.Label(frm, font=FONTE, fg="#185FA5")
    lbl.pack(anchor="w", pady=(6, 10))
    bts = tk.Frame(frm)
    bts.pack()

    def escolher(v):
        resposta["v"] = v
        root.destroy()

    ttk.Button(bts, text="Sim, usar o art. 70", command=lambda: escolher("sim")).pack(side="left", padx=6)
    ttk.Button(bts, text="Não, descontar do banco de horas", command=lambda: escolher("nao")).pack(side="left", padx=6)
    _rodape(root)
    root.protocol("WM_DELETE_WINDOW", lambda: None)  # obriga a escolher um botão

    def tique():
        falta = (prazo - datetime.now()).total_seconds()
        if falta <= 0:
            root.destroy()
            return
        h, r = divmod(int(falta), 3600)
        lbl.config(text=f"Prazo para responder: {prazo:%H:%M} (faltam {h}h{r // 60:02d}min)")
        root.after(20000, tique)

    tique()
    _centralizar(root)
    root.mainloop()
    return resposta["v"]


def perguntar_opcoes(titulo, cabecalho, mensagem, opcoes, prazo: datetime, sem_resposta: str):
    """Janela com várias opções (lista de (chave, rótulo)). Devolve a chave escolhida ou None
    se o prazo acabar sem resposta. sem_resposta é o texto que explica o que acontece nesse caso."""
    resposta = {"v": None}
    root = _janela(titulo)
    frm = tk.Frame(root, padx=24, pady=18)
    frm.pack()
    tk.Label(frm, text=cabecalho, font=("Segoe UI", 12, "bold"), wraplength=520, justify="left").pack(anchor="w")
    tk.Label(frm, text=mensagem, font=FONTE, wraplength=520, justify="left").pack(anchor="w", pady=(8, 4))
    tk.Label(frm, text=sem_resposta, font=FONTE, fg="#444", wraplength=520, justify="left").pack(anchor="w", pady=(4, 0))
    lbl = tk.Label(frm, font=FONTE, fg="#185FA5")
    lbl.pack(anchor="w", pady=(6, 10))

    def escolher(v):
        resposta["v"] = v
        root.destroy()

    for chave, rotulo in opcoes:
        ttk.Button(frm, text=rotulo, command=lambda c=chave: escolher(c)).pack(fill="x", pady=3)
    _rodape(root)
    root.protocol("WM_DELETE_WINDOW", lambda: None)  # obriga a escolher um botão ou esperar o prazo

    def tique():
        falta = (prazo - datetime.now()).total_seconds()
        if falta <= 0:
            root.destroy()
            return
        h, r = divmod(int(falta), 3600)
        lbl.config(text=f"Prazo para responder: {prazo:%H:%M} (faltam {h}h{r // 60:02d}min)")
        root.after(20000, tique)

    tique()
    _centralizar(root)
    root.mainloop()
    return resposta["v"]


def pedir_credenciais():
    """Primeira configuração: devolve dict ou None se cancelado."""
    dados = {}
    root = _janela("Bot do Ponto: configuração de acesso")
    frm = tk.Frame(root, padx=24, pady=18)
    frm.pack()
    tk.Label(frm, text="Os dados ficam guardados no Gerenciador de Credenciais do Windows.",
             font=FONTE, wraplength=420, justify="left").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
    campos = [("esv_usuario", "e-Servidor: usuário (CPF)", False), ("esv_senha", "e-Servidor: senha", True),
              ("doc_email", "1Doc: e-mail", False), ("doc_senha", "1Doc: senha", True)]
    ents = {}
    for i, (k, rot, oculto) in enumerate(campos, 1):
        tk.Label(frm, text=rot, font=FONTE).grid(row=i, column=0, sticky="w", pady=3)
        e = ttk.Entry(frm, width=32, show="•" if oculto else "")
        e.grid(row=i, column=1, pady=3)
        ents[k] = e
    erro = tk.Label(frm, text="", fg="#A32D2D", font=FONTE)
    erro.grid(row=6, column=0, columnspan=2)

    def salvar():
        v = {k: e.get().strip() for k, e in ents.items()}
        if not all(v.values()):
            erro.config(text="Preencha todos os campos.")
            return
        dados.update(v)
        root.destroy()

    ttk.Button(frm, text="Salvar", command=salvar).grid(row=7, column=0, columnspan=2, pady=(10, 0))
    _rodape(root)
    _centralizar(root)
    root.mainloop()
    return dados or None


def resumo(linhas, titulo="Bot do Ponto: resumo da execução", fechar_em_min=180):
    root = _janela(titulo)
    frm = tk.Frame(root, padx=20, pady=14)
    frm.pack(fill="both")
    txt = tk.Text(frm, width=90, height=min(24, max(6, len(linhas) + 2)), font=("Segoe UI", 10), wrap="word")
    txt.insert("1.0", "\n".join(linhas))
    txt.config(state="disabled")
    txt.pack()
    ttk.Button(frm, text="OK", command=root.destroy).pack(pady=(10, 0))
    _rodape(root)
    root.after(fechar_em_min * 60 * 1000, root.destroy)
    _centralizar(root)
    root.mainloop()
