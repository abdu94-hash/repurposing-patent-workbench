"""Default durations and notes for each protection type.

Every entry names the chapter of *Repurposing Patent Playbook* that explains it
and the legal source the book relies on. Durations are the statutory defaults
only. Real periods depend on facts these tools cannot see (eligibility, the
scope of the approved condition of use, challenges, extensions, waivers).

Law stated as at December 2026. Entries flagged VERIFY were not confirmed
against a primary source when the book went to press; check them first.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rule:
    key: str
    name: str
    jurisdiction: str
    months: int | None          # default length from start; None = end date required
    blocks: str                 # what it blocks, in the book's words
    chapters: str
    source: str
    us_paediatric_eligible: bool = False   # US paediatric exclusivity adds 6 months
    warnings: tuple[str, ...] = field(default_factory=tuple)
    verify: bool = False


RULES: dict[str, Rule] = {r.key: r for r in [
    # ---------------- United States ----------------
    Rule("us_patent_listed", "Patent (Orange Book listed)", "US", None,
         "Infringing acts; for ANDA/505(b)(2) filers, Paragraph IV litigation and a 30-month stay",
         "Ch 7, 9, 10, 23", "35 U.S.C. § 271; 21 U.S.C. § 355(j)",
         us_paediatric_eligible=True),
    Rule("us_patent_unlisted", "Patent (not listed)", "US", None,
         "Infringing acts only; no 30-month stay",
         "Ch 21, 23", "35 U.S.C. § 271"),
    Rule("us_nce", "New chemical entity exclusivity", "US", 60,
         "Submission of ANDAs/505(b)(2)s for the active moiety (Paragraph IV filings allowed after 4 years)",
         "Ch 7, 16, 23", "21 U.S.C. § 355(j)(5)(F)(ii); 21 C.F.R. § 314.108",
         us_paediatric_eligible=True,
         warnings=("A repurposed, previously approved active moiety will not normally qualify.",)),
    Rule("us_3yr", "Three-year new clinical investigation exclusivity", "US", 36,
         "FDA approval of ANDAs and 505(b)(2)s for the protected condition of approval",
         "Ch 7, 23; App B, F", "21 U.S.C. § 355(j)(5)(F)(iii)-(iv); 21 C.F.R. § 314.108",
         us_paediatric_eligible=True,
         warnings=("Needs new clinical investigations (not bioavailability studies), essential to approval, "
                   "conducted or sponsored by the applicant. Record FDA's determination separately "
                   "from the choice of the 505(b)(2) pathway.",
                   "A generic that carves out the protected condition may be approvable before it ends.")),
    Rule("us_orphan", "Orphan drug exclusivity", "US", 84,
         "FDA approval of the same drug for the same approved use or indication",
         "Ch 8, 23; App F", "21 U.S.C. § 360cc as amended by CAA 2026 § 6605; 21 C.F.R. § 316.31",
         us_paediatric_eligible=True,
         warnings=("Since Feb 2026 it covers only the same approved use or indication, not the whole rare disease.",
                   "Designation and exclusive approval are separate events: record both.",
                   "Does not stop a generic already approved for other uses, or off-label prescribing.")),
    Rule("us_pte", "Patent term extension", "US", None,
         "Extends one patent for regulatory review delay",
         "Ch 2, 23", "35 U.S.C. § 156",
         warnings=("Generally unavailable where the active ingredient was previously approved. "
                   "Enter the extended expiry as an end date only if an extension has actually been granted.",)),

    # ---------------- European Union (current law) ----------------
    Rule("eu_patent", "European / national patent", "EU", None,
         "Infringing acts in the countries where it is in force",
         "Ch 11, 21", "EPC; national law; UPC Agreement"),
    Rule("eu_data_exclusivity", "Data exclusivity (8 years, current law)", "EU", 96,
         "Generic/hybrid applications relying on the reference dossier",
         "Ch 11", "Directive 2001/83/EC, art. 10(1)",
         warnings=("Runs from the first authorisation of the reference product, not from a new indication.",)),
    Rule("eu_market_protection", "Market protection (10 years, current law)", "EU", 120,
         "Placing a generic on the market",
         "Ch 11", "Directive 2001/83/EC, art. 10(1)",
         warnings=("+1 year (max 11) only for a new indication with significant clinical benefit "
                   "authorised in the first 8 years; rarely available to a repurposer of an old drug.",)),
    Rule("eu_art10_5", "One-year data exclusivity for a new indication of a well-established substance", "EU", 12,
         "Use of the new-indication data by other applicants",
         "Ch 11", "Directive 2001/83/EC, art. 10(5)",
         warnings=("Non-cumulative; requires significant pre-clinical or clinical studies on the new indication.",)),
    Rule("eu_orphan", "Orphan market exclusivity (current law)", "EU", 120,
         "Authorisation of a similar medicinal product for the same therapeutic indication",
         "Ch 8", "Regulation (EC) No 141/2000, art. 8",
         warnings=("The 2026 Pharma Package revises orphan exclusivity for later applications (see eu2026_orphan).",)),
    Rule("eu_spc", "Supplementary protection certificate", "EU", None,
         "Extends patent protection for an authorised product",
         "Ch 2, 11, 23", "Regulation (EC) No 469/2009; CJEU C-673/18 Santen",
         warnings=("Not available for a new use of a previously authorised active ingredient (Santen). "
                   "Do not put an SPC for a new use in a forecast.",)),

    # ---------------- European Union (2026 reform) ----------------
    Rule("eu2026_repurposing_dp", "Four-year data protection for a new indication of a known substance (2026 reform)",
         "EU", 48,
         "Use of the new-indication data by other applicants",
         "Ch 11, 24", "Directive (EU) 2026/2649 (article and conditions to confirm)",
         verify=True,
         warnings=("Applies to applications made after the reform takes effect (expected December 2028).",
                   "Article number and full conditions not yet confirmed against the Official Journal text.")),
    Rule("eu2026_orphan", "Orphan market exclusivity (2026 reform)", "EU", 108,
         "Authorisation of a similar medicinal product for the same therapeutic indication",
         "Ch 8, 11", "Regulation (EU) 2026/2648",
         verify=True,
         warnings=("9 years by default; 11 for 'breakthrough' orphans; possible 12-month extension for a new "
                   "orphan indication. Periods and modulation criteria to confirm.",)),
]}


US_PAEDIATRIC_MONTHS = 6


def get(key: str) -> Rule:
    try:
        return RULES[key]
    except KeyError:
        raise KeyError(f"Unknown protection type '{key}'. Known types: {', '.join(sorted(RULES))}") from None
