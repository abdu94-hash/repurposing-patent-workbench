"""Exclusivity calendar (Chapter 23 and Appendix F).

Build one row per protection, approved condition of use and affected
competitor action. The tool fills in default end dates, applies US
paediatric exclusivity where asked, shows what is in force on a date,
finds the binding constraint for each competitor action and re-runs the
calendar with rows removed (the stress test of section 23.4).

Protections run concurrently. Nothing here adds periods end to end except
US paediatric exclusivity, which attaches six months to a right it extends.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field, replace
from typing import Iterable

from . import dates, rules

COLUMNS = ["id", "type", "label", "covers", "blocks", "start", "end",
           "source", "conditions"]


@dataclass
class Row:
    id: str
    type: str
    label: str = ""
    covers: str = ""
    blocks: str = ""
    start: dates.Date | None = None
    end: dates.Date | None = None
    source: str = ""
    conditions: str = ""
    # filled in by compute()
    computed_end: dates.Date | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def rule(self) -> rules.Rule:
        return rules.get(self.type)

    @property
    def name(self) -> str:
        return self.label or self.rule.name


def load_csv(text: str) -> list[Row]:
    reader = csv.DictReader(io.StringIO(text))
    missing = {"id", "type"} - set(reader.fieldnames or [])
    if missing:
        raise ValueError(f"CSV is missing required column(s): {', '.join(sorted(missing))}")
    out = []
    for i, rec in enumerate(reader, start=2):
        if not any((v or "").strip() for v in rec.values()):
            continue
        try:
            out.append(Row(
                id=rec["id"].strip(),
                type=rec["type"].strip(),
                label=(rec.get("label") or "").strip(),
                covers=(rec.get("covers") or "").strip(),
                blocks=(rec.get("blocks") or "").strip(),
                start=dates.parse(rec.get("start")),
                end=dates.parse(rec.get("end")),
                source=(rec.get("source") or "").strip(),
                conditions=(rec.get("conditions") or "").strip(),
            ))
        except Exception as exc:  # pragma: no cover - message path
            raise ValueError(f"CSV line {i}: {exc}") from exc
    return out


def compute(rows: Iterable[Row], us_paediatric: bool = False) -> list[Row]:
    """Return copies of the rows with computed end dates and notes."""
    result = []
    for r in rows:
        r = replace(r, notes=[])
        rule = r.rule
        if r.end:
            end = r.end
        elif rule.months is not None and r.start:
            end = dates.add_months(r.start, rule.months)
            r.notes.append(f"End date computed as start + {rule.months} months.")
        else:
            end = None
            r.notes.append("No end date: enter one (patents and extensions need an actual expiry date).")
        if us_paediatric and rule.us_paediatric_eligible and end:
            end = dates.add_months(end, rules.US_PAEDIATRIC_MONTHS)
            r.notes.append("US paediatric exclusivity: +6 months added.")
        if rule.verify:
            r.notes.append("VERIFY: rule not yet confirmed against the primary source.")
        r.notes.extend(rule.warnings)
        r.computed_end = end
        result.append(r)
    return result


def in_force(rows: Iterable[Row], on: dates.Date) -> list[Row]:
    return [r for r in rows
            if (r.start is None or r.start <= on) and r.computed_end and on < r.computed_end]


def binding_constraints(rows: Iterable[Row]) -> dict[str, Row]:
    """For each competitor action ('blocks'), the row that ends last."""
    best: dict[str, Row] = {}
    for r in rows:
        if not r.computed_end:
            continue
        key = r.blocks or r.rule.blocks
        if key not in best or r.computed_end > best[key].computed_end:
            best[key] = r
    return best


def stress_test(rows: list[Row], drop: Iterable[str], us_paediatric: bool = False) -> dict:
    """Remove the named rows (as if a challenge succeeded) and compare."""
    drop = set(drop)
    unknown = drop - {r.id for r in rows}
    if unknown:
        raise ValueError(f"Unknown row id(s): {', '.join(sorted(unknown))}")
    before = binding_constraints(compute(rows, us_paediatric))
    after = binding_constraints(compute([r for r in rows if r.id not in drop], us_paediatric))
    changes = []
    for action in sorted(set(before) | set(after)):
        b, a = before.get(action), after.get(action)
        changes.append({
            "action": action,
            "before": (b.id, b.computed_end) if b else None,
            "after": (a.id, a.computed_end) if a else None,
        })
    return {"dropped": sorted(drop), "changes": changes}


# ---------------------------------------------------------------- rendering

def _md_escape(s: str) -> str:
    return s.replace("|", "\\|")


def render_table(rows: list[Row]) -> str:
    lines = ["| ID | Protection | Covers | Blocks | Start | End | Source |",
             "|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r.computed_end or dates.Date.max)):
        lines.append("| " + " | ".join(_md_escape(x) for x in [
            r.id, r.name, r.covers, r.blocks or r.rule.blocks,
            dates.fmt(r.start), dates.fmt(r.computed_end), r.source]) + " |")
    return "\n".join(lines)


def render_gantt(rows: list[Row], width: int = 60) -> str:
    """A text timeline. Bars are to scale by year."""
    dated = [r for r in rows if r.computed_end]
    if not dated:
        return "(no rows with end dates)"
    starts = [r.start for r in dated if r.start] or [min(r.computed_end for r in dated)]
    lo = min(starts).year
    hi = max(r.computed_end for r in dated).year + 1
    span = (dates.Date(hi, 1, 1) - dates.Date(lo, 1, 1)).days
    label_w = max(len(r.id) for r in dated) + 1

    def col(d: dates.Date) -> int:
        return round((d - dates.Date(lo, 1, 1)).days / span * width)

    out = []
    axis = [" "] * (width + 1)
    years = list(range(lo, hi + 1))
    step = max(1, len(years) // 8)
    for y in years[::step]:
        c = col(dates.Date(y, 1, 1))
        if c + 4 <= width + 1:
            axis[c:c + 4] = list(str(y))
    out.append(" " * label_w + "".join(axis).rstrip())
    for r in sorted(dated, key=lambda r: r.start or dates.Date.min):
        a = col(r.start) if r.start else 0
        b = max(col(r.computed_end), a + 1)
        bar = (" " * a + "#" * (b - a)) if r.start else ("<" + "#" * (b - 1))
        out.append(f"{r.id:<{label_w}}{bar}  {dates.fmt(r.computed_end)}")
    if any(not r.start for r in dated):
        out.append("('<' = start date not entered)")
    return "\n".join(out)


def render_report(rows: list[Row], as_of: dates.Date | None = None,
                  drop: Iterable[str] = (), us_paediatric: bool = False) -> str:
    computed = compute(rows, us_paediatric)
    parts = ["# Exclusivity calendar", "",
             "_Workbench output. Not legal advice; check every date against its source "
             "(Chapter 23, Appendix F)._", "",
             "## Rows", "", render_table(computed), "",
             "## Timeline", "", "```", render_gantt(computed), "```", ""]

    parts += ["## Binding constraint for each competitor action", "",
              "The row that ends last for each action. Protections run concurrently.", ""]
    for action, r in sorted(binding_constraints(computed).items()):
        parts.append(f"- **{action}**: {r.id} ({r.name}) until {dates.fmt(r.computed_end)}")
    parts.append("")

    if as_of:
        parts += [f"## In force on {dates.fmt(as_of)}", ""]
        live = in_force(computed, as_of)
        parts += [f"- {r.id}: {r.name}, until {dates.fmt(r.computed_end)}" for r in live] or ["- Nothing."]
        parts.append("")

    if drop:
        st = stress_test(rows, drop, us_paediatric)
        parts += [f"## Stress test: without {', '.join(st['dropped'])}", "",
                  "| Competitor action | Before | After |", "|---|---|---|"]
        for c in st["changes"]:
            b = f"{c['before'][0]} to {dates.fmt(c['before'][1])}" if c["before"] else "nothing"
            a = f"{c['after'][0]} to {dates.fmt(c['after'][1])}" if c["after"] else "**nothing left**"
            parts.append(f"| {_md_escape(c['action'])} | {b} | {a} |")
        parts.append("")

    notes = [(r.id, n) for r in computed for n in r.notes]
    if notes:
        parts += ["## Notes and warnings", ""]
        parts += [f"- {rid}: {n}" for rid, n in notes]
        parts.append("")
    parts += ["These dates alone cannot establish when a competing product will launch "
              "or what market share it will capture (Chapter 23.7)."]
    return "\n".join(parts)
