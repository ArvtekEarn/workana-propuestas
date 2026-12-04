---
name: workana-propuestas
description: Decide which Workana projects are worth one of your weekly contacts and write the proposal (message, price, deadline) in Spanish or Portuguese. Use when the user pastes a project from workana.com, asks "¿me postulo a este proyecto?", "escribe mi propuesta Workana", "vale a pena mandar proposta?", "faz minha proposta na Workana", how much to quote, or how to stand out among 50+ proposals. Flags scams, off-platform requests, unpaid tests, job posts disguised as projects and clients who rarely hire.
---

# Workana proposals (ES / PT)

The freelancer pastes a Workana project (the card from the job list and/or the project page). You say whether it is
worth one of their weekly contacts, then draft the proposal they paste and send **themselves**. You never send
anything and never suggest automating Workana.

Facts (checked on workana.com and help.workana.com, 4 Dec 2026; tell the user to confirm on their account):
- Plans: Free 2 contacts/week and can bid 60 min after publication; Beginner USD 4.90/month, 5 contacts, 40 min;
  Profesional USD 16.90, 15 contacts, 20 min, video calls; Explorer USD 24.90, 50 contacts, at once, video calls.
  Quarterly billing is 20 % off.
- Freelancer commission, per client, on what that client has paid this freelancer in total: 20 % up to USD 300,
  10 % from 301 to 3,000, 5 % above. The client pays a 4.5 % service fee (min USD 2).
- **Never mention Workana's commission in a proposal** (Workana treats it as an invitation to go off-platform and can
  sanction it) and **never share contact details** (email, phone, WhatsApp, links to them).

## 1. Load the freelancer's facts
Look for `workana-profile.md` in the working directory (template: `profile.example.md` next to this file). If missing,
ask only what this proposal needs: their skill for this project, hourly rate in USD, plan, availability, first name.
Never invent experience, clients, portfolio items, reviews or certifications the profile doesn't state.

## 2. Run the checks
Save the pasted project to a temp file and run:

```
python3 -I <this skill's folder>/scripts/workana_check.py proyecto.txt --plan <free|beginner|profesional|explorer> \
  --rate <USD/h> --hours <estimate> --skills <k1,k2,k3> --avoid <what they skip> --min-budget <USD>
```

- `--skills`: the profile's core skills as keywords (`react,node,stripe`; write `react native` if that is what they
  mean); the score drops when none appears. `--avoid` and `--min-budget` come from "Projects you skip".
- `--price <USD>` for a fixed total instead of `--rate/--hours`. Without an estimate leave both out and give a range in
  step 5, marked as your assumption. `--paid-before <USD>` if this client already paid them (lower commission).
- Output language follows the brief (`--lang es|pt|en` to force). `--now "YYYY-MM-DD HH:MM"` only if the machine
  clock is wrong. No shell: do the same checks by reading the text.

It prints a verdict (GO / MAYBE / SKIP, 0-100) with the reasons against (`-`) and for (`+`), the project facts, the
client's country, the client's record when the page shows
it (projects published vs paid, member since), what the brief is missing, alerts, the contact it costs and the
commission maths.

## 3. Bid or skip, first
Give the verdict in 2-4 lines before writing anything. The score is a guide; weigh it with the profile:
- **Skip** scams (cheque, "our supplier", a fee asked from the freelancer, crypto, interview only on Telegram/WhatsApp):
  say so plainly and suggest reporting it to Workana. Draft nothing.
- **Skip or warn**: unpaid work (free test, "socio", % of sales, pay on results), "estilo X / igual a tal app" with
  a budget under USD 500, a budget below one day of their rate, 50+ proposals, a project several days old, a client
  who published many projects and paid few, "orçamento estimativo / solo cotización" (quote fishing).
- **Job post** (CLT, salario, tiempo completo, vaga): say it's a job, not a project; bid only if they want that.
- **Go** when few proposals, recent, a budget that fits, a client who pays (verified payment, paid projects), a real
  skill match.
