"""Bot do Ponto: emite o espelho, analisa, justifica no 1Doc e confere os lançamentos do RH.

Uso:
  pythonw bot_ponto.py                 execução normal (agendada às 17:30 nos dias úteis)
  python  bot_ponto.py --configurar    grava usuário e senha do e-Servidor e do 1Doc
  python  bot_ponto.py --testar-login  testa o login automático no 1Doc com o navegador visível
  python  bot_ponto.py --teste ESPELHO.pdf BANCO.pdf [--hoje dd/mm/aaaa]
                                       simula a análise com PDFs já baixados, sem abrir navegador

Desenvolvido por Paulo Estanislovski
"""
import argparse
import configparser
import logging
import sys
import traceback
from datetime import date, datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

from ponto import criterios, planilha, regras, textos            # noqa: E402
from ponto.banco_horas import ler_banco_horas                    # noqa: E402
from ponto.espelho import ler_espelho                            # noqa: E402
from ponto.util import RODAPE, br, de_br, inicio_periodo, min_para_hm   # noqa: E402

PASTA_ESPELHOS = RAIZ / "Espelhos"
PASTA_JUST = RAIZ / "Justificativas"
PASTA_LOGS = RAIZ / "logs"
PERFIL = RAIZ / "perfil_navegador"
log = logging.getLogger("bot")


def configurar_log():
    PASTA_LOGS.mkdir(exist_ok=True)
    arq = PASTA_LOGS / f"{date.today():%Y-%m-%d}.log"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(arq, encoding="utf-8"), logging.StreamHandler()])
    log.info("==== Bot do Ponto iniciado (%s) ====", RODAPE)


def _gravar_data_inicial(cfg):
    """Na primeira execução sem data definida, grava a data de hoje em processar_a_partir_de."""
    hoje = date.today()
    arq = RAIZ / "config.ini"
    txt = arq.read_text(encoding="utf-8")
    import re
    txt = re.sub(r"(?m)^processar_a_partir_de\s*=.*$", f"processar_a_partir_de = {br(hoje)}", txt)
    arq.write_text(txt, encoding="utf-8")
    log.info("processar_a_partir_de definido como %s (primeira execução).", br(hoje))
    return hoje


def ler_config():
    """Lê o config.ini. Levanta criterios.CriteriosInvalidos se a seção [criterios] tiver erro."""
    if criterios.garantir_secao(RAIZ / "config.ini"):
        log.info("Seção [criterios] acrescentada ao config.ini com os valores padrão.")
    cfg = configparser.ConfigParser()
    cfg.read(RAIZ / "config.ini", encoding="utf-8")
    crit = criterios.ler(cfg)
    g = cfg["geral"]
    datas = [de_br(x) for x in cfg["art70"].get("datas_ja_usadas", "").replace(";", ",").split(",") if x.strip()]
    h, m = cfg["art70"].get("prazo_resposta", "23:59").split(":")
    return {
        "simulacao": g.get("modo", "simulacao").strip().lower() != "real",
        "desde": de_br(g.get("processar_a_partir_de")) if g.get("processar_a_partir_de", "").strip() else _gravar_data_inicial(cfg),
        "mostrar": g.get("mostrar_navegador", "nao").strip().lower() == "sim",
        "art70_datas": datas,
        "prazo": (int(h), int(m)),
        "dias_conf": cfg["conferencia"].getint("dias_para_conferir", 10),
        "crit": crit,
    }


