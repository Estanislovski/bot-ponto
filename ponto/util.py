"""Funções auxiliares de horário e datas."""
import re
from datetime import date, datetime, timedelta

RODAPE = "Desenvolvido por Raphaella Cangane"


def hm_para_min(txt: str) -> int:
    """'13:05' -> 785 ; '006:00' -> 360 ; '00006:00-' -> -360"""
    txt = txt.strip()
    neg = txt.endswith("-")
    h, m = txt.rstrip("-").split(":")
    v = int(h) * 60 + int(m)
    return -v if neg else v


def min_para_hm(v: int) -> str:
    sinal = "-" if v < 0 else ""
    v = abs(int(round(v)))
    return f"{sinal}{v // 60}:{v % 60:02d}"


def min_por_extenso(v: int) -> str:
    """75 -> '1 hora e 15 minutos'"""
    v = abs(int(v))
    h, m = divmod(v, 60)
    partes = []
    if h:
        partes.append(f"{h} hora" + ("s" if h > 1 else ""))
    if m:
        partes.append(f"{m} minuto" + ("s" if m > 1 else ""))
    return " e ".join(partes) if partes else "0 minuto"


def br(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def de_br(txt: str) -> date:
    return datetime.strptime(txt.strip(), "%d/%m/%Y").date()


def inicio_periodo(hoje: date) -> date:
    """Período de apuração: dia 16 de um mês até dia 15 do seguinte (art. 10 do Decreto 10.317/2022)."""
    if hoje.day >= 16:
        return date(hoje.year, hoje.month, 16)
    ano, mes = (hoje.year - 1, 12) if hoje.month == 1 else (hoje.year, hoje.month - 1)
    return date(ano, mes, 16)


def fim_periodo(inicio: date) -> date:
    ano, mes = (inicio.year + 1, 1) if inicio.month == 12 else (inicio.year, inicio.month + 1)
    return date(ano, mes, 15)


def dia_util_semana(d: date) -> bool:
    return d.weekday() < 5


def proximo_dia_semana(d: date, passo: int) -> date:
    """Próximo (passo=1) ou anterior (passo=-1) dia de segunda a sexta."""
    d = d + timedelta(days=passo)
    while not dia_util_semana(d):
        d = d + timedelta(days=passo)
    return d


def limpar_nome_arquivo(txt: str) -> str:
    return re.sub(r"[^\w\-]+", "_", txt)
