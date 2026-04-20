---
quadrant: reference
uid: 49a1dd0f  # NO LEETSPEAK
---

# Boolean Gates

Binary quality gates. All MUST pass for skill to ship.

## Validation Pyramid

Gates run in fail-fast order. Level N errors halt before Level N+1.

| Level | Name                 | Gates |
| ----- | -------------------- | ----- |
| 1     | Structural Integrity | G1-G4 |
| 2     | Schema Compliance    | G5-G6 |
| 3     | Logic Integrity      | G7-G8 |
| 4     | Content Hygiene      | G9    |

## Gates G1-G9

| Gate | Check                   | PASS Criteria                                                                | Severity      |
| ---- | ----------------------- | ---------------------------------------------------------------------------- | ------------- |
| G1   | SKILL.md exists         | File present in skill root                                                   | **MANDATORY** |
| G2   | AGENTS.md exists        | File present with directory map                                              | **MANDATORY** |
| G3   | Decision matrix present | Markdown table OR JSON Schema `routing_schema`                               | **MANDATORY** |
| G4   | Only .md in references/ | No non-markdown files in references/                                         | **MANDATORY** |
| G5   | All links resolve       | Every `references/*.md` path in SKILL.md resolves to real file               | **MANDATORY** |
| G6   | Valid YAML frontmatter  | SKILL.md: name, description, compatibility, metadata.version                 | **MANDATORY** |
| G7   | Reference content       | Reference files non-empty with valid frontmatter (quadrant, uid)             | **MANDATORY** |
| G8   | quadrant valid          | references/ files have quadrant ∈ {reference, tutorial, how-to, explanation} | **MANDATORY** |
| G9   | Spec Compliance         | See sub-gates below                                                          | **MANDATORY** |

## G9: Spec Compliance Sub-Gates

| Sub-Gate | Check             | PASS Criteria                       | Severity      |
| -------- | ----------------- | ----------------------------------- | ------------- |
| G9a      | name field        | Present, max 64 chars, kebab-case   | **MANDATORY** |
| G9b      | description field | Present, max 1024 chars             | **MANDATORY** |
| G9c      | directory match   | name matches directory name exactly | **MANDATORY** |
| G9d      | compatibility     | Present, string type                | **MANDATORY** |
| G9e      | metadata.version  | Present in metadata block           | **MANDATORY** |

## Scoring

| Result   | Status                       |
| -------- | ---------------------------- |
| 9/9 PASS | Proceed to dimension scoring |
| Any FAIL | SkillScore capped at 79      |

## Additional Checks (Warnings)

| Check                    | Threshold                                                                       | Severity      |
| ------------------------ | ------------------------------------------------------------------------------- | ------------- |
| SKILL.md line count      | >200 lines: thin-shell warning; >500: justification required; >1500: hard error | WARNING/ERROR |
| Reference file min lines | <150 lines                                                                      | WARNING       |
| Description length       | <100 or >350 chars                                                              | WARNING       |
| 4-part description       | Missing WHAT/WHEN/DO NOT/Guarantee parts                                        | WARNING       |
| UID `# NO LEETSPEAK`     | Missing comment on uid line                                                     | ERROR         |
| FCIS purity              | IF/THEN, Step N, execution markers in references/                               | WARNING       |
| Banned directories       | Only references/, scripts/, assets/ allowed                                     | ERROR         |

**Example PASS:**

```yaml
---
name: example-skill
description: "Does something useful. Use when the user asks for X. Do not use for Y. Guarantees Z via W."
compatibility: "claude-code, opencode"
metadata:
  version: "1.0.0"
---
```

---

(End of file)
