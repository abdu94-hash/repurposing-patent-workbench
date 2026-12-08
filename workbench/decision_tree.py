"""The filing decision tree (Chapter 22).

Seven questions, worked in order at a filing committee meeting. The tool
records each answer with its evidence and produces the decision record
that section 22.5 asks for.
"""
from __future__ import annotations

import json
from pathlib import Path

DATA = Path(__file__).with_name("data") / "decision_tree.json"


def questions() -> list[dict]:
    return json.loads(DATA.read_text(encoding="utf-8"))["questions"]


def evaluate(answers: dict[str, dict]) -> dict:
    """answers: question id -> {"answer": "yes"|"no"|"unsure", "evidence": str}"""
    qs = questions()
    lines, gaps, actions = [], [], []
    for q in qs:
        a = answers.get(q["id"], {})
        ans = (a.get("answer") or "").strip().lower()
        evidence = (a.get("evidence") or "").strip()
        if ans not in ("yes", "no", "unsure"):
            gaps.append(f"Q{q['n']} not answered.")
            consequence = ""
        else:
            consequence = q.get(ans) or q.get("unsure") or ""
            if ans == "unsure":
                gaps.append(f"Q{q['n']} answered 'unsure': {q['unsure']}")
            if consequence and ans != "unsure":
                actions.append(f"Q{q['n']}: {consequence}")
        if ans in ("yes", "no") and not evidence:
            gaps.append(f"Q{q['n']} has no evidence recorded. Section 22.4: do not answer from memory.")
        lines.append({"n": q["n"], "question": q["text"], "answer": ans or "-",
                      "evidence": evidence, "consequence": consequence, "chapters": q["chapters"]})
    # Interactions highlighted in section 22.2
    a2 = answers.get("disclosed", {}).get("answer")
    a3 = answers.get("human_dose", {}).get("answer")
    if a2 == "yes":
        actions.append("Because the use is public (Q2), protection must come from other features: "
                       "re-read Q3 to Q7 with the formulation, subgroup, regimen or combination in mind.")
    if a3 == "no" and a2 != "yes":
        actions.append("Waiting for human-dose data (Q3) raises the risk that the use is disclosed first (Q2). "
                       "Set a review date and control publications in the meantime.")
    return {"rows": lines, "gaps": gaps, "actions": actions}


def render(result: dict, opportunity: str = "", meta: dict | None = None) -> str:
    meta = meta or {}
    out = [f"# Filing decision record{': ' + opportunity if opportunity else ''}", "",
           "_Workbench output, prepared under Chapter 22. Such records may be discoverable: "
           "prepare them with counsel and write them as accurately as any document a court might read. "
           "Not legal advice._", ""]
    for k in ("date", "committee", "next_review", "review_trigger"):
        if meta.get(k):
            out.append(f"- **{k.replace('_', ' ').capitalize()}**: {meta[k]}")
    out += ["", "## Answers", "", "| # | Question | Answer | Evidence | Chapters |", "|---|---|---|---|---|"]
    for r in result["rows"]:
        out.append(f"| {r['n']} | {r['question']} | {r['answer']} | {r['evidence'] or '-'} | {r['chapters']} |")
    out += ["", "## What the answers point to", ""] + [f"- {a}" for a in result["actions"]]
    if result["gaps"]:
        out += ["", "## Gaps to close before the decision", ""] + [f"- {g}" for g in result["gaps"]]
    out += ["", "## To complete (section 22.5)", "",
            "- Claims the committee decided to file, and those it decided not to file, with reasons:",
            "- Regulatory and exclusivity plan (attach the exclusivity calendar):",
            f"- Next review date: {meta.get('next_review', '')}",
            f"- Event that would trigger an earlier review: {meta.get('review_trigger', '')}",
            "", "Revisit the tree at each milestone: first provisional, non-provisional and PCT filing, "
            "national phase entry, start of pivotal trials, and approval (section 22.2)."]
    return "\n".join(out)
