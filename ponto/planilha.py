"""Excel de justificativas: um arquivo por ano (Justificativas_AAAA.xlsx), na pasta Justificativas.

Até nov/2026 o bot gravava um arquivo por período (16 a 15). Na primeira execução da versão
anual, migrar() junta esses arquivos no arquivo do ano e os move para a subpasta "antigas".
"""
import re
import shutil
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .util import RODAPE, br

COLUNAS = [
    ("Data", 12), ("Dia", 6), ("Ocorrência", 16), ("Marcações", 14), ("Minutos", 9),
    ("Assunto", 15), ("Modelo", 8), ("Texto do protocolo", 70), ("Protocolo", 16), ("Código", 22),
    ("Data do protocolo", 17), ("Situação", 22), ("Última conferência", 17), ("Observação", 60),
    ("Chave", 26), ("Desconto pelo saldo", 12), ("Minutos noturnos", 11),
]
COL_CHAVE = 15
DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
NOMES_TIPO = {"batida_unica": "Batida não registrada", "compensado": "Compensado no dia",
              "desconto": "Desconto BH", "credito": "Crédito BH", "falta": "Falta (desconto BH)",
              "art70": "Falta (art. 70)", "marcacao_invalida": "Marcação inválida"}
RE_ANTIGO = re.compile(r"^Justificativas_(\d\d)-(\d\d)-(\d{4})_a_\d\d-\d\d-\d{4}\.xlsx$")
RE_ANUAL = re.compile(r"^Justificativas_\d{4}\.xlsx$")


def arquivo_do_ano(pasta: Path, d: date) -> Path:
    return pasta / f"Justificativas_{d.year}.xlsx"


