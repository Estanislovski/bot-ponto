"""Automação do 1Doc (Protocolos Servidores): abrir protocolo e movimentar protocolo existente."""
import html
import logging
import re
from datetime import datetime

from .textos import ASSUNTOS

BASE = "https://cacador.1doc.com.br/b.php"
URL_NOVO = BASE + "?pg=wp/wp&itd=12"
URL_CONSULTA = BASE + "?pg=wp/wp&consulta=1&codigo={codigo}&itd=12"
RE_PROTOCOLO = re.compile(r"Protocolo Servidor\s+([\d.]+/\d{4})")
RE_CODIGO = re.compile(r"C[óo]digo n[ºo°]\s*([\d.]+)")
log = logging.getLogger("bot")


def para_html(texto):
    return "".join(f"<p>{html.escape(l)}</p>" for l in texto.split("\n"))


class UmDoc:
    def __init__(self, contexto, email, senha, pasta_logs, simulacao=False):
        self.ctx, self.email, self.senha = contexto, email, senha
        self.pasta_logs, self.simulacao = pasta_logs, simulacao
        self.page = contexto.new_page()

    def _print(self, nome):
        try:
            arq = self.pasta_logs / f"{datetime.now():%Y-%m-%d_%H%M%S}_{nome}.png"
            self.page.screenshot(path=str(arq), full_page=True)
            return arq
        except Exception:
            return None

    def _visivel(self, seletor):
        loc = self.page.locator(seletor)
        for i in range(loc.count()):
            if loc.nth(i).is_visible():
                return loc.nth(i)
        return None

    def _clicar_botao(self, texto, campo_reserva):
        """Clica no botão pelo texto (button, input submit ou link). Se não achar, aperta Enter no campo."""
        p = self.page
        alvo = None
        for loc in (p.get_by_role("button", name=re.compile(texto, re.I)),
                    p.locator(f"input[type=submit][value*='{texto}' i]"),
                    p.get_by_role("link", name=re.compile(f"^\\s*{texto}", re.I))):
            for i in range(loc.count()):
                if loc.nth(i).is_visible():
                    alvo = loc.nth(i)
                    break
            if alvo:
                break
        try:
            if alvo:
                alvo.click(timeout=10000)
            else:
                campo_reserva.press("Enter")
        except Exception:
            campo_reserva.press("Enter")

    def _login_se_preciso(self):
        p = self.page
        p.wait_for_timeout(1500)
        sel_email = "input[type=email], input[placeholder*='mail' i], input[name*='mail' i], input[id*='mail' i]"
        sel_senha = "input[type=password]"
        email, senha = self._visivel(sel_email), self._visivel(sel_senha)
        if not email and not senha:
            return  # já está logado
        log.info("1Doc pediu login.")
        # Passo 1: e-mail e Prosseguir
        if email and not senha:
            email.fill(self.email)
            self._clicar_botao("Prosseguir", email)
            try:
                p.locator("input[type=password]:visible").first.wait_for(state="visible", timeout=20000)
            except Exception:
                arq = self._print("login_1doc_sem_campo_senha")
                raise RuntimeError(f"No login do 1Doc, depois do e-mail a tela de senha não apareceu (print: {arq}).")
            senha = self._visivel(sel_senha)
            email = self._visivel(sel_email)
        # Passo 2: senha e Entrar
        if email and not email.input_value():
            email.fill(self.email)
        senha.fill(self.senha)
        self._clicar_botao("Entrar", senha)
        try:
            p.wait_for_load_state("networkidle", timeout=30000)
            p.locator("input[type=password]:visible").first.wait_for(state="detached", timeout=20000)
        except Exception:
            pass
        if self._visivel(sel_senha):
            arq = self._print("login_1doc_falhou")
            raise RuntimeError("O 1Doc não aceitou o login. Confira e-mail e senha com o trocar_senha.bat "
                               f"ou faça o login manual com o login_manual.bat (print: {arq}).")
        log.info("Login no 1Doc feito.")

    def _abrir_formulario(self):
        p = self.page
        p.goto(URL_NOVO)
        p.wait_for_load_state("networkidle")
        self._login_se_preciso()
        if not p.locator("#id_assunto").count():
            p.goto(URL_NOVO)
            p.wait_for_load_state("networkidle")
        prosseguir = p.get_by_role("button", name=re.compile("Prosseguir", re.I))
        if not p.locator("#id_assunto").count() and prosseguir.count():
            prosseguir.first.click()
            p.wait_for_load_state("networkidle")
        p.locator("#id_assunto").wait_for(state="attached", timeout=30000)
        p.wait_for_function("window.tinymce && tinymce.get('conteudo') && tinymce.get('conteudo').initialized", timeout=30000)

    def _confirmar_envio(self):
        """Depois de Protocolar/Enviar, o 1Doc abre a janela 'Confirma?'. Clica em Enviar nela."""
        p = self.page
        modal = p.locator(".modal:visible, .bootbox:visible, [role=dialog]:visible").filter(has_text=re.compile("Confirma", re.I))
        try:
            modal.first.wait_for(state="visible", timeout=15000)
        except Exception:
            log.info("Janela de confirmação não apareceu; seguindo.")
            return
        botao = modal.first.get_by_role("button", name=re.compile(r"^\s*Enviar\s*$", re.I))
        if not botao.count():
            botao = modal.first.locator("button, a.btn, input[type=submit]").filter(has_text=re.compile("Enviar", re.I))
        botao.first.click()
        log.info("Confirmação 'Enviar' clicada.")
        try:
            modal.first.wait_for(state="hidden", timeout=15000)
        except Exception:
            pass

    def _preencher_texto(self, texto):
        self.page.evaluate("t => { const ed = tinymce.get('conteudo'); ed.setContent(t); ed.save(); }", para_html(texto))

    def abrir_protocolo(self, assunto, texto):
        """Abre o protocolo e devolve (numero, codigo)."""
        p = self.page
        self._abrir_formulario()
        id_assunto = ASSUNTOS[assunto]
        p.evaluate("""v => { const s = document.getElementById('id_assunto'); s.value = v;
                     if (window.jQuery) { jQuery(s).val(v).trigger('change'); }
                     else { s.dispatchEvent(new Event('change', {bubbles: true})); } }""", id_assunto)
        escolhido = p.evaluate("() => document.getElementById('id_assunto').value")
        if escolhido != id_assunto:
            raise RuntimeError(f"Não consegui selecionar o assunto {assunto}.")
        self._preencher_texto(texto)
        if self.simulacao:
            arq = self._print(f"simulacao_{assunto.replace(' ', '_')}")
            log.info("[SIMULAÇÃO] Formulário preenchido e NÃO enviado (%s). Print: %s", assunto, arq)
            p.goto("about:blank")
            return "SIMULAÇÃO", ""
        p.locator("#enviar_documento_wp").click()
        self._confirmar_envio()
        p.wait_for_load_state("networkidle", timeout=60000)
        p.wait_for_timeout(3000)
        corpo = p.inner_text("body")
        m, c = RE_PROTOCOLO.search(corpo), RE_CODIGO.search(corpo)
        if not m:
            arq = self._print("protocolo_sem_numero")
            raise RuntimeError(f"Enviei o protocolo, mas não encontrei o número na tela (print: {arq}).")
        numero = m.group(1)
        codigo = c.group(1).replace(".", "") if c else ""
        log.info("Protocolo aberto: %s (código %s)", numero, codigo)
        return numero, codigo

    def movimentar(self, codigo, texto):
        """Interage no mesmo protocolo (cobrança)."""
        p = self.page
        p.goto(URL_CONSULTA.format(codigo=codigo))
        p.wait_for_load_state("networkidle")
        self._login_se_preciso()
        if "consulta=1" not in p.url:
            p.goto(URL_CONSULTA.format(codigo=codigo))
            p.wait_for_load_state("networkidle")
        p.wait_for_function("window.tinymce && tinymce.get('conteudo') && tinymce.get('conteudo').initialized", timeout=30000)
        self._preencher_texto(texto)
        if self.simulacao:
            arq = self._print("simulacao_cobranca")
            log.info("[SIMULAÇÃO] Cobrança preenchida e NÃO enviada. Print: %s", arq)
            p.goto("about:blank")
            return
        p.locator("#enviar_documento_wp").click()
        self._confirmar_envio()
        p.wait_for_load_state("networkidle", timeout=60000)
        log.info("Cobrança enviada no protocolo de código %s", codigo)


    def sair(self):
        """Desloga do 1Doc ao final da execução e apaga a sessão do 1Doc do navegador do bot."""
        p = self.page
        saiu = False
        try:
            p.goto(URL_NOVO)
            p.wait_for_load_state("networkidle")
            links = p.locator("a[href*='logout' i], a[href*='sair' i], a[href*='logoff' i]")
            if not links.count():
                for toggle in (p.locator(".dropdown-toggle:visible"), p.get_by_role("button", name=re.compile("Menu", re.I))):
                    if toggle.count():
                        toggle.first.click()
                        p.wait_for_timeout(800)
                        break
                links = p.get_by_role("link", name=re.compile(r"^\s*Sair\s*$", re.I))
            if links.count():
                href = links.first.get_attribute("href")
                if href and not href.startswith("javascript"):
                    p.goto(href if href.startswith("http") else "https://cacador.1doc.com.br/" + href.lstrip("/"))
                else:
                    links.first.click()
                p.wait_for_load_state("networkidle")
                saiu = True
        except Exception as e:
            log.warning("Não consegui clicar em Sair no 1Doc: %s", e)
        try:
            restantes = [c for c in self.ctx.cookies() if "1doc" not in c.get("domain", "")]
            self.ctx.clear_cookies()
            if restantes:
                self.ctx.add_cookies(restantes)
        except Exception as e:
            log.warning("Não consegui apagar os cookies do 1Doc: %s", e)
        log.info("Logout do 1Doc %s; sessão do 1Doc apagada do navegador do bot.",
                 "feito pelo botão Sair" if saiu else "feito apagando a sessão")
