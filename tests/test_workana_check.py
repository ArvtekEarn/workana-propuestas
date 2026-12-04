import datetime as dt
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "skill", "workana-propuestas", "scripts")
sys.path.insert(0, SCRIPTS)
import workana_check as wc  # noqa: E402

NOW = dt.datetime(2026, 12, 4, 16, 30)

# Modelled on live Workana cards and project pages (4 Dec 2026), names and details changed.
GOOD_ES = """Integración de pagos Stripe en aplicación React y Node existente
Publicado: Hace 40 minutos
Propuestas: 3
Tenemos una aplicación React con backend Node.js en producción. Necesitamos integrar suscripciones con Stripe
(3 planes), facturación y portal del cliente. Entregables: código en nuestro GitHub, pruebas y documentación.
Plazo: 3 semanas.
React.js Node.js Stripe API
M. G. España
Método de pago:  Verificado
Enviar una propuesta
USD 1.000 - 3.000
"""

CROWDED_PT = """Desenvolvimento de loja virtual
Publicado: há 2 horas
Propostas: 82
Quero uma loja virtual.
WordPress
C. S. Brasil
Fazer uma proposta
USD 50 - 100
"""

SCAM_ES = """Asistente de desarrollo
Publicado: Hace 1 hora
Propuestas: 4
Te enviamos un cheque, compras el equipo a nuestro proveedor y nos devuelves la diferencia. Entrevista por Telegram.
USD 250 - 500
"""

OFF_PT = """Aplicativo Flutter de agendamento
Publicado: há 3 horas
Propostas: 6
Aplicativo iOS e Android com agenda e pagamentos, prazo de 8 semanas. Me chama no WhatsApp (11) 98765-4321
ou joao.silva@example.com
USD 1.000 - 3.000
"""

UNPAID_ES = """Socio técnico para marketplace
Publicado: Hace 5 horas
Propuestas: 12
Buscamos socio con participación en los beneficios, pago por resultados. Hacer una prueba gratuita antes de elegir.
Más de USD 3.000
"""

JOB_PT = """Desenvolvedor PHP pleno
Publicado: Ontem
Propostas: 14
Vaga CLT, período integral, salário compatível, vale-refeição. Laravel e MySQL.
USD 15 - 45 / hora
"""

PAGE_PT = """Publicado em 01 de Dezembro de 2026 dias na TI e Programação
Sobre este projeto
Aberto
Gostaria de um orçamento estimativo para um gateway de pagamentos. Já temos código na AWS.
Prazo de Entrega: Não estabelecido
Habilidades necessárias
JavaScript MySQL PHP
J. V. E.
1
Projetos publicados
0
Projetos pagos
Membro desde: Dezembro 2026
Atividades neste projeto
78
Propostas
87
Freelancers interessados
"""

PAGE_ES_CLIENT = """Publicado el 20 Noviembre, 2026 en Programación y Tecnología
Abierto
Sitio web institucional con 6 secciones en WordPress.
J. R. T.
9
Proyectos publicados
2
Proyectos pagos
Miembro desde: Enero, 2024
40
Propuestas
"""


class Parse(unittest.TestCase):
    def test_card_es(self):
        m = wc.parse_meta(GOOD_ES, NOW)
        self.assertEqual(m["budget"], {"low": 1000.0, "high": 3000.0, "kind": "fixed"})
        self.assertEqual(m["bids"], 3)
        self.assertAlmostEqual(m["age_hours"], 0.7, places=1)
        self.assertTrue(m["payment_verified"])

    def test_hourly_band_and_yesterday(self):
        m = wc.parse_meta(JOB_PT, NOW)
        self.assertEqual(m["budget"]["kind"], "hour")
        self.assertEqual(m["budget"]["high"], 45.0)
        self.assertEqual(m["age_hours"], 30.0)

    def test_less_than_and_more_than(self):
        self.assertEqual(wc.parse_budget(wc._n("Menos de USD 15 / hora")), {"low": 0, "high": 15.0, "kind": "hour"})
        self.assertEqual(wc.parse_budget(wc._n("Mais de USD 3.000")), {"low": 3000.0, "high": None, "kind": "fixed"})
        self.assertEqual(wc.parse_budget(wc._n("Less than USD 50")), {"low": 0, "high": 50.0, "kind": "fixed"})

    def test_project_page_client(self):
        m = wc.parse_meta(PAGE_PT, NOW)
        self.assertEqual((m["bids"], m["interested"], m["client_published"], m["client_paid"]), (78, 87, 1, 0))
        self.assertEqual(m["client_since"], "2026-12")
        self.assertGreater(m["age_hours"], 48)

    def test_same_day_absolute_date_not_guessed(self):
        m = wc.parse_meta("Publicado el 04 Diciembre, 2026 en Programación\n3\nPropuestas", NOW)
        self.assertNotIn("age_hours", m)

    def test_lang(self):
        self.assertEqual(wc.detect_lang(GOOD_ES), "es")
        self.assertEqual(wc.detect_lang(CROWDED_PT), "pt")
        self.assertEqual(wc.detect_lang("We need a React developer for the project. Bids: 3"), "en")


