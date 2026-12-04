# workana-propuestas — spec (Lab #29, GO given 4 Dec 2026)

**What:** free Agent Skill for freelancers on Workana (LatAm + Brazil, ES/PT). Paste a project: bid-or-skip triage,
client risk, proposal text in the brief's language, value/deadline for the form, net after commission, warnings.
**Sibling of** codeur-offres (#28, FR) and malt-replies (#27). Same pattern, other market and languages.

**Facts used (checked 4 Dec 2026 on the source):**
- Plans ([workana.com/es/plans](https://www.workana.com/es/plans)): Free 2 contacts/week, bid after 60 min; Beginner
  USD 4.90/month, 5, 40 min; Profesional USD 16.90, 15, 20 min; Explorer USD 24.90, 50, instant. Quarterly −20 %.
- Commission ([help 360041235874](https://help.workana.com/hc/es/articles/360041235874)): freelancer 20 % up to
  USD 300 paid by that client, 10 % 301-3,000, 5 % above; client 4.5 % (min USD 2). Mentioning the commission in a
  proposal can be sanctioned; contact details are forbidden
  ([help 360042088693](https://help.workana.com/hc/es/articles/360042088693)).
- Live IT listings 4 Dec (16 cards ES/PT): 0-128 proposals; most at 26-102 within 1-2 h; many bands < USD 100 or
  < USD 15/h. Project pages show client published/paid counts, member since, proposals, freelancers interested.

**Competitors:** none found for Workana (no extension, no skill, 4 Dec). Generic proposal writers target Upwork.

## v1 (built 4 Dec 2026)
- `SKILL.md`: triage rules, proposal structure (ES/PT registers), pricing with commission, follow-ups.
- `scripts/workana_check.py` (stdlib): parses cards and project pages in ES/PT/EN (budget fixed/hourly incl.
  "Menos de/Mais de", proposals, interested, age relative or absolute, client record, verified payment), gaps, flags
  (scam, off-platform without catching WhatsApp-bot projects, unpaid, clone, job post, quote fishing), score with plan
  delay and one-day-of-rate rule, --avoid / --min-budget, truncated-card and scope-creep alerts, client country, pros (+) apart from cons (-), tiered commission. Output in the brief's language. 29 tests.
- Live run on 16 cards: one false GO (AI WhatsApp bot, USD 0-50, 2 bids) fixed with graded small-budget penalties.

## Out of v1
Reading Workana automatically (Cloudflare, ToS), sending proposals, hosted service, tax advice.

## Distribution (needs his yes: public repo under ArvtekEarn)
Public repo + topics (workana, freelancer, propuestas, propostas, agent-skill), `npx skills add`, skills directories.
## Kill rule
6 weeks after public: < 20★ and no issue → archive.
## Exposure
MIT, as-is, nothing automated or sent. Not near his job.

## Test drive 4 Dec 2026 (helper as the assistant, 4 live projects, fictional React/Node profile, Profesional plan)
Proposals ES (168 words) and PT-BR (156) followed the rules; no invented facts. Found and fixed: positive reasons mixed
into SKIP lists, no missing-budget gap, "USD 0-50" display, English client line in ES output, no warning on truncated
cards or "escopo maior, orçamento mantido", profile skips not usable (`--avoid`, `--min-budget`), no client country
(needed for ES-Spain/PT-PT register), proposal-count thresholds unclear by plan (now a table), vosotros rule, no
multi-project output template. Result: the 128-proposal RN app moved MAYBE → SKIP. Not fixed: stated deadline not
parsed against availability (the skill does it in step 5).