def _novo(caminho: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Justificativas"
    for i, (nome, larg) in enumerate(COLUNAS, 1):
        c = ws.cell(row=1, column=i, value=nome)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
        c.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = larg
    ws.freeze_panes = "A2"
    ws.oddFooter.center.text = RODAPE
    ws.column_dimensions[get_column_letter(COL_CHAVE)].hidden = True
    wb.save(caminho)


def _garantir_cabecalho(ws):
    """Arquivos criados antes da coluna "Minutos noturnos" ganham o título da coluna nova."""
    for i, (nome, larg) in enumerate(COLUNAS, 1):
        if ws.cell(row=1, column=i).value != nome:
            c = ws.cell(row=1, column=i, value=nome)
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F4E78")
            c.alignment = Alignment(vertical="center", wrap_text=True)
            ws.column_dimensions[get_column_letter(i)].width = larg


def _data(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, str) and v:
        return datetime.strptime(v, "%d/%m/%Y").date()
    return None


def migrar(pasta: Path):
    """Junta as planilhas por período (16 a 15) nas planilhas anuais e move as antigas para
    pasta/antigas. Nada é apagado. Devolve a lista de arquivos migrados."""
    antigos = []
    for arq in pasta.glob("Justificativas_*.xlsx"):
        m = RE_ANTIGO.match(arq.name)
        if m:
            antigos.append((date(int(m.group(3)), int(m.group(2)), int(m.group(1))), arq))
    if not antigos:
        return []
    antigos.sort()
    linhas_por_ano = {}
    for _, arq in antigos:
        ws = load_workbook(arq).active
        for row in range(2, ws.max_row + 1):
            v = [ws.cell(row=row, column=c).value for c in range(1, len(COLUNAS) + 1)]
            d = _data(v[0])
            if d is None:
                continue
            linhas_por_ano.setdefault(d.year, []).append((d, v))
    for ano, linhas in linhas_por_ano.items():
        destino = pasta / f"Justificativas_{ano}.xlsx"
        if not destino.exists():
            _novo(destino)
        wb = load_workbook(destino)
        ws = wb.active
        _garantir_cabecalho(ws)
        chaves = {ws.cell(row=r, column=COL_CHAVE).value for r in range(2, ws.max_row + 1)}
        # a mesma linha pode estar em mais de um arquivo antigo: fica a de conferência mais recente
        unicas, sem_chave = {}, []
        for d, v in linhas:
            k = v[COL_CHAVE - 1]
            if not k:
                sem_chave.append((d, v))
                continue
            atual = unicas.get(k)
            conf = _data(v[12]) or date.min
            if atual is None or conf > (_data(atual[1][12]) or date.min):
                unicas[k] = (d, v)
        for d, v in sorted(list(unicas.values()) + sem_chave, key=lambda x: x[0]):
            if v[COL_CHAVE - 1] and v[COL_CHAVE - 1] in chaves:
                continue   # já migrada antes
            ws.append(v)
            chaves.add(v[COL_CHAVE - 1])
            r = ws.max_row
            for c in range(1, len(COLUNAS) + 1):
                ws.cell(row=r, column=c).alignment = Alignment(vertical="top", wrap_text=True)
        wb.save(destino)
    pasta_antigas = pasta / "antigas"
    pasta_antigas.mkdir(exist_ok=True)
    movidos = []
    for _, arq in antigos:
        alvo = pasta_antigas / arq.name
        if alvo.exists():
            alvo = pasta_antigas / f"{arq.stem}_{datetime.now():%Y%m%d%H%M%S}{arq.suffix}"
        shutil.move(str(arq), str(alvo))
        movidos.append(arq.name)
    return movidos


def ler_todos(pasta: Path):
    """Lê todas as planilhas anuais. Cada registro guarda arquivo e linha para atualização."""
    regs = []
    for arq in sorted(pasta.glob("Justificativas_*.xlsx")):
        if not RE_ANUAL.match(arq.name):
            continue
        ws = load_workbook(arq).active
        for row in range(2, ws.max_row + 1):
            v = [ws.cell(row=row, column=c).value for c in range(1, len(COLUNAS) + 1)]
            if not v[0]:
                continue
            regs.append({
                "arquivo": arq, "linha": row, "data": _data(v[0]), "ocorrencia": v[2],
                "minutos": int(v[4] or 0), "assunto": v[5] or "", "modelo": int(v[6] or 0),
                "protocolo": v[8] or "", "codigo": str(v[9] or ""), "data_protocolo": _data(v[10]),
                "situacao": v[11] or "", "ultima_conferencia": _data(v[12]), "obs": v[13] or "",
                "chave": v[14] or "", "desconto_saldo": int(v[15]) if v[15] is not None else None,
                "noturnos": int(v[16] or 0),
            })
    return regs


def adicionar(pasta: Path, oc, protocolo="", codigo="", situacao="", obs=""):
    arq = arquivo_do_ano(pasta, oc.data)
    if not arq.exists():
        _novo(arq)
    wb = load_workbook(arq)
    ws = wb.active
    _garantir_cabecalho(ws)
    linha = [br(oc.data), DIAS[oc.data.weekday()], NOMES_TIPO.get(oc.tipo, oc.tipo), oc.marcacoes,
             oc.minutos, oc.assunto, oc.modelo, oc.texto, protocolo, codigo,
             br(date.today()) if protocolo else "", situacao, "", obs or oc.detalhe, oc.chave,
             oc.extra.get("desconto_saldo"), oc.extra.get("noturnos") or None]
    ws.append(linha)
    r = ws.max_row
    for c in range(1, len(COLUNAS) + 1):
        ws.cell(row=r, column=c).alignment = Alignment(vertical="top", wrap_text=True)
    wb.save(arq)


def atualizar(reg, situacao=None, obs=None, conferencia=None):
    wb = load_workbook(reg["arquivo"])
    ws = wb.active
    if situacao is not None:
        ws.cell(row=reg["linha"], column=12, value=situacao)
    if conferencia is not None:
        ws.cell(row=reg["linha"], column=13, value=br(conferencia))
    if obs is not None:
        antigo = ws.cell(row=reg["linha"], column=14).value or ""
        ws.cell(row=reg["linha"], column=14, value=(antigo + "\n" if antigo else "") + obs)
    wb.save(reg["arquivo"])