class Execucao:
    def __init__(self, cfg, hoje, interativo=True):
        self.cfg, self.hoje, self.interativo = cfg, hoje, interativo
        self.pasta_just = PASTA_JUST / "Simulacao" if cfg["simulacao"] else PASTA_JUST
        self.pasta_just.mkdir(parents=True, exist_ok=True)
        self.avisos, self.feitos = [], []
        movidos = planilha.migrar(self.pasta_just)
        if movidos:
            log.info("Planilhas por período juntadas na planilha do ano: %s", ", ".join(movidos))
            self.feitos.append(f"Planilhas por período juntadas na planilha anual e movidas para {self.pasta_just / 'antigas'}: {', '.join(movidos)}")
        self.esv = self.doc = None

    # ---------- etapas ----------
    def inicio_espelho(self, registros):
        ini = inicio_periodo(self.hoje)
        pend = [r["data"] for r in registros if self._aguardando(r)]
        # dias com inclusão integral cujo desconto ficou pendente por falta de saldo (opção c)
        integrais = {r["data"] for r in registros if "inclusão integral" in (r["obs"] or "")}
        com_desconto = {r["data"] for r in registros if str(r["chave"]).endswith("|desconto")}
        pend += sorted(integrais - com_desconto)
        if pend:
            ini = min(ini, min(pend))
        return ini - timedelta(days=7)

    @staticmethod
    def _aguardando(r):
        return bool(r["protocolo"]) and (r["situacao"].startswith("Aguardando") or r["situacao"].startswith("Cobrado"))

    def conferir_rh(self, registros, esp, bh):
        feriados = regras.feriados_do_espelho(esp, self.hoje)
        limite = self.hoje - timedelta(days=self.cfg["dias_conf"])
        for r in registros:
            if not self._aguardando(r) or not r["data_protocolo"] or r["data_protocolo"] > limite:
                continue
            ok, msg = regras.conferir(r, esp, bh, feriados, self.cfg["crit"])
            if ok is None:
                continue
            if ok:
                planilha.atualizar(r, situacao="Conferido OK", obs=f"{br(self.hoje)}: {msg}", conferencia=self.hoje)
                self.feitos.append(f"Conferido OK: {r['protocolo']} ({br(r['data'])}) {msg}")
                continue
            ult = r["ultima_conferencia"]
            if r["situacao"].startswith("Cobrado") and ult and ult > limite:
                planilha.atualizar(r, conferencia=None)
                continue
            texto = textos.modelo8_cobranca(r["data"], r["protocolo"], msg, esp.nome, esp.matricula)
            try:
                if r["codigo"]:
                    self.doc.movimentar(r["codigo"], texto)
                    planilha.atualizar(r, situacao=f"Cobrado em {br(self.hoje)}",
                                       obs=f"{br(self.hoje)}: cobrança enviada ({msg})", conferencia=self.hoje)
                    self.avisos.append(f"Divergência no protocolo {r['protocolo']} ({br(r['data'])}): {msg}. Cobrança enviada no mesmo protocolo.")
                else:
                    self.avisos.append(f"Divergência em {br(r['data'])}: {msg}. Sem código do protocolo para cobrar.")
            except Exception as e:
                log.exception("Erro ao cobrar")
                self.avisos.append(f"Erro ao cobrar o protocolo {r['protocolo']}: {e}")

    def saldo_disponivel(self, registros, bh):
        reservado = 0
        for r in registros:
            if r["modelo"] in (2, 4, 7) and self._aguardando(r):
                if not any(l.minutos < 0 for l in bh.do_dia(r["data"])):
                    reservado += r["desconto_saldo"] if r["modelo"] == 7 else r["minutos"]
        return bh.saldo - reservado

    def protocolar(self, o):
        try:
            numero, codigo = self.doc.abrir_protocolo(o.assunto, o.texto)
            sit = "Simulação" if self.cfg["simulacao"] else "Aguardando conferência"
            planilha.adicionar(self.pasta_just, o, numero, codigo, sit)
            self.feitos.append(f"{br(o.data)} {planilha.NOMES_TIPO[o.tipo]}: assunto {o.assunto}, modelo {o.modelo}, protocolo {numero}")
        except Exception as e:
            log.exception("Erro ao protocolar")
            self.avisos.append(f"Erro ao protocolar {br(o.data)} ({o.assunto}): {e}. Será tentado de novo na próxima execução.")

    def analisar(self, registros, esp, bh):
        chaves = {r["chave"] for r in registros}
        tipos_por_dia = {}
        for r in registros:
            if r["chave"] and "|" in str(r["chave"]):
                t = str(r["chave"]).split("|", 1)[1]
                tipos_por_dia.setdefault(r["data"], set()).add("falta" if t == "art70" else t)
        ocorrencias = []
        for d in sorted(esp.dias):
            if d >= self.hoje or d < self.cfg["desde"]:
                continue
            do_dia = regras.classificar_dia(esp.dias[d], self.cfg["crit"])
            ja = tipos_por_dia.get(d, set())
            if ja and not ja <= {o.tipo for o in do_dia}:
                # o dia já foi analisado com outra regra ou outros critérios: não é refeito
                continue
            for o in do_dia:
                ja_feito = o.chave in chaves
                if o.tipo == "falta":   # a falta pode ter sido registrada como art70
                    ja_feito = ja_feito or f"{o.data.isoformat()}|art70" in chaves
                if not ja_feito:
                    ocorrencias.append(o)
        pendentes = []
        for o in ocorrencias:
            motivo = regras.ja_sanado(o, esp.dias[o.data], bh, self.cfg["crit"])
            if motivo:
                planilha.adicionar(self.pasta_just, o, situacao="Já sanado", obs=f"{o.detalhe} | {motivo}")
                self.feitos.append(f"{br(o.data)} {planilha.NOMES_TIPO[o.tipo]}: já sanado, sem protocolo ({motivo})")
            elif o.tipo == "marcacao_invalida":
                planilha.adicionar(self.pasta_just, o, situacao="Verificar manualmente")
                self.avisos.append(f"{br(o.data)}: marcações inválidas no ponto ({o.marcacoes}). O bot não protocolou; confira manualmente.")
            else:
                pendentes.append(o)
        ocorrencias = pendentes
        saldo = self.saldo_disponivel(registros, bh)
        log.info("Saldo do banco de horas: %s | disponível para descontos: %s", min_para_hm(bh.saldo), min_para_hm(saldo))
        normais = [o for o in ocorrencias if o.tipo != "falta"]
        faltas = [o for o in ocorrencias if o.tipo == "falta"]
        for o in normais:
            forcar = False
            if o.tipo == "desconto" and o.extra.get("integral") and o.minutos > saldo:
                escolha = self.perguntar_saldo(o, saldo)
                if escolha == "c":
                    self.avisos.append(f"{br(o.data)}: o saldo disponível ({min_para_hm(saldo)}) não cobre o desconto de "
                                       f"{min_para_hm(o.minutos)}. O desconto ficou pendente e será perguntado de novo na próxima execução.")
                    log.info("Desconto integral de %s pendente (saldo insuficiente, opção c).", o.data)
                    continue
                forcar = escolha == "a"
                o.detalhe += " | Saldo insuficiente: " + ("pedido o desconto integral mesmo assim (opção a)" if forcar
                                                          else "usado o modelo 7 (opção b)")
            saldo = regras.montar_texto(o, esp.nome, esp.matricula, saldo, forcar_desconto=forcar)
            if o.modelo == 7:
                self.avisos.append(f"Saldo insuficiente em {br(o.data)}: {o.detalhe}")
            self.protocolar(o)
        if not faltas:
            return
        anterior = regras.dia_util_anterior(esp, self.hoje)
        usadas = regras.usos_art70(esp, registros, self.cfg["art70_datas"])
        for o in faltas:
            if o.data == anterior and regras.art70_disponivel(o.data, usadas):
                alerta = regras.alerta_feriado(esp, o.data, self.hoje)
                prazo = self.prazo_resposta()
                resp = None
                if self.interativo:
                    from ponto.janelas import perguntar_art70
                    resp = perguntar_art70(o.data, alerta, prazo, len([u for u in usadas if u.year == o.data.year]))
                usar = resp == "sim" or (resp is None and not alerta)
                log.info("Falta %s: resposta=%s alerta=%s -> art70=%s", o.data, resp, alerta, usar)
                o.detalhe += f" | Resposta: {resp or 'sem resposta'}" + (" | Alerta de feriado" if alerta else "")
                if usar:
                    o.tipo = "art70"
                    usadas.add(o.data)
            else:
                motivo = "não é o dia útil anterior" if o.data != anterior else "limite do art. 70 atingido"
                o.detalhe += f" | Art. 70 não oferecido: {motivo}"
            saldo = regras.montar_texto(o, esp.nome, esp.matricula, saldo)
            if o.modelo == 7:
                self.avisos.append(f"Saldo insuficiente em {br(o.data)}: {o.detalhe}")
            self.protocolar(o)

    def prazo_resposta(self):
        return datetime.combine(self.hoje, datetime.min.time()).replace(hour=self.cfg["prazo"][0], minute=self.cfg["prazo"][1])

    def perguntar_saldo(self, o, saldo):
        """Saldo atual não cobre o desconto integral: a (pedir mesmo assim), b (modelo 7) ou
        c (deixar pendente). Sem resposta até o prazo, ou sem tela, fica a opção c."""
        if not self.interativo:
            return "c"
        from ponto.janelas import perguntar_opcoes
        resp = perguntar_opcoes(
            "Bot do Ponto: saldo insuficiente",
            f"O saldo do banco de horas não cobre o desconto de {br(o.data)}.",
            (f"Em {br(o.data)} o tempo a mais passou do limite e foi pedido como inclusão no banco. "
             f"Agora falta pedir o desconto de {min_para_hm(o.minutos)} do atraso ou saída antecipada, "
             f"mas o saldo disponível hoje é {min_para_hm(saldo)}."),
            [("a", "a) Pedir o desconto integral mesmo assim"),
             ("b", "b) Descontar o saldo e pedir compensação posterior do resto (modelo 7)"),
             ("c", "c) Não pedir agora: perguntar de novo na próxima execução")],
            self.prazo_resposta(),
            "Sem resposta até o prazo, o bot segue a opção c.")
        log.info("Saldo insuficiente em %s: resposta=%s", o.data, resp)
        return resp or "c"

    def mostrar_resumo(self):
        if not (self.avisos or self.feitos):
            log.info("Nenhuma ocorrência nova e nada a conferir.")
            return
        linhas = [f"Execução de {br(self.hoje)}" + ("  (MODO SIMULAÇÃO: nada foi protocolado)" if self.cfg["simulacao"] else ""), ""]
        if self.avisos:
            linhas += ["ATENÇÃO:"] + [f"  {a}" for a in self.avisos] + [""]
        if self.feitos:
            linhas += ["Realizado:"] + [f"  {f}" for f in self.feitos]
        for l in linhas:
            log.info(l)
        if self.interativo:
            from ponto.janelas import resumo
            resumo(linhas)


