"""Critérios de atraso e de hora extra, lidos da seção [criterios] do config.ini.

Os valores padrão são os usados até a versão de dezembro de 2026. Se a seção não existir,
o bot a cria com esses valores. Se existir com algum valor apagado ou inválido, o bot para
e avisa qual linha corrigir (nada é analisado com critério errado).
"""
import re
from dataclasses import dataclass
from pathlib import Path

SECAO = "criterios"


@dataclass(frozen=True)
class Criterios:
    tolerancia: int = 10          # minutos de tolerância em cada entrada e saída
    limite_he: int = 20           # a hora extra do dia precisa passar deste limite
    peso_util: float = 1.5        # peso da hora extra em dia útil
    peso_nao_util: float = 2.0    # peso em sábado, domingo, feriado e ponto facultativo
    peso_noturno: float = 2.0     # peso da hora extra feita no horário noturno
    inicio_noturno: int = 22 * 60  # minutos desde 00:00
    fim_noturno: int = 5 * 60


PADRAO = Criterios()

TEXTO_SECAO = """
[criterios]
; Critérios de atraso e de hora extra usados na análise do ponto.
; Mudar um valor vale só para os dias ainda não analisados: o que já está na planilha não é refeito.
; Valor apagado ou inválido faz o bot parar e avisar qual linha corrigir.

; Minutos de tolerância em cada entrada e cada saída (número inteiro, de 0 a 120).
; Atraso, saída antecipada e hora extra só contam depois desse tempo.
tolerancia_minutos = 10

; A hora extra do dia só vai para o banco de horas se passar deste limite (minutos, de 0 a 240).
; Em dia com atraso ou saída antecipada, se o tempo a mais passar do limite, o bot pede a
; inclusão de todo o tempo a mais e, em outro protocolo, o desconto de todo o atraso.
limite_hora_extra_minutos = 20

; Pesos da hora extra no banco de horas (número com vírgula ou ponto, de 1 a 5).
; Usados para conferir se o RH lançou o crédito certo.
peso_dia_util = 1,5
peso_dia_nao_util = 2,0
peso_hora_noturna = 2,0

; Horário noturno (hh:mm). Pode atravessar a meia-noite, como 22:00 a 05:00.
; Quando um minuto é noturno e também de dia não útil, vale o maior peso.
inicio_hora_noturna = 22:00
fim_hora_noturna = 05:00
"""

CAMPOS = {
    "tolerancia_minutos": ("tolerancia", "int", 0, 120),
    "limite_hora_extra_minutos": ("limite_he", "int", 0, 240),
    "peso_dia_util": ("peso_util", "float", 1, 5),
    "peso_dia_nao_util": ("peso_nao_util", "float", 1, 5),
    "peso_hora_noturna": ("peso_noturno", "float", 1, 5),
    "inicio_hora_noturna": ("inicio_noturno", "hora", None, None),
    "fim_hora_noturna": ("fim_noturno", "hora", None, None),
}


class CriteriosInvalidos(Exception):
    def __init__(self, erros):
        self.erros = erros
        super().__init__("; ".join(erros))


def garantir_secao(arquivo_ini: Path) -> bool:
    """Acrescenta a seção [criterios] com os valores padrão se ela ainda não existir.
    Devolve True se acrescentou."""
    txt = arquivo_ini.read_text(encoding="utf-8")
    if re.search(r"(?m)^\s*\[criterios\]\s*$", txt):
        return False
    arquivo_ini.write_text(txt.rstrip("\n") + "\n" + TEXTO_SECAO, encoding="utf-8")
    return True


def _hora(txt):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", txt)
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise ValueError
    return int(m.group(1)) * 60 + int(m.group(2))


def ler(cfg) -> Criterios:
    """cfg: ConfigParser já lido. Levanta CriteriosInvalidos com a lista do que corrigir."""
    if not cfg.has_section(SECAO):
        raise CriteriosInvalidos(["a seção [criterios] não existe no config.ini"])
    sec = cfg[SECAO]
    valores, erros = {}, []
    for chave, (atributo, tipo, minimo, maximo) in CAMPOS.items():
        bruto = sec.get(chave, "").strip()
        if not bruto:
            erros.append(f"{chave}: está vazio ou não existe")
            continue
        try:
            if tipo == "int":
                v = int(bruto)
            elif tipo == "float":
                v = float(bruto.replace(",", "."))
            else:
                v = _hora(bruto)
        except ValueError:
            formato = {"int": "um número inteiro", "float": "um número, como 1,5", "hora": "um horário hh:mm, como 22:00"}[tipo]
            erros.append(f"{chave} = {bruto}: deve ser {formato}")
            continue
        if minimo is not None and not (minimo <= v <= maximo):
            erros.append(f"{chave} = {bruto}: deve estar entre {minimo} e {maximo}")
            continue
        valores[atributo] = v
    if not erros and valores["inicio_noturno"] == valores["fim_noturno"]:
        erros.append("inicio_hora_noturna e fim_hora_noturna não podem ser iguais")
    if erros:
        raise CriteriosInvalidos(erros)
    return Criterios(**valores)


def minutos_noturnos(inicio: int, fim: int, crit: Criterios) -> int:
    """Quantos minutos do intervalo [inicio, fim) (minutos desde 00:00 do dia) caem no horário noturno."""
    if fim <= inicio:
        return 0
    a, b = crit.inicio_noturno, crit.fim_noturno
    # janelas noturnas que podem cruzar o intervalo (dia anterior, o dia e o seguinte)
    janelas = []
    for desloc in (-1440, 0, 1440):
        if a < b:
            janelas.append((a + desloc, b + desloc))
        else:  # atravessa a meia-noite
            janelas.append((a + desloc, b + 1440 + desloc))
    total = 0
    for ja, jb in janelas:
        total += max(0, min(fim, jb) - max(inicio, ja))
    return total