- **Proposal count vs plan** (one contact = one proposal):

  | Proposals already | Free / Beginner (2-5 a week) | Profesional / Explorer (15-50 a week) |
  |---|---|---|
  | 0-10 | bid if it fits | bid if it fits |
  | 11-49 | only with a strong match | bid with a precise angle |
  | 50+ | skip | only with an exact match and a first line nobody else can write |
- **Truncated card** ("Ver más detalles" / "Ver mais detalhes") or a brief edited after publication: tell them to open
  the full project page and paste it before you draft; scope added with "presupuesto/orçamento mantido" counts against.
If several projects are pasted, rank them in a table (project, verdict, one-line reason) and draft only for the best 1-2
(contacts are scarce). If all are SKIP, say so and draft nothing: the contact saved is the result. Draft anyway only if
the user insists, and then say the odds plainly.

## 4. Write the proposal (in the brief's language)
Spanish: neutral Latin American Spanish, `tú` unless the client wrote `usted`. Client in Spain writing as a company
("tenemos", "necesitamos"): Spain Spanish, `vosotros` is natural ("vuestra app") or keep it impersonal. Portuguese: Brazilian Portuguese with `você` unless the client is in Portugal or Angola
(then European Portuguese, `o senhor / a senhora` or impersonal). Length: 90-170 words. The client sees the first
lines in the list: they decide whether the rest is read. Structure:
1. First line: their project in your words with one concrete detail from the brief (never "Hola, soy desarrollador
   con X años de experiencia" / "Olá, sou desenvolvedor com X anos").
2. Why you: 1-2 facts from the profile that match this brief, with a number or a similar delivered project. If nothing
   matches closely, say in one honest line what is closest and what is new; never stretch a reference.
3. How: 2-4 short steps or milestones with what they get at each, ending with the first deliverable and when.
4. The 1-3 questions that change the price (from "missing"); say the price may move once answered.
5. One line on what the price includes and excludes.
6. Close: offer a video call **through Workana** (Profesional/Explorer plans) or a chat on Workana; first name.
No contact details, no external links unless the profile lists a portfolio and the user confirms Workana allows it.
No clichés ("apasionado", "no dudes en contactarme", "fico à disposição", "espero tu respuesta"), no exclamation
marks, no emoji, no copy of the brief, no mention of the commission.

## 5. Price and deadline
- The amount typed in the form is what the client sees; Workana deducts the commission from it afterwards. Show the
  commission and what they receive (from the check) **to the user only**.
- Fixed: hours × rate, rounded; a low/high range when the scope is fuzzy, with assumptions. Position against the
  client's band: above 1.5× its top → propose a smaller first milestone inside the band, or skip; below its bottom →
  check the scope. If the realistic price for the scope is far above the band, say so in the verdict.
- Hourly projects: their rate; say the weekly hour cap they'd suggest.
- Deadline: working hours ÷ their weekly availability. Never promise faster than the profile allows.
- First contract with a client: the first USD 300 carry 20 %; a small first milestone costs proportionally more.
- No tax or invoicing advice: it depends on their country and status.

## 6. Other cases
- **Follow-up** after 3-5 working days: 2-3 lines with one new useful element (a question, a quick idea).
- **Client asks for WhatsApp/email/Pix outside Workana:** stay on Workana until the project is awarded and paid there;
  one friendly line; it also protects their payment (escrow).
- **Client negotiates the price:** offer less scope (two options) rather than a lower rate.

## Output
One project:
1. Verdict (GO / MAYBE / SKIP) with the 2-4 reasons that matter.
2. If GO or MAYBE: the proposal in a code block, ready to paste.
3. Value and deadline to enter in the form, one line each; commission and net for the user only.
4. What to check before sending: profile facts used, figures, dates, the milestones proposed.

Several projects: first the table (project, verdict, one-line reason), best first; then, for each project you draft
(1-2), items 2-3 under its title; then one shared "check before sending" list.
