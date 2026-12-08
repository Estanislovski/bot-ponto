"""Leitura do relatório Apuração Colaborador (HRAP300.APU) do e-Servidor."""
import re
from dataclasses import dataclass, field
from datetime import date

import pdfplumber

from .util import hm_para_min

RE_PERIODO = re.compile(r"Per[ií]odo:\s*(\d\d/\d\d/\d{4})\s*a\s*(\d\d/\d\d/\d{4})")
RE_COLAB = re.compile(r"^(\d{3,})\s+([A-ZÀ-Ú][A-ZÀ-Ú ]+)$")
RE_ESCALA = re.compile(r"^\d+\s+\d+\s+\d+\s+(\d\d:\d\d)\s+(\d\d:\d\d)$")
RE_DIA = re.compile(r"^(\d\d)/(\d\d)\s+(Seg|Ter|Qua|Qui|Sex|S[áa]b|Dom)\b(.*)$")
RE_SITUACAO = re.compile(r"(\d{3})\s+(.+?)\s+(\d{3}:\d\d)$")
RE_HORA = re.compile(r"^\d\d:\d\d$")


@dataclass
class Situacao:
    codigo: str
    descricao: str
    minutos: int


@dataclass
class Dia:
    data: date
    inicio_escala: int          # minutos desde 00:00
    fim_escala: int
    marcacoes: list = field(default_factory=list)   # minutos desde 00:00
    situacoes: list = field(default_factory=list)

    @property
    def jornada(self) -> int:
        return self.fim_escala - self.inicio_escala

    def tem_codigo(self, cod: str) -> bool:
        return any(s.codigo == cod for s in self.situacoes)

    def descricao_situacoes(self) -> str:
        return "; ".join(f"{s.codigo} {s.descricao} {s.minutos // 60:02d}:{s.minutos % 60:02d}" for s in self.situacoes)


@dataclass
class Espelho:
    inicio: date
    fim: date
    matricula: str = ""
    nome: str = ""
    dias: dict = field(default_factory=dict)   # date -> Dia


def _ano_do_dia(dia: int, mes: int, inicio: date, fim: date) -> int:
    for ano in range(inicio.year, fim.year + 1):
        try:
            d = date(ano, mes, dia)
        except ValueError:
            continue
        if inicio <= d <= fim:
            return ano
    return inicio.year


def ler_espelho(caminho_pdf) -> Espelho:
    linhas = []
    with pdfplumber.open(str(caminho_pdf)) as pdf:
        for pagina in pdf.pages:
            linhas.extend((pagina.extract_text() or "").splitlines())

    esp = None
    escala = (0, 0)
    dia_atual = None
    for bruta in linhas:
        linha = " ".join(bruta.split())
        if not linha:
            continue
        m = RE_PERIODO.search(linha)
        if m and esp is None:
            from .util import de_br
            esp = Espelho(de_br(m.group(1)), de_br(m.group(2)))
            continue
        if esp is None:
            continue
        if linha.startswith("Total Colaborador") or linha.startswith("Total Geral"):
            dia_atual = None
            continue
        m = RE_COLAB.match(linha)
        if m and not esp.matricula:
            esp.matricula, esp.nome = m.group(1), m.group(2).strip()
            continue
        m = RE_ESCALA.match(linha)
        if m:
            escala = (hm_para_min(m.group(1)), hm_para_min(m.group(2)))
            continue
        m = RE_DIA.match(linha)
        if m:
            dd, mm, resto = int(m.group(1)), int(m.group(2)), m.group(4).strip()
            d = date(_ano_do_dia(dd, mm, esp.inicio, esp.fim), mm, dd)
            dia_atual = Dia(d, escala[0], escala[1])
            esp.dias[d] = dia_atual
            tokens = resto.split()
            while tokens and RE_HORA.match(tokens[0]):
                dia_atual.marcacoes.append(hm_para_min(tokens.pop(0)))
            resto = " ".join(tokens)
            ms = RE_SITUACAO.search(resto)
            if ms:
                dia_atual.situacoes.append(Situacao(ms.group(1), ms.group(2).strip(), hm_para_min(ms.group(3))))
            continue
        ms = RE_SITUACAO.fullmatch(linha)
        if ms and dia_atual is not None:
            dia_atual.situacoes.append(Situacao(ms.group(1), ms.group(2).strip(), hm_para_min(ms.group(3))))
    if esp is None:
        raise ValueError("Não encontrei o período no PDF do espelho. O layout do relatório pode ter mudado.")
    return esp