def executar_teste(cfg, pdf_esp, pdf_bh, hoje):
    """Roda a análise com PDFs locais, sem navegador e sem protocolar."""
    cfg = dict(cfg, simulacao=True)

    class DocFalso:
        simulacao = True
        def abrir_protocolo(self, a, t): return "SIMULAÇÃO", ""
        def movimentar(self, c, t): pass

    ex = Execucao(cfg, hoje, interativo=False)
    ex.doc = DocFalso()
    esp, bh = ler_espelho(pdf_esp), ler_banco_horas(pdf_bh)
    regs = planilha.ler_todos(ex.pasta_just)
    ex.conferir_rh(regs, esp, bh)
    ex.analisar(regs, esp, bh)
    ex.mostrar_resumo()
    return ex


def executar(cfg):
    from playwright.sync_api import sync_playwright
    from ponto import credenciais
    from ponto.eservidor import REL_BANCO_HORAS, REL_ESPELHO, EServidor
    from ponto.umdoc import UmDoc

    hoje = date.today()
    cred = credenciais.carregar()
    if not cred:
        from ponto.janelas import pedir_credenciais
        cred = pedir_credenciais()
        if not cred:
            log.error("Credenciais não informadas. Encerrando.")
            return
        credenciais.salvar(cred)
    ex = Execucao(cfg, hoje)
    regs = planilha.ler_todos(ex.pasta_just)
    ini = ex.inicio_espelho(regs)
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(str(PERFIL), headless=not cfg["mostrar"], accept_downloads=True)
        try:
            ex.esv = EServidor(ctx, cred["esv_usuario"], cred["esv_senha"])
            ex.esv.login()
            pdf_esp = ex.esv.emitir(REL_ESPELHO, ini, hoje, PASTA_ESPELHOS / f"Espelho_{ini:%d-%m-%Y}_a_{hoje:%d-%m-%Y}.pdf")
            pdf_bh = ex.esv.emitir(REL_BANCO_HORAS, date(hoje.year, 1, 1), hoje, PASTA_ESPELHOS / f"BancoHoras_{hoje:%d-%m-%Y}.pdf")
            esp, bh = ler_espelho(pdf_esp), ler_banco_horas(pdf_bh)
            ex.doc = UmDoc(ctx, cred["doc_email"], cred["doc_senha"], PASTA_LOGS, cfg["simulacao"])
            ex.conferir_rh(regs, esp, bh)
            ex.analisar(regs, esp, bh)
        except Exception as e:
            log.exception("Falha na execução")
            ex.avisos.append(f"Falha na execução: {e}. Veja o log em {PASTA_LOGS}.")
        finally:
            if ex.doc is not None:
                ex.doc.sair()
            ctx.close()
    ex.mostrar_resumo()


