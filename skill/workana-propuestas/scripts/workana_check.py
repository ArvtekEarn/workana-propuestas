#!/usr/bin/env python3
"""Offline triage of a Workana project: bid or skip, client risk, brief gaps, warnings, commission maths.

Usage:
  workana_check.py proyecto.txt [--price 800 | --rate 25 --hours 30] [--plan free|beginner|profesional|explorer]
                   [--skills react,node] [--paid-before 0] [--now "2026-12-04 16:00"] [--lang es|pt|en] [--json]
  cat proyecto.txt | workana_check.py -
Paste the project as text: the card from the job list (title, "Publicado", "Propuestas/Propostas", budget line,
client, "Método de pago") and/or the project page ("Proyectos publicados", "Proyectos pagos", "Miembro desde").
Spanish, Portuguese or English pages. Stdlib only. Nothing leaves the machine. Amounts in USD, as Workana shows them.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata

# Plans checked on workana.com/es/plans, 4 Dec 2026: weekly contacts, minutes after publication before you can bid,
# price per month in USD (monthly billing).
PLANS = {
    "free": {"contacts_week": 2, "delay_min": 60, "usd_month": 0.0},
    "beginner": {"contacts_week": 5, "delay_min": 40, "usd_month": 4.90},
    "profesional": {"contacts_week": 15, "delay_min": 20, "usd_month": 16.90},
    "explorer": {"contacts_week": 50, "delay_min": 0, "usd_month": 24.90},
}
PLAN_ALIASES = {"pro": "profesional", "profissional": "profesional", "professional": "profesional"}

# Freelancer commission (help.workana.com article 360041235874, checked 4 Dec 2026): by what this client has already
# paid this freelancer in total, in USD: up to 300 → 20 %, 301-3000 → 10 %, over 3000 → 5 %.
TIERS = [(300.0, 0.20), (3000.0, 0.10), (float("inf"), 0.05)]

MONTHS = {}
for i, names in enumerate([("enero", "janeiro", "january"), ("febrero", "fevereiro", "february"), ("marzo", "março", "march"),
                           ("abril", "april"), ("mayo", "maio", "may"), ("junio", "junho", "june"), ("julio", "julho", "july"),
                           ("agosto", "august"), ("septiembre", "setiembre", "setembro", "september"),
                           ("octubre", "outubro", "october"), ("noviembre", "novembro", "november"),
                           ("diciembre", "dezembro", "december")]):
    for n in names:
        MONTHS[n] = i + 1

GAPS = {
    "goal": [r"\bobjetivo", r"\bentregables?\b", r"\bentreg[aá]veis\b", r"\bdeliverables?\b", r"\bfuncionalidad", r"\bfuncionalidade",
             r"\brequisitos\b", r"\bescopo\b", r"\balcance\b", r"\bscope\b", r"\bm[oó]dulos?\b", r"\bpantallas?\b", r"\btelas?\b",
             r"\bp[aá]ginas?\b", r"\bsecci[oó]n", r"\bse[cç][aã]o", r"\bfeatures?\b", r"\b\d+\s?(?:productos|produtos|products)\b"],
    "deadline": [r"\d+\s?(?:d[ií]as?|semanas?|mes(?:es)?|meses|days?|weeks?|months?)\b", r"\burgente?\b", r"\burgent\b",
                 r"\bplazo\b(?!.{0,20}no definido)", r"\bprazo\b(?!.{0,20}n[aã]o estabelecido)", r"\bdeadline\b",
                 r"\bantes de\b", r"\blo antes posible\b", r"\bo quanto antes\b", r"\basap\b"],
    "tech": [r"\bwordpress\b", r"\bshopify\b", r"\bwoocommerce\b", r"\breact", r"\bvue\b", r"\bangular\b", r"\bphp\b",
             r"\blaravel\b", r"\bpython\b", r"\bdjango\b", r"\bnode", r"\bflutter\b", r"\bkotlin\b", r"\bswift\b", r"\bjava\b",
             r"\bc\+\+", r"\bc#", r"\.net\b", r"\bsql\b", r"\bmysql\b", r"\bpostgres", r"\bmongo", r"\bfirebase\b", r"\bsupabase\b",
             r"\baws\b", r"\bazure\b", r"\bgcp\b", r"\bdocker\b", r"\bapi\b", r"\bexpo\b", r"\bnext\.?js\b", r"\bpower bi\b",
             r"\bexcel\b", r"\bsolidity\b", r"\bsolana\b", r"\brust\b", r"\bwix\b", r"\bodoo\b", r"\bn8n\b", r"\bios\b", r"\bandroid\b",
             r"\bc[oó]digo existente\b", r"\bj[aá] temos c[oó]digo\b", r"\bsistema actual\b", r"\bsistema atual\b"],
}

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+|00)\d[\d\s().-]{8,}\d|\(\d{2}\)\s?9?\d{4}-?\d{4}")
OFF_PLATFORM = [r"(?:me chama|chama|ll[aá]mame|escr[ií]beme|cont[aá]ct(?:a|e)me|me contacta|fale comigo|me escreva|contact me|text me|message me)"
                r"\s+(?:no|por|pelo|en|al|via|on)\s+(?:whats|wpp|zap|telegram|signal|skype|email|e-mail|correo|celular)",
                r"\bfuera de workana\b", r"\bfora da workana\b", r"\boutside workana\b", r"\bsin workana\b", r"\bsem a workana\b",
                r"\bpago directo\b(?!s)", r"\bpagamento direto\b", r"\bpix direto\b"]
SCAM = {
    "cheque / overpayment to send back": [r"\bcheque\b", r"\bdevolver la diferencia\b", r"\bdevolver a diferen[cç]a\b"],
    "buy equipment or software from 'our supplier'": [r"nuestro proveedor", r"nosso fornecedor", r"our (?:vendor|supplier)"],
    "fee asked from the freelancer": [r"\b(?:pagar|abonar|pague)\s+(?:una |uma |a )?(?:tasa|taxa|inscri[cç]|cuota|matr[ií]cula)",
                                      r"\bfee to (?:join|apply|start)\b", r"\bdep[oó]sito (?:previo|de garant[ií]a) del freelancer"],
    "payment in crypto": [r"\busdt\b", r"\bpago en cripto", r"\bpagamento em cripto", r"\bpaid in crypto"],
    "interview by chat app only": [r"entrevista (?:por|via|pelo|en) (?:telegram|whatsapp|signal)"],
}
UNPAID = {
    "free test or sample before selection": [r"\bprueba gratu?ita\b", r"\bteste gr[aá]tis\b", r"\bteste gratuito\b", r"\bfree (?:test|sample|trial)\b",
                                             r"\bsin costo (?:inicial|de prueba)\b", r"\bmuestra gratis\b", r"\bamostra gr[aá]tis\b"],
    "paid in equity / % of sales / on results": [r"\bsocio\b", r"\bs[oó]cio\b", r"\bparticipa[cç][aã]o (?:nos|en los) (?:lucros|beneficios)",
                                                 r"\bporcentaje de (?:las )?ventas\b", r"\bporcentagem (?:das|de) vendas\b", r"\bequity\b",
                                                 r"\ba comisi[oó]n\b", r"\bsolo comisi[oó]n\b", r"\bs[oó] comiss[aã]o\b", r"\bpor resultados?\b",
                                                 r"\bcuando (?:se )?venda\b", r"\bquando vender\b", r"\bad honorem\b", r"\bvoluntari"],
    "'like this site/app' with no spec": [r"\bestilo (?!de\b|moderno|moderna|minimalista|profesional|profissional|limpio|limpo|corporativo|visual|clean|elegante)\w+", r"\bigual (?:a|ao|al) (?:site|sitio|app|aplicativo)\b", r"\bcomo (?:el|o) (?:sitio|site) (?:de|del)\b",
                                          r"\bclon(?:e|ar)\b", r"\bsimilar a\b", r"\bsemelhante a\b", r"\blike (?:this|the) (?:site|app)\b"],
}
QUOTE_FISHING = [r"or[cç]amento estimativo", r"presupuesto estimativo", r"solo (?:quiero|necesito) (?:una )?cotizaci[oó]n",
                 r"s[oó] (?:quero|preciso de) (?:um )?or[cç]amento", r"\bquanto custaria\b", r"\bcu[aá]nto costar[ií]a\b",
                 r"\bjust a quote\b", r"\brough estimate\b"]
JOB = [r"\bclt\b", r"\bcarteira assinada\b", r"\bvaga\b", r"\bsal[aá]rio\b", r"\bcontrato indefinido\b", r"\btiempo completo\b",
       r"\bperiodo integral\b", r"\bper[ií]odo integral\b", r"\bfull[- ]time\b", r"\bcontrata-se\b", r"\bse contrata\b",
       r"\bjornada (?:laboral|de trabalho)\b", r"\bhorario de oficina\b", r"\bhor[aá]rio comercial\b", r"\bbeneficios de ley\b",
       r"\bvale[- ]refei[cç][aã]o\b", r"\bplanilla\b"]

MSG = {
    "en": {
        "avoid": "you skip projects with: {x}",
        "min_budget": "budget (max USD {hi}) below your minimum (USD {m})",
        "truncated": "card is cut (\"view more\"): open the full project page before deciding",
        "creep": "scope grew after publication but the budget stayed the same",
        "budget_day": "the client's whole budget (max USD {hi}) is less than one day at your rate (USD {r:g}/h)",
        "closed": "project closed", "scam": "likely scam: {x}", "unpaid": "unpaid work risk: {x}",
        "job": "looks like a salaried job (hours, salary, contract), not a project",
        "off_email": "off-platform: an email address is in the brief", "off_phone": "off-platform: a phone number is in the brief",
        "off_ask": "off-platform: asks to talk or pay outside Workana", "off_note": " (answer on Workana only; sharing contacts can get you sanctioned)",
        "fishing": "client asks for an estimate only: many bids, often no hire",
        "bids_many": "{n} proposals already: yours will be buried unless the angle is very precise",
        "bids_some": "{n} proposals already", "bids_few": "only {n} proposal(s): you will be read",
        "interest": "{n} freelancers interested: more proposals are coming",
        "old": "published {d:.0f} days ago: the client has often chosen already",
        "fresh": "published {h:.1f} h ago: early is an advantage",
        "plan_late": "on your plan you can only bid {m} min after publication; dozens of proposals arrive in the first hour",
        "budget_tiny": "budget ≤ USD {hi}: little room to scope and deliver",
        "hourly_low": "hourly band ≤ USD {hi}/h",
        "rate_high": "your rate (USD {r:g}/h) is above the client's band (max USD {hi}/h)",
        "price_high": "your price (USD {p:g}) is well above the client's band (max USD {hi})",
        "price_low": "your price (USD {p:g}) is below the client's band: check the scope",
        "budget_big": "budget ≥ USD 3,000",
        "vague": "very vague brief (missing: {x})",
        "client_new": "new client: {pub} project(s) published, {paid} paid",
        "client_never_paid": "client has published {pub} projects and paid {paid}: low hire rate",
        "client_good": "client has paid {paid} of {pub} projects",
        "member_new": "client account created this month",
        "pay_verified": "payment method verified", "pay_unverified": "payment method not verified (or not shown)",
        "skills_none": "none of your skills ({x}) appears in the project",
        "skills_many": "skills in common: {x}", "skills_one": "skill in common: {x}",
        "kind": "format (fixed / hourly) differs from what you look for",
    },
    "es": {
        "avoid": "evitas proyectos con: {x}",
        "min_budget": "presupuesto (máx. USD {hi}) por debajo de tu mínimo (USD {m})",
        "truncated": "la descripción está cortada (\"ver más detalles\"): abre el proyecto completo antes de decidir",
        "creep": "el alcance creció después de publicar pero el presupuesto sigue igual",
        "budget_day": "todo el presupuesto (máx. USD {hi}) es menos que un día a tu tarifa (USD {r:g}/h)",
        "closed": "proyecto cerrado", "scam": "probable estafa: {x}", "unpaid": "riesgo de trabajo no pagado: {x}",
        "job": "parece un empleo (horario, salario, contrato), no un proyecto",
        "off_email": "fuera de la plataforma: hay un email en el proyecto", "off_phone": "fuera de la plataforma: hay un teléfono en el proyecto",
        "off_ask": "fuera de la plataforma: pide hablar o pagar fuera de Workana", "off_note": " (responde solo en Workana; compartir contactos puede traer sanción)",
        "fishing": "el cliente solo pide una estimación: muchas propuestas, a menudo sin contratación",
        "bids_many": "ya hay {n} propuestas: la tuya quedará enterrada salvo un ángulo muy preciso",
        "bids_some": "ya hay {n} propuestas", "bids_few": "solo {n} propuesta(s): te van a leer",
        "interest": "{n} freelancers interesados: llegarán más propuestas",
        "old": "publicado hace {d:.0f} días: el cliente suele haber elegido ya",
        "fresh": "publicado hace {h:.1f} h: llegar temprano es una ventaja",
        "plan_late": "con tu plan solo puedes proponer {m} min después de la publicación; llegan decenas de propuestas en la primera hora",
        "budget_tiny": "presupuesto ≤ USD {hi}: poco margen para acotar y entregar",
        "hourly_low": "banda por hora ≤ USD {hi}/h",
        "rate_high": "tu tarifa (USD {r:g}/h) supera la banda del cliente (máx. USD {hi}/h)",
        "price_high": "tu precio (USD {p:g}) supera claramente la banda del cliente (máx. USD {hi})",
        "price_low": "tu precio (USD {p:g}) está por debajo de la banda: revisa el alcance",
        "budget_big": "presupuesto ≥ USD 3.000",
        "vague": "brief muy vago (falta: {x})",
        "client_new": "cliente nuevo: {pub} proyecto(s) publicado(s), {paid} pagado(s)",
        "client_never_paid": "el cliente publicó {pub} proyectos y pagó {paid}: contrata poco",
        "client_good": "el cliente pagó {paid} de {pub} proyectos",
        "member_new": "cuenta del cliente creada este mes",
        "pay_verified": "método de pago verificado", "pay_unverified": "método de pago no verificado (o no visible)",
        "skills_none": "ninguna de tus habilidades ({x}) aparece en el proyecto",
        "skills_many": "habilidades en común: {x}", "skills_one": "habilidad en común: {x}",
        "kind": "formato (precio fijo / por hora) distinto del que buscas",
    },
    "pt": {
        "avoid": "você evita projetos com: {x}",
        "min_budget": "orçamento (máx. USD {hi}) abaixo do seu mínimo (USD {m})",
        "truncated": "a descrição está cortada (\"ver mais detalhes\"): abra o projeto completo antes de decidir",
        "creep": "o escopo aumentou depois da publicação mas o orçamento ficou igual",
        "budget_day": "o orçamento inteiro (máx. USD {hi}) é menos que um dia no seu valor (USD {r:g}/h)",
        "closed": "projeto fechado", "scam": "provável golpe: {x}", "unpaid": "risco de trabalho não pago: {x}",
        "job": "parece uma vaga de emprego (horário, salário, CLT), não um projeto",
        "off_email": "fora da plataforma: há um e-mail no projeto", "off_phone": "fora da plataforma: há um telefone no projeto",
        "off_ask": "fora da plataforma: pede para falar ou pagar fora da Workana", "off_note": " (responda só na Workana; compartilhar contatos pode gerar sanção)",
        "fishing": "o cliente só pede uma estimativa: muitas propostas, muitas vezes sem contratação",
        "bids_many": "já há {n} propostas: a sua vai se perder, a não ser com um ângulo muito preciso",
        "bids_some": "já há {n} propostas", "bids_few": "só {n} proposta(s): você será lido",
        "interest": "{n} freelancers interessados: mais propostas vão chegar",
        "old": "publicado há {d:.0f} dias: o cliente muitas vezes já escolheu",
        "fresh": "publicado há {h:.1f} h: chegar cedo é uma vantagem",
        "plan_late": "no seu plano você só pode enviar {m} min depois da publicação; dezenas de propostas chegam na primeira hora",
        "budget_tiny": "orçamento ≤ USD {hi}: pouca margem para definir e entregar",
        "hourly_low": "faixa por hora ≤ USD {hi}/h",
        "rate_high": "seu valor (USD {r:g}/h) está acima da faixa do cliente (máx. USD {hi}/h)",
        "price_high": "seu preço (USD {p:g}) está bem acima da faixa do cliente (máx. USD {hi})",
        "price_low": "seu preço (USD {p:g}) está abaixo da faixa: confira o escopo",
        "budget_big": "orçamento ≥ USD 3.000",
        "vague": "brief muito vago (falta: {x})",
        "client_new": "cliente novo: {pub} projeto(s) publicado(s), {paid} pago(s)",
        "client_never_paid": "o cliente publicou {pub} projetos e pagou {paid}: contrata pouco",
        "client_good": "o cliente pagou {paid} de {pub} projetos",
        "member_new": "conta do cliente criada este mês",
        "pay_verified": "método de pagamento verificado", "pay_unverified": "método de pagamento não verificado (ou não visível)",
        "skills_none": "nenhuma das suas habilidades ({x}) aparece no projeto",
        "skills_many": "habilidades em comum: {x}", "skills_one": "habilidade em comum: {x}",
        "kind": "formato (preço fixo / por hora) diferente do que você procura",
    },
}
DETAIL = {
    "en": {},
    "es": {"cheque / overpayment to send back": "cheque / devolver un excedente",
           "buy equipment or software from 'our supplier'": "comprar equipo o software a «nuestro proveedor»",
           "fee asked from the freelancer": "se pide un pago al freelancer", "payment in crypto": "pago en cripto",
           "interview by chat app only": "entrevista solo por mensajería",
           "free test or sample before selection": "prueba o muestra gratis antes de elegir",
           "paid in equity / % of sales / on results": "pago en participación / % de ventas / por resultados",
           "'like this site/app' with no spec": "«como tal sitio/app» sin especificación"},
    "pt": {"cheque / overpayment to send back": "cheque / devolver diferença",
           "buy equipment or software from 'our supplier'": "comprar equipamento ou software do «nosso fornecedor»",
           "fee asked from the freelancer": "cobrança de taxa do freelancer", "payment in crypto": "pagamento em cripto",
           "interview by chat app only": "entrevista só por mensageiro",
           "free test or sample before selection": "teste ou amostra grátis antes da escolha",
           "paid in equity / % of sales / on results": "pagamento em sociedade / % de vendas / por resultado",
           "'like this site/app' with no spec": "«igual a tal site/app» sem especificação"},
}
GAP_NAMES = {"en": {"goal": "goal / deliverables", "deadline": "deadline", "tech": "tech / existing system", "budget": "budget"},
             "es": {"goal": "objetivo / entregables", "deadline": "plazo", "tech": "tecnología / sistema existente", "budget": "presupuesto"},
             "pt": {"goal": "objetivo / entregáveis", "deadline": "prazo", "tech": "tecnologia / sistema existente", "budget": "orçamento"}}
LABELS = {
    "en": {"verdict": "VERDICT", "project": "project", "missing": "missing from the brief", "nothing": "nothing obvious",
           "alert": "ALERT", "cost": "cost of a proposal: 1 of your {c} weekly contacts ({plan} plan) and the time to write it",
           "price": "price USD {p:.2f}; Workana commission ≈ USD {c:.2f} ({rate}); you receive ≈ USD {n:.2f}. Never mention the commission in the proposal.",
           "client": "client"},
    "es": {"verdict": "VEREDICTO", "project": "proyecto", "missing": "falta en el brief", "nothing": "nada evidente",
           "alert": "ALERTA", "cost": "costo de una propuesta: 1 de tus {c} contactos semanales (plan {plan}) y el tiempo de escribirla",
           "price": "precio USD {p:.2f}; comisión Workana ≈ USD {c:.2f} ({rate}); recibes ≈ USD {n:.2f}. Nunca menciones la comisión en la propuesta.",
           "client": "cliente"},
    "pt": {"verdict": "VEREDITO", "project": "projeto", "missing": "falta no brief", "nothing": "nada evidente",
           "alert": "ALERTA", "cost": "custo de uma proposta: 1 dos seus {c} contatos semanais (plano {plan}) e o tempo de escrevê-la",
           "price": "preço USD {p:.2f}; comissão Workana ≈ USD {c:.2f} ({rate}); você recebe ≈ USD {n:.2f}. Nunca mencione a comissão na proposta.",
           "client": "cliente"},
}


def _n(text: str) -> str:
    return unicodedata.normalize("NFC", text).replace("\xa0", " ").replace(" ", " ").lower()


def _num(s: str) -> float:
    """'1.000' / '1,000' / '3.000,50' → float. Workana uses dot or comma as thousands separator."""
    s = s.strip()
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", s):
        return float(re.sub(r"[.,]", "", s))
    return float(s.replace(",", "."))


def detect_lang(text: str) -> str:
    t = _n(text)
    pt = len(re.findall(r"\b(?:não|você|projeto|propostas?|precisamos|aplicativo|são|também|ção|ções|há|para o|do|da|em)\b|ção\b", t))
    es = len(re.findall(r"\b(?:proyecto|propuestas?|necesitamos|aplicación|también|del|el|los|las|hace|para el|ción|ciones)\b|ción\b", t))
    en = len(re.findall(r"\b(?:the|and|we need|project|bids|with|for the|looking)\b", t))
    best = max((pt, "pt"), (es, "es"), (en, "en"))
    return best[1] if best[0] > 0 else "es"


NUM = r"(\d[\d.,]*)"
COUNTRIES = ["españa", "spain", "portugal", "brasil", "brazil", "angola", "mozambique", "moçambique", "méxico", "mexico",
             "argentina", "colombia", "chile", "perú", "peru", "uruguay", "paraguay", "venezuela", "ecuador", "bolivia",
             "guatemala", "costa rica", "panamá", "panama", "república dominicana", "honduras", "el salvador", "nicaragua",
             "estados unidos", "united states", "eua"]


def parse_budget(t: str) -> dict | None:
    hourly = r"\s*/\s*(?:hora|hour|h)\b"
    pats = [
        (rf"(?:menos de|less than|under)\s+usd\s*{NUM}(?:{hourly})", "below", "hour"),
        (rf"(?:m[aá]s de|mais de|over|more than)\s+usd\s*{NUM}(?:{hourly})", "above", "hour"),
        (rf"usd\s*{NUM}\s*[-–a]\s*{NUM}(?:{hourly})", "range", "hour"),
        (rf"(?:menos de|less than|under)\s+usd\s*{NUM}", "below", "fixed"),
        (rf"(?:m[aá]s de|mais de|over|more than)\s+usd\s*{NUM}", "above", "fixed"),
        (rf"usd\s*{NUM}\s*[-–]\s*{NUM}", "range", "fixed"),
    ]
    for pat, shape, kind in pats:
        if x := re.search(pat, t):
            if shape == "below":
                return {"low": 0, "high": _num(x.group(1)), "kind": kind}
            if shape == "above":
                return {"low": _num(x.group(1)), "high": None, "kind": kind}
            return {"low": _num(x.group(1)), "high": _num(x.group(2)), "kind": kind}
    return None


def parse_age_hours(t: str, now: dt.datetime | None) -> float | None:
    """Relative ('Hace 2 horas', 'há 40 minutos', 'Ontem', '15 hours ago') or absolute ('Publicado el 04 Diciembre, 2026')."""
    if re.search(r"publicad[oa]\s*:\s*(?:agora mesmo|ahora mismo|just now|reci[eé]n)", t) or re.search(r"published\s*:\s*just now", t):
        return 0.1
    if re.search(r"publicad[oa]\s*:\s*(?:ontem|ayer)|published\s*:\s*yesterday", t):
        return 30.0
    if x := re.search(r"(?:publicad[oa]|published)\s*:\s*(?:hace|h[aá]|about)?\s*(?:casi |quase |almost )?(un|una|uma|um|an?|\d+)\s+"
                      r"(minutos?|minutes?|horas?|hours?|d[ií]as?|days?|semanas?|weeks?|mes(?:es)?|meses|months?)", t):
        n = x.group(1)
        n = 1.0 if not n.isdigit() else float(n)
        unit = x.group(2)
        mult = 1 / 60 if unit.startswith("min") else 1 if unit.startswith(("hora", "hour")) else 24 if unit.startswith(("d", "day")) \
            else 168 if unit.startswith(("sem", "week")) else 720
        return n * mult
    if now and (x := re.search(r"publicad[oa] (?:el|em|on)\s+(\d{1,2})\s+(?:de\s+)?([a-zçé]+),?\s+(?:de\s+)?(\d{4})", t)):
        d, mon, y = x.groups()
        if mon in MONTHS:
            age = (now - dt.datetime(int(y), MONTHS[mon], int(d), 23, 59)).total_seconds() / 3600
            return age if age >= 24 else None  # the page gives no time of day: only "days old" is reliable
    return None


def parse_meta(text: str, now: dt.datetime | None = None) -> dict:
    t = _n(text)
    m: dict = {}
    if b := parse_budget(t):
        m["budget"] = b
    if x := re.search(r"(?:propuestas|propostas|bids)\s*:\s*(\d+)", t) or re.search(r"(\d+)\s*\n\s*(?:propuestas|propostas|proposals|bids)\b", t):
        m["bids"] = int(x.group(1))
    if x := re.search(r"(\d+)\s*\n?\s*freelancers (?:interesados|interessados|interested)", t):
        m["interested"] = int(x.group(1))
    if x := re.search(r"(\d+)\s*\n?\s*(?:proyectos|projetos|projects) publicados", t):
        m["client_published"] = int(x.group(1))
    if x := re.search(r"(\d+)\s*\n?\s*(?:proyectos|projetos|projects) pag(?:os|ados)|(\d+)\s*\n?\s*paid projects", t):
        m["client_paid"] = int(x.group(1) or x.group(2))
    if x := re.search(r"(?:miembro|membro|member) (?:desde|since)\s*:?\s*([a-zçé]+),?\s+(?:de\s+)?(\d{4})", t):
        if x.group(1) in MONTHS:
            m["client_since"] = f"{x.group(2)}-{MONTHS[x.group(1)]:02d}"
    if re.search(r"(?:m[eé]todo de pago|m[eé]todo de pagamento|payment method)\s*:\s*(?:verificado|verified)", t):
        m["payment_verified"] = True
    for c in COUNTRIES:
        if re.search(r"(?m)\b" + c + r"\s*$", t) or re.search(r"\b" + c + r"\s*\n\s*(?:m[eé]todo|place a bid|enviar|fazer|hacer)", t):
            m["client_country"] = c
            break
    age = parse_age_hours(t, now)
    if age is not None:
        m["age_hours"] = round(age, 1)
    if re.search(r"\b(?:cerrado|fechado|closed|cancelado|em andamento|en curso)\b", t[:600]) and not re.search(r"\b(?:abierto|aberto|open)\b", t):
        m["closed"] = True
    return m


def find_gaps(text: str) -> list[str]:
    t = _n(text)
    return [k for k, pats in GAPS.items() if not any(re.search(p, t) for p in pats)]


def find_flags(text: str) -> list[tuple[str, str]]:
    """List of (kind, detail). kind in scam, job, unpaid, off_email, off_phone, off_ask, fishing."""
    t = _n(text)
    out: list[tuple[str, str]] = []
    if EMAIL.search(text) and "@workana" not in t:
        out.append(("off_email", ""))
    if PHONE.search(text):
        out.append(("off_phone", ""))
    if any(re.search(p, t) for p in OFF_PLATFORM):
        out.append(("off_ask", ""))
    for label, pats in SCAM.items():
        if any(re.search(p, t) for p in pats):
            out.append(("scam", label))
    if any(re.search(p, t) for p in JOB):
        out.append(("job", ""))
    for label, pats in UNPAID.items():
        if any(re.search(p, t) for p in pats):
            out.append(("unpaid", label))
    if any(re.search(p, t) for p in QUOTE_FISHING):
        out.append(("fishing", ""))
    if re.search(r"(?:\.\.\.|…)\s*(?:ver m[aá]s detalles|ver mais detalhes|view more)", t):
        out.append(("truncated", ""))
    if re.search(r"\b(?:actualizaci[oó]n|atualiza[cç][aã]o|update)\b", t) and re.search(
            r"(?:or[cç]amento|presupuesto|budget) (?:mantido|se mantiene|sin cambios|unchanged|igual)", t):
        out.append(("creep", ""))
    return out


def commission(price: float, paid_before: float = 0.0) -> dict:
    """Workana freelancer commission on `price`, given what this client already paid you (USD).
    Assumption (the help article's worked example is an image): each tier rate applies to the part of the
    cumulative amount that falls in that tier. Workana's proposal form shows the exact figure."""
    if price <= 0:
        raise ValueError("price must be > 0")
    fee, start, end, lo = 0.0, paid_before, paid_before + price, 0.0
    for hi, rate in TIERS:
        part = max(0.0, min(end, hi) - max(start, lo))
        fee += part * rate
        lo = hi
    fee = round(fee, 2)
    eff = fee / price
    return {"price_usd": round(price, 2), "commission_usd": fee, "effective_rate": round(eff, 4),
            "you_receive_usd": round(price - fee, 2)}


def triage(meta: dict, flags: list[tuple[str, str]], gaps: list[str], lang: str, price: float | None = None,
           rate: float | None = None, plan: str = "free", skills: list[str] | None = None, text_n: str = "",
           kind_wanted: str | None = None, now: dt.datetime | None = None, avoid: list[str] | None = None,
           min_budget: float | None = None) -> dict:
    M = MSG[lang]
    score, why, pro = 50, [], []
    if meta.get("closed"):
        return {"score": 0, "verdict": "skip", "why": [M["closed"]]}
    scams = [M["scam"].format(x=DETAIL[lang].get(d, d)) for k, d in flags if k == "scam"]
    if scams:
        return {"score": 0, "verdict": "skip", "why": scams}
    for k, d in flags:
        if k == "unpaid":
            score -= 20; why.append(M["unpaid"].format(x=DETAIL[lang].get(d, d)))
        elif k == "job":
            score -= 30; why.append(M["job"])
        elif k in ("off_email", "off_phone", "off_ask"):
            score -= 10; why.append(M[k] + M["off_note"])
        elif k == "fishing":
            score -= 10; why.append(M["fishing"])
    bids = meta.get("bids")
    if bids is not None:
        if bids >= 50:
            score -= 20; why.append(M["bids_many"].format(n=bids))
        elif bids >= 20:
            score -= 10; why.append(M["bids_some"].format(n=bids))
        elif bids <= 4:
            score += 15; pro.append(M["bids_few"].format(n=bids))
    if (it := meta.get("interested")) and bids is not None and it - bids >= 15:
        why.append(M["interest"].format(n=it))
    age = meta.get("age_hours")
    if age is not None:
        if age > 72:
            score -= 15; why.append(M["old"].format(d=age / 24))
        elif age < 3:
            score += 10; pro.append(M["fresh"].format(h=age))
            delay = PLANS[plan]["delay_min"]
            if delay and age * 60 < delay:
                why.append(M["plan_late"].format(m=delay))
    b = meta.get("budget")
    if b and b["kind"] == "fixed" and b["high"] is not None and b["high"] <= 250:
        score -= 30 if b["high"] <= 50 else 20 if b["high"] <= 100 else 10
        why.append(M["budget_tiny"].format(hi=f"{b['high']:g}"))
    if rate and b and b["kind"] == "fixed" and b["high"] is not None and b["high"] < rate * 8:
        score -= 15; why.append(M["budget_day"].format(hi=f"{b['high']:g}", r=rate))
    if b and b["kind"] == "hour" and b["high"] is not None and b["high"] <= 15:
        score -= 15; why.append(M["hourly_low"].format(hi=f"{b['high']:g}"))
    if b and b["kind"] == "fixed" and b["low"] >= 3000:
        score += 5; pro.append(M["budget_big"])
    if rate and b and b["kind"] == "hour" and b["high"] is not None and rate > b["high"] * 1.2:
        score -= 10; why.append(M["rate_high"].format(r=rate, hi=f"{b['high']:g}"))
    if price and b and b["kind"] == "fixed":
        if b["high"] is not None and price > b["high"] * 1.5:
            score -= 10; why.append(M["price_high"].format(p=price, hi=f"{b['high']:g}"))
        elif price < b["low"]:
            why.append(M["price_low"].format(p=price))
    if len(gaps) >= 3:
        score -= 10; why.append(M["vague"].format(x=", ".join(GAP_NAMES[lang][g] for g in gaps)))
    pub, paid = meta.get("client_published"), meta.get("client_paid")
    if pub is not None and paid is not None:
        if pub <= 1 and paid == 0:
            why.append(M["client_new"].format(pub=pub, paid=paid))
        elif pub >= 4 and paid / pub < 0.25:
            score -= 10; why.append(M["client_never_paid"].format(pub=pub, paid=paid))
        elif paid >= 2:
            score += 10; pro.append(M["client_good"].format(pub=pub, paid=paid))
    if now and meta.get("client_since") == f"{now.year}-{now.month:02d}":
        score -= 5; why.append(M["member_new"])
    if meta.get("payment_verified"):
        score += 5; pro.append(M["pay_verified"])
    if skills is not None:
        hit = [k for k in skills if re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", text_n)]
        if not hit:
            score -= 25; why.append(M["skills_none"].format(x=", ".join(skills)))
        elif len(hit) >= 2:
            score += 10; pro.append(M["skills_many"].format(x=", ".join(hit)))
        else:
            pro.append(M["skills_one"].format(x=hit[0]))
    if avoid:
        hit = [k for k in avoid if re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", text_n)]
        if hit:
            score -= 30; why.append(M["avoid"].format(x=", ".join(hit)))
    if min_budget and b and b["kind"] == "fixed" and b["high"] is not None and b["high"] < min_budget:
        score -= 25; why.append(M["min_budget"].format(hi=f"{b['high']:g}", m=f"{min_budget:g}"))
    for k, _ in flags:
        if k == "creep":
            score -= 10; why.append(M["creep"])
    if kind_wanted and b and b["kind"] != kind_wanted:
        score -= 10; why.append(M["kind"])
    score = max(0, min(100, score))
    verdict = "go" if score >= 60 else "maybe" if score >= 35 else "skip"
    return {"score": score, "verdict": verdict, "why": why, "pro": pro}


def analyse(text: str, price: float | None = None, rate: float | None = None, hours: float | None = None,
            plan: str = "free", skills: list[str] | None = None, paid_before: float = 0.0, now: dt.datetime | None = None,
            lang: str | None = None, kind_wanted: str | None = None, avoid: list[str] | None = None,
            min_budget: float | None = None) -> dict:
    plan = PLAN_ALIASES.get(plan.lower(), plan.lower())
    if plan not in PLANS:
        raise ValueError(f"unknown plan {plan!r}: one of {', '.join(PLANS)}")
    lang = lang or detect_lang(text)
    if price is None and rate and hours:
        price = rate * hours
    meta, flags, gaps = parse_meta(text, now), find_flags(text), find_gaps(text)
    if "budget" not in meta:
        gaps.append("budget")
    out = {"lang": lang, "meta": meta, "missing": gaps, "flags": [{"kind": k, "detail": d} for k, d in flags],
           "triage": triage(meta, flags, gaps, lang, price, rate, plan, skills, _n(text), kind_wanted, now, avoid, min_budget),
           "plan": {"name": plan, **PLANS[plan]}}
    if price:
        out["price"] = commission(price, paid_before)
        if rate and hours:
            out["price"].update({"hourly_rate": rate, "hours": hours})
    return out


def flag_text(f: dict, lang: str) -> str:
    M = MSG[lang]
    k, d = f["kind"], f["detail"]
    if k in ("scam", "unpaid"):
        return M[k].format(x=DETAIL[lang].get(d, d))
    return M[k] + (M["off_note"] if k.startswith("off_") else "")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", help="project text, or - for stdin")
    ap.add_argument("--price", type=float, help="your fixed price in USD")
    ap.add_argument("--rate", type=float, help="your hourly rate in USD (with --hours for a total)")
    ap.add_argument("--hours", type=float, help="estimated hours")
    ap.add_argument("--plan", default="free", help="free | beginner | profesional | explorer (default free)")
    ap.add_argument("--skills", help="your core skills, comma-separated (e.g. react,node,stripe)")
    ap.add_argument("--paid-before", type=float, default=0.0, help="USD this client already paid you on Workana (lowers the commission)")
    ap.add_argument("--avoid", help="keywords you skip, comma-separated (e.g. wordpress,crypto)")
    ap.add_argument("--min-budget", type=float, help="lowest fixed budget you accept, USD")
    ap.add_argument("--kind", choices=["fixed", "hour"], help="the format you want")
    ap.add_argument("--now", help="current time 'YYYY-MM-DD HH:MM' (default: now)")
    ap.add_argument("--lang", choices=["es", "pt", "en"], help="output language (default: the brief's)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    now = dt.datetime.fromisoformat(a.now) if a.now else dt.datetime.now()
    skills = [k.strip().lower() for k in a.skills.split(",") if k.strip()] if a.skills else None
    avoid = [k.strip().lower() for k in a.avoid.split(",") if k.strip()] if a.avoid else None
    try:
        r = analyse(text, a.price, a.rate, a.hours, a.plan, skills, a.paid_before, now, a.lang, a.kind, avoid, a.min_budget)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0
    L, m, t = LABELS[r["lang"]], r["meta"], r["triage"]
    print(f"{L['verdict']} {t['verdict'].upper()} ({t['score']}/100)")
    for w in t["why"]:
        print(f"  - {w}")
    for w in t.get("pro", []):
        print(f"  + {w}")
    facts = []
    if b := m.get("budget"):
        unit = "/h" if b["kind"] == "hour" else ""
        if b["high"] is None:
            facts.append(f"> USD {b['low']:g}{unit}")
        elif not b["low"]:
            facts.append(f"< USD {b['high']:g}{unit}")
        else:
            facts.append(f"USD {b['low']:g}-{b['high']:g}{unit}")
    for k, lab in [("bids", {"es": "propuestas", "pt": "propostas", "en": "proposals"}),
                   ("interested", {"es": "interesados", "pt": "interessados", "en": "interested"})]:
        if k in m:
            facts.append(f"{m[k]} {lab[r['lang']]}")
    if "age_hours" in m:
        facts.append(f"{m['age_hours']:g} h")
    if facts:
        print(f"{L['project']}: " + ", ".join(facts))
    CL = {"en": ("published", "paid", "since"), "es": ("publicados", "pagados", "desde"), "pt": ("publicados", "pagos", "desde")}[r["lang"]]
    cl = []
    if "client_country" in m:
        cl.append(m["client_country"].title())
    if "client_published" in m:
        cl.append(f"{m['client_published']} {CL[0]}")
    if "client_paid" in m:
        cl.append(f"{m['client_paid']} {CL[1]}")
    if "client_since" in m:
        cl.append(f"{CL[2]} {m['client_since']}")
    if cl:
        print(f"{L['client']}: " + ", ".join(cl))
    print(f"{L['missing']}: " + (", ".join(GAP_NAMES[r['lang']][g] for g in r["missing"]) or L["nothing"]))
    for f in r["flags"]:
        print(f"{L['alert']} {flag_text(f, r['lang'])}")
    print(L["cost"].format(c=r["plan"]["contacts_week"], plan=r["plan"]["name"]))
    if p := r.get("price"):
        print(L["price"].format(p=p["price_usd"], c=p["commission_usd"], rate=f"{p['effective_rate']:.0%}", n=p["you_receive_usd"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