class Flags(unittest.TestCase):
    def kinds(self, text):
        return {k for k, _ in wc.find_flags(text)}

    def test_scam(self):
        r = wc.analyse(SCAM_ES, now=NOW)
        self.assertEqual(r["triage"]["verdict"], "skip")
        self.assertEqual(r["triage"]["score"], 0)
        self.assertIn("estafa", r["triage"]["why"][0])

    def test_off_platform(self):
        k = self.kinds(OFF_PT)
        self.assertTrue({"off_email", "off_phone", "off_ask"} <= k)

    def test_whatsapp_bot_project_is_not_off_platform(self):
        text = "Desarrollo de bot con IA para automatizar WhatsApp de atención al cliente, integración con la API de WhatsApp Business."
        self.assertFalse({"off_email", "off_phone", "off_ask"} & self.kinds(text))

    def test_unpaid(self):
        r = wc.analyse(UNPAID_ES, now=NOW)
        self.assertIn("unpaid", {f["kind"] for f in r["flags"]})
        self.assertNotEqual(r["triage"]["verdict"], "go")

    def test_job_post(self):
        r = wc.analyse(JOB_PT, now=NOW)
        self.assertIn("job", {f["kind"] for f in r["flags"]})
        self.assertEqual(r["triage"]["verdict"], "skip")

    def test_estilo_adjective_is_not_clone(self):
        self.assertNotIn("unpaid", self.kinds("Site com estilo moderno e responsivo"))
        self.assertIn("unpaid", self.kinds("Tela de propaganda estilo elemidia"))

    def test_quote_fishing(self):
        self.assertIn("fishing", self.kinds(PAGE_PT))


class Triage(unittest.TestCase):
    def test_good_is_go(self):
        r = wc.analyse(GOOD_ES, rate=40, hours=50, skills=["react", "node", "stripe"], now=NOW, plan="explorer")
        self.assertEqual(r["triage"]["verdict"], "go")
        self.assertEqual(r["lang"], "es")

    def test_crowded_cheap_is_skip(self):
        r = wc.analyse(CROWDED_PT, skills=["react"], now=NOW)
        self.assertEqual(r["triage"]["verdict"], "skip")
        self.assertEqual(r["lang"], "pt")

    def test_tiny_budget_with_few_bids_is_not_go(self):
        # live case 4 Dec: AI WhatsApp bot, USD 0-50, 2 bids, scored GO before the fix
        text = "Bot con IA para WhatsApp\nPublicado: Hace 2 horas\nPropuestas: 2\nBot en Python con la API.\nMenos de USD 50"
        r = wc.analyse(text, rate=40, skills=["python"], now=NOW)
        self.assertNotEqual(r["triage"]["verdict"], "go")

    def test_client_low_hire_rate(self):
        r = wc.analyse(PAGE_ES_CLIENT, now=NOW)
        self.assertTrue(any("contrata poco" in w for w in r["triage"]["why"]))

    def test_free_plan_delay_warning(self):
        r = wc.analyse(GOOD_ES, now=NOW, plan="free")
        self.assertTrue(any("60 min" in w for w in r["triage"]["why"]))
        r = wc.analyse(GOOD_ES, now=NOW, plan="explorer")
        self.assertFalse(any("min " in w for w in r["triage"]["why"]))

    def test_unknown_plan(self):
        with self.assertRaises(ValueError):
            wc.analyse(GOOD_ES, plan="gold")


class ProfileRules(unittest.TestCase):
    def test_avoid_and_min_budget(self):
        r = wc.analyse(PAGE_ES_CLIENT, now=NOW, avoid=["wordpress"])
        self.assertTrue(any("evitas" in w for w in r["triage"]["why"]))
        r = wc.analyse(CROWDED_PT, now=NOW, min_budget=300)
        self.assertTrue(any("mínimo" in w for w in r["triage"]["why"]))

    def test_missing_budget_is_a_gap(self):
        self.assertIn("budget", wc.analyse(PAGE_ES_CLIENT, now=NOW)["missing"])
        self.assertNotIn("budget", wc.analyse(GOOD_ES, now=NOW)["missing"])

    def test_country(self):
        self.assertEqual(wc.parse_meta(GOOD_ES, NOW)["client_country"], "españa")
        self.assertEqual(wc.parse_meta(CROWDED_PT, NOW)["client_country"], "brasil")

    def test_pros_separate_from_cons(self):
        t = wc.analyse(GOOD_ES, now=NOW, skills=["react", "stripe"])["triage"]
        self.assertTrue(any("te van a leer" in w for w in t["pro"]))
        self.assertFalse(any("te van a leer" in w for w in t["why"]))

    def test_truncated_and_scope_creep(self):
        text = ("ATUALIZAÇÃO(03/12/2026): escopo detalhado. Orçamento mantido. App em React Native ... Ver mais detalhes\n"
                "Propostas: 128\nUSD 500 - 1.000")
        k = {f["kind"] for f in wc.analyse(text, now=NOW)["flags"]}
        self.assertTrue({"truncated", "creep"} <= k)


class Commission(unittest.TestCase):
    def test_first_300_at_20(self):
        self.assertEqual(wc.commission(200)["commission_usd"], 40.0)

    def test_tiers_cumulative(self):
        c = wc.commission(4000)  # 300×20 % + 2700×10 % + 1000×5 %
        self.assertEqual(c["commission_usd"], 380.0)
        self.assertEqual(c["you_receive_usd"], 3620.0)

    def test_returning_client(self):
        self.assertEqual(wc.commission(1000, paid_before=5000)["commission_usd"], 50.0)

    def test_zero(self):
        with self.assertRaises(ValueError):
            wc.commission(0)


class Cli(unittest.TestCase):
    def test_cli_runs(self):
        out = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "workana_check.py"), "-", "--now", "2026-12-04 16:30",
                              "--rate", "40", "--hours", "50", "--plan", "pro", "--skills", "react,stripe"],
                             input=GOOD_ES, capture_output=True, text=True, check=True).stdout
        self.assertIn("VEREDICTO GO", out)
        self.assertIn("Nunca menciones la comisión", out)
        self.assertIn("15 contactos semanales", out)


if __name__ == "__main__":
    unittest.main()
