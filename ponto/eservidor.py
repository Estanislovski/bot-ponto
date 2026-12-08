"""Automação do e-Servidor (somente emissão de relatórios; nada é editado)."""
import logging
from pathlib import Path

from .util import br

BASE = "https://cacador.e-publica.net/e-servidor/web/"
REL_ESPELHO = 27        # Apuração Colaborador
REL_BANCO_HORAS = 30    # Banco de Horas Analítico
log = logging.getLogger("bot")


class EServidor:
    def __init__(self, contexto, usuario, senha):
        self.ctx, self.usuario, self.senha = contexto, usuario, senha
        self.page = contexto.new_page()

    def _fechar_aviso_sessao(self):
        ok = self.page.get_by_role("button", name="OK")
        if ok.count() and ok.first.is_visible():
            ok.first.click()

    def login(self):
        p = self.page
        p.goto(BASE + "#/login")
        p.wait_for_load_state("networkidle")
        self._fechar_aviso_sessao()
        if "#/login" not in p.url:
            return
        p.locator("input:not([type=password])").first.fill(self.usuario)
        p.locator("input[type=password]").first.fill(self.senha)
        p.get_by_role("button", name="Entrar").click()
        p.wait_for_url("**#/dashboard/**", timeout=30000)
        log.info("Login no e-Servidor feito.")

    def _data(self, nome, valor):
        campo = self.page.get_by_role("textbox", name=nome)
        campo.click()
        campo.press("Control+A")
        campo.type(br(valor), delay=40)
        campo.press("Tab")

    def emitir(self, relatorio, inicio, fim, destino: Path, tentativa=1):
        p = self.page
        p.goto(BASE + f"#/dashboard/report/{relatorio}")
        p.wait_for_load_state("networkidle")
        if "#/login" in p.url:
            self.login()
            p.goto(BASE + f"#/dashboard/report/{relatorio}")
        p.get_by_role("button", name="Emitir relatório").wait_for(timeout=30000)
        self._data("Data Inicial", inicio)
        self._data("Data Final", fim)
        p.get_by_role("button", name="Emitir relatório").click()
        try:
            p.get_by_text("Fazer download").wait_for(timeout=60000)
        except Exception:
            if tentativa < 2:
                log.warning("Relatório não abriu; tentando novo login.")
                self._fechar_aviso_sessao()
                self.login()
                return self.emitir(relatorio, inicio, fim, destino, tentativa + 1)
            raise
        with p.expect_download(timeout=60000) as dl:
            p.get_by_text("Fazer download").click()
        destino.parent.mkdir(parents=True, exist_ok=True)
        dl.value.save_as(str(destino))
        log.info("Relatório %s salvo em %s", relatorio, destino)
        return destino
