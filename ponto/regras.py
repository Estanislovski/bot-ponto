"""Regras de negócio aprovadas: classificação das ocorrências e conferência do RH."""
from dataclasses import dataclass, field
from datetime import date, timedelta

from . import textos
from .criterios import PADRAO, minutos_noturnos
from .util import min_para_hm, proximo_dia_semana, dia_util_semana

# Os critérios de tolerância, limite de hora extra, pesos e horário noturno ficam no
# config.ini (seção [criterios]) e chegam aqui no parâmetro crit (ver ponto/criterios.py).
COD_ART70 = "152"
COD_ATRASO, COD_SAIDA = "103", "101"
COD_HE_BH, COD_HE_NAO_AUT = "505", "016"
COD_DESCONTO_BH = "500"
COD_COMP_AUTORIZADA, COD_COMP_REALIZADA = "523", "533"
COD_MARC_INVALIDA = "999"
COD_PONTO_FACULTATIVO = "019"


def eh_feriado_no_espelho(dia):
    """Dia que aparece no espelho, mas como ponto facultativo ou feriado."""
    return any(s.codigo == COD_PONTO_FACULTATIVO or "feriado" in s.descricao.lower()
               or "facultativo" in s.descricao.lower() for s in dia.situacoes)


@dataclass
class Ocorrencia:
    data: date
    tipo: str               # batida_unica | compensado | desconto | credito | falta
    minutos: int = 0
    tipos: tuple = ()       # ('atraso',), ('saida',), ('falta',) ...
    marcacoes: str = ""
    detalhe: str = ""
    assunto: str = ""
    modelo: int = 0
    texto: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def chave(self):
        return f"{self.data.isoformat()}|{self.tipo}"


def hm(v):
    return f"{v // 60:02d}:{v % 60:02d}"


def eh_falta(dia) -> bool:
    if dia.marcacoes:
        return False
    for s in dia.situacoes:
        desc = s.descricao.lower()
        if "falta" in desc and "abonad" not in desc:
            return True
    return False


def classificar_dia(dia, crit=PADRAO):
    """Devolve a lista de ocorrências de um dia (sem textos ainda)."""
    oc = []
    marc = " ".join(hm(m) for m in dia.marcacoes)
    ini, fim = dia.inicio_escala, dia.fim_escala
    if not dia.marcacoes:
        if eh_falta(dia):
            oc.append(Ocorrencia(dia.data, "falta", dia.jornada, ("falta",), marc, dia.descricao_situacoes()))
        return oc
    if dia.tem_codigo(COD_MARC_INVALIDA):
        oc.append(Ocorrencia(dia.data, "marcacao_invalida", 0, (), marc,
                             "Marcações inválidas (999): conferir manualmente"))
        return oc
    if len(dia.marcacoes) == 1:
        m = dia.marcacoes[0]
        qual = "saída" if abs(m - ini) <= abs(m - fim) else "entrada"
        oc.append(Ocorrencia(dia.data, "batida_unica", 0, (), marc, f"Falta registrar a {qual}",
                             extra={"qual": qual}))
        return oc
    primeira, ultima = dia.marcacoes[0], dia.marcacoes[-1]
    atraso = max(0, primeira - ini)
    saida = max(0, fim - ultima)
    atraso_ef = atraso if atraso > crit.tolerancia else 0
    saida_ef = saida if saida > crit.tolerancia else 0
    antes = max(0, ini - primeira)
    depois = max(0, ultima - fim)
    # minutos noturnos de cada trecho de tempo a mais (antes da entrada e depois da saída da escala)
    not_antes = minutos_noturnos(primeira, primeira + antes, crit)
    not_depois = minutos_noturnos(fim, fim + depois, crit)
    deficit = atraso_ef + saida_ef
    tipos = tuple(t for t, v in (("atraso", atraso_ef), ("saida", saida_ef)) if v)
    if deficit:
        extra_bruto = antes + depois
        if extra_bruto > crit.limite_he:
            # regra de dez/2026: o tempo a mais passou do limite, então não compensa um com o outro.
            # Protocolo 1: inclusão de todo o tempo a mais. Protocolo 2: desconto de todo o atraso.
            oc.append(Ocorrencia(dia.data, "credito", extra_bruto, (), marc,
                                 f"Tempo a mais de {extra_bruto} min (acima de {crit.limite_he} min): inclusão integral",
                                 extra={"integral": True, "noturnos": not_antes + not_depois}))
            oc.append(Ocorrencia(dia.data, "desconto", deficit, tipos, marc,
                                 f"Atraso {atraso_ef} min, saída antecipada {saida_ef} min: desconto integral, "
                                 f"pois o tempo a mais ({extra_bruto} min) foi pedido como inclusão",
                                 extra={"integral": True}))
        elif extra_bruto >= deficit:
            oc.append(Ocorrencia(dia.data, "compensado", deficit, tipos, marc,
                                 f"Atraso {atraso_ef} min, saída antecipada {saida_ef} min, compensados no dia",
                                 extra={"entrada": hm(primeira), "saida": hm(ultima)}))
        else:
            oc.append(Ocorrencia(dia.data, "desconto", deficit - extra_bruto, tipos, marc,
                                 f"Faltaram {deficit - extra_bruto} min para completar a jornada"))
        return oc
    credito, noturnos = 0, 0
    if antes > crit.limite_he:
        credito, noturnos = credito + antes, noturnos + not_antes
    if depois > crit.limite_he:
        credito, noturnos = credito + depois, noturnos + not_depois
    if credito:
        oc.append(Ocorrencia(dia.data, "credito", credito, (), marc, f"Excedente de {credito} min",
                             extra={"noturnos": noturnos}))
    return oc