def testar_login():
    """Abre o navegador do bot, faz o login automático no 1Doc, mostra o resultado e desloga."""
    from playwright.sync_api import sync_playwright
    from ponto import credenciais
    from ponto.janelas import resumo
    from ponto.umdoc import UmDoc
    cred = credenciais.carregar()
    if not cred:
        resumo(["Usuário e senha ainda não configurados. Rode o trocar_senha.bat."])
        return
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(str(PERFIL), headless=False)
        doc = UmDoc(ctx, cred["doc_email"], cred["doc_senha"], PASTA_LOGS, simulacao=True)
        try:
            doc._abrir_formulario()
            msg = ["Login automático no 1Doc funcionou: o formulário de protocolo abriu.",
                   "Clique em OK para o bot deslogar e fechar o navegador."]
        except Exception as e:
            log.exception("Teste de login falhou")
            msg = [f"O login automático no 1Doc falhou: {e}", "Me envie o log e o print da pasta logs."]
        resumo(msg, titulo="Bot do Ponto: teste de login no 1Doc")
        doc.sair()
        ctx.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configurar", action="store_true")
    ap.add_argument("--testar-login", action="store_true")
    ap.add_argument("--teste", nargs=2, metavar=("ESPELHO", "BANCO"))
    ap.add_argument("--hoje")
    a = ap.parse_args()
    configurar_log()
    try:
        cfg = ler_config()
    except criterios.CriteriosInvalidos as e:
        linhas = ["O bot parou antes de analisar o ponto: há critérios inválidos no config.ini.",
                  "Corrija estas linhas da seção [criterios] e rode de novo:", ""] + [f"  {x}" for x in e.erros]
        for l in linhas:
            log.error(l)
        if not (a.teste or a.configurar or a.testar_login):
            from ponto.janelas import resumo
            resumo(linhas, titulo="Bot do Ponto: corrija o config.ini")
        if not (a.configurar or a.testar_login):
            return
        cfg = None
    try:
        if a.configurar:
            from ponto import credenciais
            from ponto.janelas import pedir_credenciais
            d = pedir_credenciais()
            if d:
                credenciais.salvar(d)
                log.info("Credenciais salvas.")
            return
        if a.testar_login:
            testar_login()
            return
        if a.teste:
            executar_teste(cfg, a.teste[0], a.teste[1], de_br(a.hoje) if a.hoje else date.today())
            return
        if date.today().weekday() >= 5:
            log.info("Fim de semana: nada a fazer.")
            return
        executar(cfg)
    except Exception:
        log.error(traceback.format_exc())


if __name__ == "__main__":
    main()
