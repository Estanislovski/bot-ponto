"""Modelos de texto aprovados (1 a 7) e texto de cobrança (8)."""
from .util import br, min_por_extenso

ASSUNTOS = {  # id do assunto no 1Doc (Protocolos Servidores)
    "Art 70": "56239",
    "Justificativa": "55728",
    "Banco de Horas": "55711",
}

DECRETO = "Decreto nº 10.317/2022"


def _assinatura(nome, matricula):
    return f"{nome.title()}, matrícula {matricula}."


def objeto(tipos):
    """Expressão com concordância: ('atraso',) -> ('o atraso', 'registrado', 'compensado')."""
    if tipos == ("atraso",):
        return "o atraso", "registrado", "compensado"
    if tipos == ("saida",):
        return "a saída antecipada", "registrada", "compensada"
    if tipos == ("falta",):
        return "a ausência ao serviço", "ocorrida", "compensada"
    return "o atraso e a saída antecipada", "registrados", "compensados"


def modelo1(d, nome, mat):
    return ("Venho, respeitosamente, requerer o abono da falta ao serviço ocorrida em "
            f"{br(d)}, por motivo particular relevante, com fundamento no art. 70 da Lei Complementar "
            f"nº 56/2004 e no art. 11 do {DECRETO}.\n{_assinatura(nome, mat)}")


def modelo2(d, minutos, nome, mat):
    return (f"Venho, respeitosamente, requerer que a ausência ao serviço ocorrida em {br(d)} seja "
            f"compensada mediante desconto de {min_por_extenso(minutos)} do meu banco de horas, "
            f"nos termos do {DECRETO}.\n{_assinatura(nome, mat)}")


def modelo3(d, tipos, entrada, saida, nome, mat):
    obj, reg, comp = objeto(tipos)
    foi = "foram" if len(tipos) > 1 else "foi"
    return (f"Venho, respeitosamente, informar que {obj} {reg} no ponto em {br(d)} {foi} {comp} no "
            f"mesmo dia, com registros de {entrada} e {saida}, totalizando a jornada de trabalho, e "
            f"requerer o ajuste do registro de ponto.\n{_assinatura(nome, mat)}")


def modelo4(d, tipos, minutos, nome, mat):
    obj, reg, comp = objeto(tipos)
    seja = "sejam" if len(tipos) > 1 else "seja"
    return (f"Venho, respeitosamente, requerer que {obj} {reg} no ponto em {br(d)} {seja} {comp} "
            f"mediante desconto de {min_por_extenso(minutos)} do meu banco de horas, nos termos do "
            f"{DECRETO}.\n{_assinatura(nome, mat)}")


def modelo5(d, qual, nome, mat):
    return (f"Venho, respeitosamente, informar que em {br(d)} deixei de registrar a {qual} no ponto "
            f"eletrônico, tendo cumprido normalmente a jornada de trabalho, e requerer o ajuste do "
            f"registro de ponto.\n{_assinatura(nome, mat)}")


def modelo6(d, minutos, nome, mat):
    return (f"Venho, respeitosamente, requerer a inclusão de {min_por_extenso(minutos)} no meu banco "
            f"de horas, referentes às horas extraordinárias realizadas em {br(d)}, conforme registro "
            f"de ponto, nos termos do {DECRETO}.\n{_assinatura(nome, mat)}")


def modelo7(d, tipos, min_saldo, min_restante, nome, mat):
    obj, reg, comp = objeto(tipos)
    seja = "sejam" if len(tipos) > 1 else "seja"
    return (f"Venho, respeitosamente, requerer que {obj} {reg} em {br(d)} {seja} {comp} mediante "
            f"desconto de {min_por_extenso(min_saldo)} do meu banco de horas, correspondente ao saldo "
            f"disponível, e solicitar autorização para compensar {min_por_extenso(min_restante)} "
            f"restantes em data posterior, a ser definida com a chefia imediata, nos termos do art. 19 "
            f"do {DECRETO}.\n{_assinatura(nome, mat)}")


def modelo8_cobranca(d, protocolo, divergencia, nome, mat):
    return (f"Venho, respeitosamente, reiterar o pedido deste protocolo ({protocolo}), referente a "
            f"{br(d)}. Em conferência ao registro de ponto e ao banco de horas, verifiquei que "
            f"{divergencia}. Solicito a regularização.\n{_assinatura(nome, mat)}")
