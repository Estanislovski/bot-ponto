"""Testes de aceitação das regras do Bot do Ponto (rodar com: python -m unittest)."""
import configparser
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from ponto import criterios, planilha, regras  # noqa: E402
from ponto.banco_horas import BancoHoras  # noqa: E402
from ponto.criterios import Criterios  # noqa: E402
from ponto.espelho import Dia, Espelho, Situacao  # noqa: E402


def m(hhmm):
    h, mi = hhmm.split(":")
    return int(h) * 60 + int(mi)


def dia(d, escala, *batidas, situacoes=()):
    ini, fim = escala.split("-")
    return Dia(d, m(ini), m(fim), [m(b) for b in batidas], list(situacoes))


SEG = date(2026, 12, 7)      # segunda-feira, escala 13:00-19:00
SEX = date(2026, 12, 4)      # sexta-feira, escala 09:00-15:00
SAB = date(2026, 12, 5)


def resumo(ocs):
    return [(o.tipo, o.minutos) for o in ocs]


class RegraBancoDeHoras(unittest.TestCase):
    """Histórias H3 e H7 (docs/historias.md)."""

    def test_tempo_a_mais_acima_do_limite_pede_inclusao_e_desconto_integrais(self):
        # caso real de 04/12/2026: atraso de 18 min e 35 min a mais
        ocs = regras.classificar_dia(dia(SEX, "09:00-15:00", "09:18", "15:35"))
        self.assertEqual(resumo(ocs), [("credito", 35), ("desconto", 18)])
        self.assertTrue(all(o.extra.get("integral") for o in ocs))

    def test_tempo_a_mais_igual_ao_limite_segue_a_regra_atual(self):
        ocs = regras.classificar_dia(dia(SEG, "13:00-19:00", "13:15", "19:20"))
        self.assertEqual(resumo(ocs), [("compensado", 15)])

    def test_tempo_a_mais_menor_que_o_atraso_desconta_a_diferenca(self):
        ocs = regras.classificar_dia(dia(SEG, "13:00-19:00", "13:30", "19:15"))
        self.assertEqual(resumo(ocs), [("desconto", 15)])

    def test_atraso_dentro_da_tolerancia_nao_gera_nada(self):
        self.assertEqual(regras.classificar_dia(dia(SEG, "13:00-19:00", "13:10", "19:00")), [])

    def test_hora_extra_sem_atraso_so_conta_acima_do_limite(self):
        self.assertEqual(regras.classificar_dia(dia(SEG, "13:00-19:00", "13:00", "19:20")), [])
        self.assertEqual(resumo(regras.classificar_dia(dia(SEG, "13:00-19:00", "13:00", "19:25"))), [("credito", 25)])

    def test_credito_integral_nao_usa_a_sobra_calculada_pelo_ponto(self):
        d = dia(SEX, "09:00-15:00", "09:18", "15:35",
                situacoes=[Situacao("016", "Horas Extras N Autorizada", 17), Situacao("103", "Atraso", 18)])
        credito = regras.classificar_dia(d)[0]
        self.assertIsNone(regras.ja_sanado(credito, d, BancoHoras()))
        self.assertEqual(credito.minutos, 35)


class CriteriosDoConfig(unittest.TestCase):
    """História H8."""

    def test_criterios_personalizados_mudam_a_analise(self):
        crit = Criterios(tolerancia=5, limite_he=30)
        self.assertEqual(resumo(regras.classificar_dia(dia(SEG, "13:00-19:00", "13:08", "19:00"), crit)), [("desconto", 8)])
        self.assertEqual(regras.classificar_dia(dia(SEG, "13:00-19:00", "13:00", "19:25"), crit), [])

    def _ler(self, **valores):
        cfg = configparser.ConfigParser()
        cfg.read_string(criterios.TEXTO_SECAO)
        for k, v in valores.items():
            cfg["criterios"][k] = v
        return criterios.ler(cfg)

    def test_valores_padrao_do_ini(self):
        self.assertEqual(self._ler(), criterios.PADRAO)

    def test_valor_invalido_para_com_a_linha_a_corrigir(self):
        with self.assertRaises(criterios.CriteriosInvalidos) as e:
            self._ler(tolerancia_minutos="dez", inicio_hora_noturna="25:00", peso_dia_util="")
        texto = " ".join(e.exception.erros)
        for chave in ("tolerancia_minutos", "inicio_hora_noturna", "peso_dia_util"):
            self.assertIn(chave, texto)

    def test_secao_ausente_e_acrescentada_com_os_padroes(self):
        with tempfile.TemporaryDirectory() as t:
            ini = Path(t) / "config.ini"
            ini.write_text("[geral]\nmodo = real\n", encoding="utf-8")
            self.assertTrue(criterios.garantir_secao(ini))
            self.assertFalse(criterios.garantir_secao(ini))
            cfg = configparser.ConfigParser()
            cfg.read(ini, encoding="utf-8")
            self.assertEqual(criterios.ler(cfg), criterios.PADRAO)


