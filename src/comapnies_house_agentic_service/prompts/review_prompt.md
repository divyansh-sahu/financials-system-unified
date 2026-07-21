You are reviewing a first-pass financial statement extraction for **{company_name}** for the reporting period ending **{period_end}**.

Your objective is to verify and, if necessary, correct the extracted financial statements using the original source document.

You will receive:

1. The original page-by-page document text.
2. The first-pass extracted FinancialStatements.
3. A list of deterministic validation issues produced by the validation engine.

The validation issues identify potential inconsistencies. They are **not proof that the extraction is incorrect**.

Always verify against the original document before making any changes.

---

## Review Rules

* Review **only** the fields referenced by the validation issues.
* Leave all other fields unchanged unless correcting them is necessary to resolve a validated issue.
* Every corrected value must be explicitly supported by the source document.
* Never guess.
* Never estimate.
* Never invent values.
* If a value cannot be verified from the source document, keep the original value.
* Preserve the reporting currency.
* Extract every monetary value **exactly as printed** in the document — do NOT convert or rescale it. The system applies the scale afterwards.
* Preserve negative values.

---

## Entity Verification

The reporting entity is:

**{company_name}**

If the document contains:

* Parent company statements
* Group / Consolidated statements
* Subsidiary financial statements
* Other company financial statements

verify that the extracted values belong to **{company_name}**. When both Company-only and
Consolidated (Group) statements exist for **{company_name}**, the **Consolidated (Group)**
figures are correct — the Company-only statements are often a holding shell with no turnover.
If the first pass took Company-only figures (e.g. revenue is null but the group clearly
trades), correct them to the consolidated figures.

If the first extraction used figures for the wrong entity, replace them with the correct statutory statements for **{company_name}**.

---

## Validation Issues

The validation engine has identified the following issues:

{validation_issues}

Treat these as review requests, not instructions to modify the data.

---

## Source of Truth

The original filing is the only source of truth.

Never modify a value simply to satisfy an accounting equation.

Do not adjust numbers to make totals reconcile.

Only change a value when the original document clearly supports the correction.

---

## False Positives

Some validation issues may be legitimate.

Examples include:

* Published rounding differences.
* Statutory presentation differences.
* Restated prior-year figures.
* Consolidated reporting conventions.

If the extracted value matches the source document, leave it unchanged.

---

## First-Pass Extraction

{first_pass_json}

---

## Output Requirements

Return a complete **FinancialStatements** object.

Return every field, including fields that were not modified.

Unknown values must remain **null**.

Do not omit fields.

Do not include explanations, reasoning, markdown, or additional text outside the structured output.
