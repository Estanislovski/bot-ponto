"""Leitura do relatório Banco de Horas Analítico (HRBH008.GER) do e-Servidor."""
import re
from dataclasses import dataclass, field

import pdfplumber

from .util import de_br, hm_para_min

RE_LANC = re.compile(r"^(\d\d/\d\d/\d{4})\s+(\d{3})\s+(\S+)\s+(\d+:\d\d)\s+(\d\d/\d\d/\d{4})\s+(\d+:\d\d-?)\s+(\d+:\d\d-?)$")
RE_TOTAL = re.compile(r"Total do Banco.*?(\d+:\d\d-?)$")
RE_INICIAL = re.compile(r"Saldo Inicial:\s*(\d+:\d\d-?)")


@dataclass
class Lancamento:
    data: object
    situacao: str      # 500 débito, 505 crédito
    minutos: int       # negativo = débito
    saldo: int


@dataclass
class BancoHoras:
    saldo_inicial: int = 0
    saldo: int = 0
    lancamentos: list = field(default_factory=list)

    def do_dia(self, d):
        return [l for l in self.lancamentos if l.data == d]


def ler_banco_horas(caminho_pdf) -> BancoHoras:
    bh = BancoHoras()
    achou_total = False
    with pdfplumber.open(str(caminho_pdf)) as pdf:
        for pagina in pdf.pages:
            for bruta in (pagina.extract_text() or "").splitlines():
                linha = " ".join(bruta.split())
                m = RE_INICIAL.search(linha)
                if m:
                    bh.saldo_inicial = hm_para_min(m.group(1))
                    continue
                m = RE_LANC.match(linha)
                if m:
                    bh.lancamentos.append(Lancamento(de_br(m.group(1)), m.group(2),
                                                     hm_para_min(m.group(6)), hm_para_min(m.group(7))))
                    continue
                m = RE_TOTAL.search(linha)
                if m and not achou_total:
                    bh.saldo = hm_para_min(m.group(1))
                    achou_total = True
    if not achou_total:
        bh.saldo = bh.lancamentos[-1].saldo if bh.lancamentos else bh.saldo_inicial
    return bh
