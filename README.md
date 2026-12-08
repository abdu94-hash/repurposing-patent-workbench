# Repurposing Patent Workbench

[![Licence: PolyForm Noncommercial 1.0.0](https://img.shields.io/badge/code-PolyForm%20Noncommercial%201.0.0-blue)](LICENSE) [![Content: CC BY-NC 4.0](https://img.shields.io/badge/content-CC%20BY--NC%204.0-lightgrey)](LICENSE-CONTENT.md)

Companion tools for **_Repurposing Patent Playbook: Patent and Regulatory Strategy for New Uses of Existing Drugs_**.

The book's Part VIII ("The Blueprint in Practice"), its workshop chapters and its appendices ask readers to build things: an IP audit, a filing decision record, an exclusivity calendar, a filing calendar, a patent-reading worksheet. This repository turns those exercises into working tools and fill-in templates, with cross-references to the chapters that explain each step.

> **Not legal advice.** These are teaching tools that apply the book's simplified rules to the facts you enter. Law is stated as at December 2026. Read [DISCLAIMER.md](DISCLAIMER.md) before relying on any output.

## What is here

| Tool | What it does | Book |
|---|---|---|
| **Exclusivity calendar** | One row per protection, condition of use and competitor action. Fills in default lengths, adds US paediatric exclusivity, shows what is in force on a date, finds the binding constraint for each competitor action, and stress-tests the calendar by removing rights. | Ch 7, 8, 23; App F |
| **Filing calendar** | Puts disclosures, the priority filing and the 12-, 30- and 31-month deadlines on one line; checks each claim feature against the disclosures that describe it; flags the US grace period and absolute-novelty risks. | Ch 3, 26 |
| **Filing decision tree** | The seven questions, worked in order, with the evidence for each answer, producing the decision record of section 22.5. | Ch 22 |
| **Templates** | IP audit report and estate map, search log, patent-reading (FTO) worksheet, handoff to counsel, investment memo, annotated claim templates, search strings. | Ch 21, 26–28; App A, E |
| **Checklists** | Skinny label and carve-out; 505(b)(2) bridging and exclusivity; orphan and paediatric incentives; Europe; filing committee. | Ch 7–9, 11, 22; App B |

### Use it in a browser (no installation)

Open [`docs/index.html`](docs/index.html) in any browser, or the GitHub Pages site if it is enabled for this repository. It runs entirely on your computer; nothing you type is sent anywhere. Each tab has a "Load example" button with the book's worked facts.

### Use it from the command line

Python 3.10 or later (3.9 also works). No other dependencies.

```bash
git clone <this repository>
cd repurposing-patent-workbench

# Exclusivity calendar: Appendix F, then the stress test "what if the patent falls?"
python -m workbench calendar examples/appendix_f.csv --drop patent_B

# Table 23.2, with US paediatric exclusivity, and what is in force on 1 Jan 2035
python -m workbench calendar examples/chapter23.csv --us-paediatric --as-of 2035-01-01

# Filing calendar for the Chapter 26 teaching facts
python -m workbench filing examples/chapter26.json

# Filing decision tree: interactively, or from a saved answers file
python -m workbench tree
python -m workbench tree examples/chapter22_answers.json -o decision_record.md

# List the protection types and their default lengths
python -m workbench types
```

Output is Markdown, so it pastes into a memo, a Word document or a GitHub issue.

## The exclusivity calendar in more detail

Start from [`templates/exclusivity_calendar.csv`](templates/exclusivity_calendar.csv):

| Column | Meaning |
|---|---|
| `id` | Short name for the row, used by `--drop` |
| `type` | One of the types listed by `python -m workbench types` |
| `label` | Optional display name |
| `covers` | The approved condition of use or claimed scope |
| `blocks` | The competitor action it blocks. Use the **same wording** on rows that block the same action, so the tool can compare them. |
| `start`, `end` | ISO dates (YYYY-MM-DD). Leave `end` blank to use the type's default length. Patents always need an actual expiry date from an official register. |
| `source`, `conditions` | Where the date comes from, and any unresolved eligibility condition |

Three rules from Chapter 23 are built in:

1. **Protections run concurrently.** Nothing is added end to end. Appendix F's answer key (2033 regulatory endpoint, 2037 patent endpoint, never 2040) is one of the tests.
2. **Paediatric exclusivity attaches.** It adds six months to existing US exclusivities and listed-patent periods, and nothing if none remain.
3. **What cannot be assumed is flagged, not computed.** US patent term extension for a previously approved active ingredient and EU SPCs for a new use (*Santen*) produce warnings, not dates.

Default lengths and their sources are in [`workbench/rules.py`](workbench/rules.py). The 2026 EU reform entries are marked **VERIFY** until their article numbers and conditions are confirmed against the *Official Journal* text.

## Map to the book

| Chapter or appendix | Workbench item |
|---|---|
| Ch 7, App B: 505(b)(2) and three-year exclusivity | `checklists/505b2_bridging.md`; calendar type `us_3yr` |
| Ch 8, App G: orphan, paediatric, Medicare | `checklists/orphan_paediatric_incentives.md`; calendar types `us_orphan`, `--us-paediatric` |
| Ch 9: skinny labels after *Hikma* | `checklists/skinny_label_carveout.md` |
| Ch 11: Europe | `checklists/europe.md`; calendar types `eu_*`, `eu2026_*` |
| Ch 21: the IP audit | `templates/ip_audit_report.md`, `ip_audit_estate_map.csv`, `search_log.csv` |
| Ch 22: the filing decision tree | `python -m workbench tree`; `checklists/filing_committee.md` |
| Ch 23, App F: the exclusivity calendar | `python -m workbench calendar`; `examples/chapter23.csv`, `examples/appendix_f.csv` |
| Ch 26: who can file, and what was disclosed | `python -m workbench filing`; `templates/handoff_to_counsel.md` |
| Ch 27: reading a patent family against a product | `templates/fto_patent_reading_worksheet.md` |
| Ch 28: capstone investment memo | `templates/investment_memo.md` |
| App A: claim templates | `templates/claim_templates.md` |
| App E: search strings | `templates/search_strings.md` |

## For contributors

```bash
python -m unittest discover -s tests -v
```

Several tests reproduce the book's worked answers (Appendix F, Table 23.2, the Chapter 26 deadlines), so a change that breaks them also breaks consistency with the text. The browser version embeds the same rules and questions as the Python package; after editing `workbench/rules.py` or `workbench/data/decision_tree.json`, run `python scripts/sync_web_data.py`. The tests fail if the two drift apart.

Corrections to the law are welcome as issues or pull requests. Please cite the primary source (statute, regulation, decision or official guidance) and the date you checked it.

## Licence

**Free for non-commercial use only.**

- Code: [PolyForm Noncommercial License 1.0.0](LICENSE).
- Templates, checklists, examples and documentation: [CC BY-NC 4.0](LICENSE-CONTENT.md).

Personal study, teaching, academic research, and use by charities, public research organisations and government institutions are permitted. Commercial use, such as paid client work or use in a commercial product or service, needs a separate licence: contact the author through this repository's GitHub profile. The book's text is not licensed by this repository.
