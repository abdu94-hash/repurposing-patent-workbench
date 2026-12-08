# Google Patents search strings

_From Appendix E. Starting points only._ **VERIFY before relying on them:** test each string in Google Patents, confirm the CPC subgroup for your molecule and the current field syntax.

## Building blocks

- **Active ingredient:** CPC A61K 31 (organic active ingredients; subgroups by chemical structure). Find the subgroup from a known patent on the molecule.
- **Therapeutic activity:** CPC A61P, for example A61P 17 (skin), A61P 25 (nervous system), A61P 35 (antineoplastic).
- **Synonyms:** INN, brand names, code names (for example BG-12 for dimethyl fumarate), chemical names, CAS number.

## Examples

Prior art for a new use:

    ("dimethyl fumarate" OR "BG-12" OR "DMF") AND ("psoriasis" OR "psoriatic")

Prior art restricted by classification:

    CPC=A61K31/225 AND CPC=A61P17

Freedom to operate (then confirm status in the national register):

    ("compound X" OR "brand X") AND ("disease Y") country:US status:GRANT

Combination claims:

    ("compound X") AND ("compound W") AND ("combination" OR "co-administration")

## Checking status

Google Patents status flags can be wrong or out of date. Confirm legal status, term extensions and ownership in USPTO Patent Center and the assignment database, the European Patent Register, national and SPC registers, and the UPC case management system (opt-outs). Log every search in `search_log.csv`.