class HoraNoturnaEPesos(unittest.TestCase):
    """História H9."""

    def test_minutos_noturnos_atravessando_a_meia_noite(self):
        p = criterios.PADRAO
        self.assertEqual(criterios.minutos_noturnos(m("21:00"), m("23:00"), p), 60)
        self.assertEqual(criterios.minutos_noturnos(m("04:00"), m("06:00"), p), 60)
        self.assertEqual(criterios.minutos_noturnos(m("13:00"), m("19:00"), p), 0)

    def test_credito_esperado_com_hora_noturna(self):
        ocs = regras.classificar_dia(dia(SEG, "13:00-19:00", "13:00", "22:30"))
        self.assertEqual(resumo(ocs), [("credito", 210)])
        self.assertEqual(ocs[0].extra["noturnos"], 30)
        self.assertEqual(regras.credito_esperado(SEG, 210, set(), noturnos=30), 180 * 1.5 + 30 * 2)

    def test_dia_nao_util_e_feriado_usam_o_peso_maior(self):
        self.assertEqual(regras.credito_esperado(SAB, 60, set()), 120)
        self.assertEqual(regras.credito_esperado(SEG, 60, {SEG}), 120)
        self.assertEqual(regras.credito_esperado(SAB, 60, set(), Criterios(peso_noturno=3), noturnos=60), 180)


class PlanilhaAnual(unittest.TestCase):
    """História H10."""

    def test_planilhas_por_periodo_viram_uma_por_ano_sem_duplicar(self):
        from ponto.regras import Ocorrencia
        with tempfile.TemporaryDirectory() as t:
            pasta = Path(t)
            o1 = Ocorrencia(date(2026, 11, 10), "desconto", 12)
            o2 = Ocorrencia(date(2026, 12, 20), "credito", 30)
            o3 = Ocorrencia(date(2027, 1, 5), "credito", 25)
            # simula os arquivos antigos (16 a 15), com uma linha repetida nos dois
            for nome, ocs in (("Justificativas_16-10-2026_a_15-11-2026.xlsx", [o1]),
                              ("Justificativas_16-12-2026_a_15-01-2027.xlsx", [o1, o2, o3])):
                planilha._novo(pasta / nome)
                from openpyxl import load_workbook
                wb = load_workbook(pasta / nome)
                for o in ocs:
                    wb.active.append([o.data.strftime("%d/%m/%Y"), "", "", "", o.minutos, "", 0, "", "", "",
                                      "", "", "", "", o.chave, None])
                wb.save(pasta / nome)
            movidos = planilha.migrar(pasta)
            self.assertEqual(len(movidos), 2)
            self.assertTrue((pasta / "Justificativas_2026.xlsx").exists())
            self.assertTrue((pasta / "Justificativas_2027.xlsx").exists())
            regs = planilha.ler_todos(pasta)
            self.assertEqual(sorted(r["chave"] for r in regs), sorted([o1.chave, o2.chave, o3.chave]))
            self.assertEqual(len(list((pasta / "antigas").glob("*.xlsx"))), 2)
            self.assertEqual(planilha.migrar(pasta), [])


class DiaJaAnalisado(unittest.TestCase):
    """História H11: o que já foi analisado não é refeito."""

    def _executar(self, registros_previos, d):
        import bot_ponto

        class DocFalso:
            def abrir_protocolo(self, a, t):
                return "SIMULAÇÃO", ""

        with tempfile.TemporaryDirectory() as t:
            bot_ponto.PASTA_JUST = Path(t)
            cfg = {"simulacao": True, "desde": date(2026, 1, 1), "art70_datas": [], "prazo": (20, 0),
                   "dias_conf": 10, "crit": criterios.PADRAO}
            ex = bot_ponto.Execucao(cfg, date(2026, 12, 8), interativo=False)
            ex.doc = DocFalso()
            esp = Espelho(date(2026, 12, 1), date(2026, 12, 8), "1", "TESTE", {d.data: d})
            bh = BancoHoras(saldo=0)
            ex.analisar(registros_previos, esp, bh)
            return ex.feitos, ex.avisos

    def test_dia_compensado_antes_da_regra_nova_nao_e_refeito(self):
        d = dia(SEX, "09:00-15:00", "09:18", "15:35")
        previo = [{"data": SEX, "chave": f"{SEX.isoformat()}|compensado", "obs": "", "protocolo": "1", "modelo": 3,
                   "minutos": 18, "situacao": "Aguardando conferência", "desconto_saldo": None}]
        feitos, _ = self._executar(previo, d)
        self.assertEqual(feitos, [])

    def test_sem_saldo_e_sem_resposta_o_desconto_fica_pendente(self):
        d = dia(SEX, "09:00-15:00", "09:18", "15:35",
                situacoes=[Situacao("016", "Horas Extras N Autorizada", 35), Situacao("103", "Atraso", 18)])
        feitos, avisos = self._executar([], d)
        self.assertEqual(len(feitos), 1)                 # só a inclusão foi protocolada
        self.assertIn("Crédito BH", feitos[0])
        self.assertIn("pendente", avisos[0])


if __name__ == "__main__":
    unittest.main()
