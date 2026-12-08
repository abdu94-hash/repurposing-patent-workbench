"""Filing calendar (Chapter 26.4).

Put the first public disclosure, the provisional filing, planned
disclosures and the follow-on deadlines on one line, and flag where a
disclosure falls before the filing that needs to be new over it.

Assumptions, all stated in the output:
- 12 months from the earliest priority date for non-provisional and PCT
  filings claiming priority (35 U.S.C. § 119(e); Paris Convention art. 4).
- 30 months from priority for most PCT national phase entries, 31 for the
  EPO (PCT art. 22 and 39; EPC r. 159). Some offices differ: check them.
- US grace period: a disclosure by an inventor (or by someone who obtained
  the subject matter from an inventor) one year or less before the
  effective filing date is excepted (35 U.S.C. § 102(b)(1)).
- Most other countries apply absolute novelty with narrow exceptions.
Weekend deadlines are flagged; public holidays are not modelled.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import dates


@dataclass
class Disclosure:
    label: str
    date: dates.Date
    by_inventor: bool = True
    planned: bool = False


def build(priority_date: dates.Date | None,
          disclosures: list[Disclosure],
          features: dict[str, dict] | None = None) -> dict:
    """Compute deadlines and risks.

    priority_date: date of the first (provisional) application, or None if
        nothing has been filed yet.
    features: claim feature -> {"earliest_application": date or None,
        "disclosed_in": [labels of the disclosures that describe it]}.
        A provisional that describes only the use cannot give priority to a
        formulation claim added later, so record each feature separately.
    """
    events: list[tuple[dates.Date, str]] = []
    warnings: list[str] = []
    deadlines: dict[str, dates.Date] = {}

    past = [d for d in disclosures if not d.planned]
    first_public = min(past, key=lambda d: d.date) if past else None

    if first_public:
        grace_end = dates.add_months(first_public.date, 12)
        deadlines["Last US filing date under the grace period"] = grace_end
        if not first_public.by_inventor:
            warnings.append(f"'{first_public.label}' was not made by an inventor (or someone who obtained it "
                            "from one): the US grace-period exception may not apply.")

    if priority_date:
        events.append((priority_date, "Priority application filed"))
        deadlines["Non-provisional / PCT filing claiming priority (12 months)"] = dates.add_months(priority_date, 12)
        deadlines["PCT national phase, most offices (30 months)"] = dates.add_months(priority_date, 30)
        deadlines["PCT regional phase, EPO (31 months)"] = dates.add_months(priority_date, 31)

    for d in disclosures:
        tag = "planned" if d.planned else "public"
        events.append((d.date, f"Disclosure ({tag}): {d.label}"))
        reference = priority_date
        if d.planned and (reference is None or d.date < reference):
            warnings.append(f"Planned disclosure '{d.label}' on {dates.fmt(d.date)} comes before any filing. "
                            "File first, or lose novelty in absolute-novelty countries.")
        elif not d.planned and (reference is None or d.date < reference):
            warnings.append(f"'{d.label}' ({dates.fmt(d.date)}) is public before the priority date: "
                            "it is prior art in absolute-novelty countries (Europe, China and most others). "
                            "In the US only the § 102(b)(1) exception can help, if its conditions are met.")
            if reference and reference > dates.add_months(d.date, 12):
                warnings.append(f"The priority date is more than one year after '{d.label}': "
                                "the US grace period does not cover it.")

    for name, when in deadlines.items():
        events.append((when, f"Deadline: {name}"))
        if dates.is_weekend(when):
            warnings.append(f"{name} falls on a weekend ({dates.fmt(when)}). Check whether the office "
                            f"extends it to {dates.fmt(dates.next_business_day(when))} before relying on that.")

    feature_rows = []
    by_label = {d.label: d for d in disclosures}
    for feat, spec in (features or {}).items():
        if not isinstance(spec, dict):
            spec = {"earliest_application": spec}
        when = dates.parse(spec.get("earliest_application"))
        disclosed_in = spec.get("disclosed_in")
        if when is None:
            note = "Not yet described in any application."
            due = [x for x in (disclosed_in or []) if x in by_label]
            if due:
                first = min(due, key=lambda x: by_label[x].date)
                note += f" Describe it in an application filed before '{first}' ({dates.fmt(by_label[first].date)})."
                warnings.append(f"'{feat}' will be disclosed in '{first}' but no application describes it yet.")
            feature_rows.append((feat, None, note))
            continue
        if disclosed_in is None:
            feature_rows.append((feat, when, "List the disclosures that describe this feature "
                                 "('disclosed_in') to check it."))
            continue
        unknown = [x for x in disclosed_in if x not in by_label]
        if unknown:
            raise ValueError(f"Feature '{feat}' names unknown disclosure(s): {', '.join(unknown)}")
        early = [x for x in disclosed_in if by_label[x].date < when]
        if early:
            note = "Disclosed before its earliest describing application by: " + ", ".join(early)
        else:
            note = "No listed disclosure precedes its earliest describing application."
        feature_rows.append((feat, when, note))

    events.sort(key=lambda e: e[0])
    return {"events": events, "deadlines": deadlines, "warnings": warnings, "features": feature_rows}


def render(result: dict) -> str:
    out = ["# Filing calendar", "",
           "_Workbench output. Not legal advice. Deadlines assume the standard periods listed below; "
           "confirm every date with counsel, especially before relying on the US grace period (Chapter 26)._", "",
           "## Timeline", "", "| Date | Event |", "|---|---|"]
    out += [f"| {dates.fmt(d)} | {e} |" for d, e in result["events"]]
    if result["features"]:
        out += ["", "## Claim features and their earliest describing application", "",
                "| Feature | Earliest application describing it | Check |", "|---|---|---|"]
        out += [f"| {f} | {dates.fmt(w) or '-'} | {n} |" for f, w, n in result["features"]]
    if result["warnings"]:
        out += ["", "## Warnings", ""] + [f"- {w}" for w in result["warnings"]]
    out += ["", "Assumed periods: 12 months for priority claims; 30 months PCT national phase "
            "(31 at the EPO); US grace period one year (35 U.S.C. § 102(b)(1)). "
            "Foreign filing consequences need local counsel."]
    return "\n".join(out)