def ja_sanado(o, dia, bh, crit=PADRAO):
    """Se a ocorrência já foi resolvida pelo RH (o espelho ou o banco de horas mostram a solução),
    devolve o motivo; se ainda está pendente, devolve None."""
    if o.tipo == "credito":
        if dia.tem_codigo(COD_HE_BH):
            return "Hora extra já creditada no banco de horas (505 HE 50% BH no espelho)"
        if any(l.minutos > 0 for l in bh.do_dia(o.data)):
            return "Crédito já lançado no Banco de Horas Analítico"
        if o.extra.get("integral"):
            return None   # inclusão integral (regra de dez/2026): não usa a sobra calculada pelo ponto
        nao_aut = sum(x.minutos for x in dia.situacoes if x.codigo == COD_HE_NAO_AUT)
        if nao_aut and nao_aut <= crit.limite_he:
            return (f"O ponto já usou parte do excedente para compensação; restam {nao_aut} min de hora extra "
                    f"não autorizada, que não passam do limite de {crit.limite_he} min")
        if nao_aut and nao_aut != o.minutos:
            o.detalhe += f" | Ajustado para {nao_aut} min, conforme o espelho (016 Horas Extras N Autorizada)"
            o.minutos = nao_aut
            o.extra["noturnos"] = min(o.extra.get("noturnos", 0), nao_aut)
        return None
    if o.tipo in ("compensado", "desconto", "batida_unica"):
        if dia.tem_codigo(COD_ATRASO) or dia.tem_codigo(COD_SAIDA):
            return None
        sol = []
        if dia.tem_codigo(COD_COMP_AUTORIZADA) or dia.tem_codigo(COD_COMP_REALIZADA):
            sol.append("compensação registrada (523/533)")
        if dia.tem_codigo(COD_DESCONTO_BH):
            sol.append("desconto no banco de horas (500)")
        return "Já regularizado no ponto" + (f": {', '.join(sol)}" if sol else ": sem atraso ou saída antecipada no espelho")
    return None


def dia_util_anterior(espelho, hoje):
    dias = sorted(d for d in espelho.dias if d < hoje)
    return dias[-1] if dias else None


def alerta_feriado(espelho, d, hoje):
    """Verdadeiro se o dia útil antes ou depois da falta for feriado ou ponto facultativo
    (dia de segunda a sexta que não aparece no espelho)."""
    for passo in (-1, 1):
        viz = proximo_dia_semana(d, passo)
        if viz >= hoje:
            continue
        if not (espelho.inicio <= viz <= espelho.fim):
            continue
        if viz not in espelho.dias or eh_feriado_no_espelho(espelho.dias[viz]):
            return True
    return False


def usos_art70(espelho, registros, datas_anteriores):
    """Conjunto de datas em que o art. 70 foi usado (espelho + planilhas + config)."""
    usadas = set(datas_anteriores)
    usadas |= {d for d, dia in espelho.dias.items() if dia.tem_codigo(COD_ART70)}
    usadas |= {r["data"] for r in registros if r["assunto"] == "Art 70" and "Indeferido" not in r["situacao"]}
    return usadas


def art70_disponivel(d, usadas):
    no_ano = [u for u in usadas if u.year == d.year]
    no_mes = [u for u in no_ano if u.month == d.month]
    return len(no_ano) < 6 and len(no_mes) < 1


