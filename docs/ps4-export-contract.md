# PS04 export contract

Confirm the final export schema against the PS04 team's required input format before implementation.

The export should include identifiers and provenance needed to interpret scores:
- event/round identifier
- team identifier
- judge identifier
- assignment/evaluation identifier
- evaluation status and submission timestamp
- rubric identifier and rubric version
- criterion identifiers and marks
- maximum marks per criterion
- backend-calculated total
- reopening/audit metadata where required by the receiving system

Do not assume a CSV column layout is final until the PS04 integration contract is agreed. Document field names, types, nullability, uniqueness, encoding and sample records here before implementing export.
