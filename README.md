# workana-propuestas

A free Agent Skill for freelancers on [Workana](https://www.workana.com) (Spanish and Portuguese). Paste a project:
you get **bid or skip** (is it worth one of your 2-50 weekly contacts?), then a proposal in Spanish or Portuguese
ready to paste, the value and deadline to enter, and what you keep after Workana's 20 / 10 / 5 % commission.
It flags scams, off-platform requests, unpaid "free test" work, job posts disguised as projects, quote fishing and
clients who publish a lot and pay little. You send the proposal yourself. Nothing is sent, scraped or automated.

Unofficial; not affiliated with Workana.

## Why
On 4 Dec 2026, IT projects on Workana had 30-130 proposals within the first hours. The Free plan gives 2 contacts a
week and lets you bid only 60 minutes after publication. Spending those contacts on the right projects, with a
specific first line, is most of the game.

## Install
- **Any agent (Claude Code, Cursor, Codex…):** `npx skills add ArvtekEarn/workana-propuestas`
- **Claude Code plugin:** `/plugin install workana-propuestas --marketplace ArvtekEarn/arvtek-skills`
- **Claude Code (manual):** copy `skill/workana-propuestas/` to `~/.claude/skills/workana-propuestas/`.
- **Claude.ai (web, desktop app; Free plan too):** download [`workana-propuestas.zip`](https://github.com/ArvtekEarn/workana-propuestas/releases/latest/download/workana-propuestas.zip), then in Claude: Customize → Skills → **+** → Upload a skill. Code execution must be on (Settings → Capabilities). Paste your filled-in profile into the chat, or into a Project's instructions so it stays.
- Copy `profile.example.md` to `workana-profile.md` in your working folder and fill it in.

Then: « ¿Me postulo a este proyecto de Workana? … » / « Vale a pena mandar proposta nesse projeto? … »

## The checker alone
```
python3 skill/workana-propuestas/scripts/workana_check.py proyecto.txt --plan profesional --rate 40 --hours 50 --skills react,node,stripe
```
```
VEREDICTO GO (90/100)
  + solo 3 propuesta(s): te van a leer
  + publicado hace 0.7 h: llegar temprano es una ventaja
  + método de pago verificado
  + habilidades en común: react, node, stripe
proyecto: USD 1000-3000, 3 propuestas, 0.7 h
cliente: España
falta en el brief: nada evidente
costo de una propuesta: 1 de tus 15 contactos semanales (plan profesional) y el tiempo de escribirla
precio USD 2000.00; comisión Workana ≈ USD 230.00 (12%); recibes ≈ USD 1770.00. Nunca menciones la comisión en la propuesta.
```
Spanish, Portuguese or English pages; output in the brief's language. Stdlib only, offline.
Tests: `python3 -m unittest discover tests`.

The commission is an estimate (tiers applied to the part of the client's cumulative payments that falls in each);
Workana's proposal form shows the exact figure.

## License
MIT.
