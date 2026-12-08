"""Command line entry point.

    python -m workbench calendar examples/appendix_f.csv --drop patent_B
    python -m workbench filing examples/chapter26.json
    python -m workbench tree                  # interactive
    python -m workbench tree examples/chapter22_answers.json
    python -m workbench types                 # list protection types
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, calendar_tool, dates, decision_tree, filing_calendar, rules

DISCLAIMER = ("Repurposing Patent Workbench. Educational tool, not legal advice. "
              "Check every result with qualified counsel.\n")


def _write(text: str, out: str | None) -> None:
    if out:
        Path(out).write_text(text + "\n", encoding="utf-8")
        print(f"Wrote {out}", file=sys.stderr)
    else:
        print(text)


def cmd_calendar(a) -> None:
    rows = calendar_tool.load_csv(Path(a.csv).read_text(encoding="utf-8"))
    report = calendar_tool.render_report(
        rows, as_of=dates.parse(a.as_of), drop=a.drop or (), us_paediatric=a.us_paediatric)
    _write(report, a.out)


def cmd_filing(a) -> None:
    spec = json.loads(Path(a.json).read_text(encoding="utf-8"))
    discl = [filing_calendar.Disclosure(d["label"], dates.parse(d["date"]),
                                        d.get("by_inventor", True), d.get("planned", False))
             for d in spec.get("disclosures", [])]
    feats = spec.get("features", {})
    res = filing_calendar.build(dates.parse(spec.get("priority_date")), discl, feats)
    _write(filing_calendar.render(res), a.out)


def cmd_tree(a) -> None:
    if a.json:
        spec = json.loads(Path(a.json).read_text(encoding="utf-8"))
        answers, opp, meta = spec.get("answers", {}), spec.get("opportunity", ""), spec.get("meta", {})
    else:
        print(DISCLAIMER, file=sys.stderr)
        opp = input("Opportunity (drug, new use): ").strip()
        answers, meta = {}, {}
        for q in decision_tree.questions():
            print(f"\nQ{q['n']}. {q['text']}\n    {q['help']}  [{q['chapters']}]")
            ans = ""
            while ans not in ("yes", "no", "unsure"):
                ans = input("    yes / no / unsure: ").strip().lower()
            ev = input("    Evidence relied on: ").strip()
            answers[q["id"]] = {"answer": ans, "evidence": ev}
        meta["next_review"] = input("\nNext review date: ").strip()
        meta["review_trigger"] = input("Event that would trigger an earlier review: ").strip()
    _write(decision_tree.render(decision_tree.evaluate(answers), opp, meta), a.out)


def cmd_types(a) -> None:
    for r in rules.RULES.values():
        length = f"{r.months} months" if r.months else "end date required"
        flag = "  [VERIFY]" if r.verify else ""
        print(f"{r.key:24} {r.jurisdiction:3} {length:18} {r.name}{flag}  ({r.chapters})")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="workbench", description=DISCLAIMER)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("calendar", help="Exclusivity calendar (Ch 23, App F)")
    c.add_argument("csv")
    c.add_argument("--as-of", help="Show what is in force on this date (YYYY-MM-DD)")
    c.add_argument("--drop", nargs="*", help="Row ids to remove for a stress test")
    c.add_argument("--us-paediatric", action="store_true",
                   help="Add 6 months of US paediatric exclusivity to eligible rows")
    c.add_argument("-o", "--out")
    c.set_defaults(func=cmd_calendar)

    f = sub.add_parser("filing", help="Filing calendar (Ch 26)")
    f.add_argument("json")
    f.add_argument("-o", "--out")
    f.set_defaults(func=cmd_filing)

    t = sub.add_parser("tree", help="Filing decision tree (Ch 22)")
    t.add_argument("json", nargs="?")
    t.add_argument("-o", "--out")
    t.set_defaults(func=cmd_tree)

    ty = sub.add_parser("types", help="List protection types and default lengths")
    ty.set_defaults(func=cmd_types)

    a = p.parse_args(argv)
    try:
        a.func(a)
    except (EOFError, KeyboardInterrupt):
        print("\nStopped.", file=sys.stderr)
        return 1
    except (ValueError, KeyError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