def montar_texto(o: Ocorrencia, nome, mat, saldo_disponivel, forcar_desconto=False):
    """Define assunto, modelo e texto. Devolve o novo saldo disponível.
    forcar_desconto=True pede o desconto integral (modelo 2 ou 4) mesmo sem saldo suficiente."""
    if o.tipo == "batida_unica":
        o.assunto, o.modelo = "Justificativa", 5
        o.texto = textos.modelo5(o.data, o.extra["qual"], nome, mat)
    elif o.tipo == "compensado":
        o.assunto, o.modelo = "Justificativa", 3
        o.texto = textos.modelo3(o.data, o.tipos, o.extra["entrada"], o.extra["saida"], nome, mat)
    elif o.tipo == "credito":
        o.assunto, o.modelo = "Banco de Horas", 6
        o.texto = textos.modelo6(o.data, o.minutos, nome, mat)
    elif o.tipo == "art70":
        o.assunto, o.modelo = "Art 70", 1
        o.texto = textos.modelo1(o.data, nome, mat)
    elif o.tipo in ("falta", "desconto"):
        o.assunto = "Banco de Horas"
        if o.minutos <= saldo_disponivel or forcar_desconto:
            o.modelo = 2 if o.tipo == "falta" else 4
            o.texto = (textos.modelo2(o.data, o.minutos, nome, mat) if o.tipo == "falta"
                       else textos.modelo4(o.data, o.tipos, o.minutos, nome, mat))
            saldo_disponivel -= o.minutos
        else:
            parte = max(0, saldo_disponivel)
            o.modelo = 7
            o.extra["desconto_saldo"] = parte
            o.texto = textos.modelo7(o.data, o.tipos, parte, o.minutos - parte, nome, mat)
            o.detalhe += f" | Saldo insuficiente: desconta {min_para_hm(parte)} e pede compensação posterior de {min_para_hm(o.minutos - parte)}"
            saldo_disponivel -= parte
    return saldo_disponivel


# ---------------- Conferência do RH ----------------

def credito_esperado(d, minutos, feriados, crit=PADRAO, noturnos=0):
    """Crédito esperado no banco: minutos comuns com o peso do dia e minutos noturnos com o
    peso noturno (quando o minuto é noturno e de dia não útil, vale o maior peso)."""
    noturnos = max(0, min(noturnos or 0, minutos))
    peso_dia = crit.peso_nao_util if (not dia_util_semana(d) or d in feriados) else crit.peso_util
    peso_not = max(peso_dia, crit.peso_noturno)
    return round((minutos - noturnos) * peso_dia + noturnos * peso_not)


def conferir(reg, espelho, bh, feriados, crit=PADRAO):
    """Confere se o RH lançou o que foi pedido.
    Devolve (True, msg) ok, (False, divergência) ou (None, motivo) quando não dá para conferir."""
    d, modelo, minutos = reg["data"], reg["modelo"], reg["minutos"]
    if modelo == 1:
        dia = espelho.dias.get(d)
        if dia is None:
            return None, "dia fora do espelho emitido"
        if dia.tem_codigo(COD_ART70):
            return True, "Falta abonada pelo art. 70 lançada"
        return False, "a falta ainda não consta como abonada pelo art. 70 (código 152) no registro de ponto"
    if modelo in (3, 5):
        dia = espelho.dias.get(d)
        if dia is None:
            return None, "dia fora do espelho emitido"
        pend = [s for s in dia.situacoes if s.codigo in (COD_ATRASO, COD_SAIDA)]
        if not pend:
            return True, "Registro de ponto ajustado"
        return False, ("o registro de ponto do dia ainda apresenta " +
                       ", ".join(f"{s.descricao} de {min_para_hm(s.minutos)}" for s in pend))
    lanc = bh.do_dia(d)
    if modelo == 6:
        esperado = credito_esperado(d, minutos, feriados, crit, reg.get("noturnos") or 0)
        creditos = [l for l in lanc if l.minutos > 0]
        if any(abs(l.minutos - esperado) <= 1 for l in creditos):
            return True, f"Crédito de {min_para_hm(esperado)} lançado"
        if creditos:
            return False, (f"foi creditado {min_para_hm(creditos[0].minutos)} no banco de horas, quando o "
                           f"correto seria {min_para_hm(esperado)} ({minutos} minutos com o acréscimo da hora "
                           f"extraordinária previsto no art. 18 do Decreto nº 10.317/2022)")
        return False, f"o crédito de {min_para_hm(esperado)} ainda não foi lançado no banco de horas"
    if modelo in (2, 4, 7):
        esperado = reg.get("desconto_saldo") if modelo == 7 else minutos
        debitos = [l for l in lanc if l.minutos < 0]
        if any(abs(-l.minutos - esperado) <= 1 for l in debitos):
            return True, f"Desconto de {min_para_hm(esperado)} lançado"
        if debitos:
            return False, (f"foi descontado {min_para_hm(-debitos[0].minutos)} do banco de horas, quando o "
                           f"pedido foi de {min_para_hm(esperado)}")
        return False, f"o desconto de {min_para_hm(esperado)} ainda não foi lançado no banco de horas"
    return None, "modelo sem conferência"


def feriados_do_espelho(espelho, hoje):
    """Dias de segunda a sexta, até ontem, que não aparecem no espelho (feriados e pontos facultativos)."""
    out, d = set(), espelho.inicio
    while d <= min(espelho.fim, hoje - timedelta(days=1)):
        if dia_util_semana(d) and (d not in espelho.dias or eh_feriado_no_espelho(espelho.dias[d])):
            out.add(d)
        d += timedelta(days=1)
    return out
