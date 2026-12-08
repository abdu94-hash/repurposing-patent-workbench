"""Copy the rules and decision-tree data into docs/index.html so that the
browser version and the Python package never drift apart.

Run after editing workbench/rules.py or workbench/data/decision_tree.json:
    python scripts/sync_web_data.py
The test suite fails if the two are out of step.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from workbench import rules  # noqa: E402

html_path = ROOT / "docs" / "index.html"
html = html_path.read_text(encoding="utf-8")

rules_data = {k: {"name": r.name, "jurisdiction": r.jurisdiction, "months": r.months, "blocks": r.blocks,
                  "chapters": r.chapters, "source": r.source, "paed": r.us_paediatric_eligible,
                  "warnings": list(r.warnings), "verify": r.verify}
              for k, r in rules.RULES.items()}
tree_data = json.loads((ROOT / "workbench" / "data" / "decision_tree.json").read_text(encoding="utf-8"))


def put(name, data, text):
    blob = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    pattern = rf'(<script type="application/json" id="{name}">)(.*?)(</script>)'
    new, n = re.subn(pattern, lambda m: m.group(1) + blob + m.group(3), text, flags=re.S)
    if n != 1:
        raise SystemExit(f"Could not find the {name} block in docs/index.html")
    return new


html = put("rules-data", rules_data, html)
html = put("tree-data", tree_data, html)
html_path.write_text(html, encoding="utf-8")
print("docs/index.html updated")
