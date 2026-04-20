#!/usr/bin/env python3
"""
Skill Initializer — Creates a new skill from v6 spec-compliant template.

Usage:
    init_skill.py <skill-name> --path <path> [--orchestration]

Examples:
    init_skill.py my-skill --path .claude/skills         # Atomic (default)
    init_skill.py my-skill --path .claude/skills --orchestration  # With references/
"""

import argparse
import secrets
import sys
from pathlib import Path


def generate_uid() -> str:
    """Generate 8-character cryptographically secure hexadecimal UID."""
    return secrets.token_hex(4)


def title_case(name: str) -> str:
    """Convert hyphenated name to Title Case."""
    return " ".join(word.capitalize() for word in name.split("-"))


# --- Templates (v6 5-Section Anatomy with Sandwich Pattern) ---

SKILL_TEMPLATE = """---
name: {skill_name}
description: "[WHAT]. Use when [WHEN]. Do not use for [DO NOT]. Guarantees [Guarantee]."
compatibility: claude-code, opencode
metadata:
  version: "1.0.0"
---

# {skill_title}

## 1. Mode & Protocol

**MODE:** AUSTERE REFERENCE (Diataxis)
**ROLE:** [Domain Expert Role]
**CONSTRAINT:** {constraint}

*** PROCESS GATE — MANDATORY BEFORE ANY EDIT ***
BEFORE touching any file: (1) BRAINSTORM — diverge approaches, converge. (2) BIG-FISH CHECK — "Does this improve output quality?" IF answer is "it just passes gates" → STOP.
*** END PROCESS GATE ***

---

## 2. Global Invariants

MUST enforce on every execution. NEVER skip.

| Invariant | Rule |
| :-------- | :--- |
| [Invariant 1] | [Rule description] |

---

## 3. Decision Matrix

Locate matching row. Load ALL files in Artifacts column.

| User Intent | Action | Complexity/Risk | Artifacts |
| :---------- | :----- | :-------------- | :-------- |
| [Intent 1] | [Action] | Low/Low | {artifacts_placeholder} |
| [Intent 2] | [Action] | Medium/Low | {artifacts_placeholder} |
| General file editing | **STOP** — Redirect to general tools | — | — |

### Execution Protocol

1. **[Step 1]:** [Description]
2. **Validate:** Run `validate_skill.py` (auto-chained unless --skip-validation).

---

## 4. Contrastive Exemplars

### ✅ CORRECT: [Title]

| Phase | Content |
| :---- | :------ |
| Trigger | [Scenario] |
| Action | [Correct approach] |
| Result | [Good outcome] |

### ❌ FAIL: [Title]

| Phase | Content |
| :---- | :------ |
| Trigger | [Failure trigger] |
| Action | [Anti-pattern] |
| Result | [Bad consequence] |

---

## 5. Anti-Patterns

| Pattern | Status | Reason |
| :------ | :----- | :----- |
| [Anti-pattern 1] | FORBIDDEN | [Reason] |
| [Anti-pattern 2] | FORBIDDEN | [Reason] |

*** RUNTIME CONTRACT — RECENCY ENFORCEMENT ***
BEFORE generating final output, verify:
1. DID YOU BRAINSTORM? IF no divergent approaches → STOP.
2. DID YOU APPLY BIG-FISH LENS? IF changes only fix gates → STOP.
3. Run validate_skill.py. Output MUST include gates_passed.
*** END RUNTIME CONTRACT ***
"""

AGENTS_TEMPLATE = """# {skill_title} — Reference Files

## UID Gate

Every reference file MUST have `uid:` (8-char hex) + `# NO LEETSPEAK` comment. Mismatch → STOP.

## Reference File Inventory

| references/... | UID | Purpose |
| :------------- | :-- | :------ |
{agents_rows}"""

REFERENCE_TEMPLATE = """---
quadrant: reference
uid: {uid}  # NO LEETSPEAK
---

# {title}

[One-sentence description of what this reference defines.]

---

## [Section 1]

| Item | Constraint |
| :--- | :--------- |
| TODO | TODO       |

---

## [Section 2]

- **[Rule 1]:** [Constraint]
- **[Rule 2]:** [Constraint]
"""


def init_skill(skill_name: str, path: str, orchestration: bool = False) -> Path | None:
    """Initialize a new skill directory with v6 spec-compliant template."""
    skill_dir = Path(path).resolve() / skill_name

    if skill_dir.exists():
        print(f"Error: Directory already exists: {skill_dir}")
        return None

    try:
        skill_dir.mkdir(parents=True, exist_ok=False)
    except Exception as e:
        print(f"Error creating directory: {e}")
        return None

    skill_title = title_case(skill_name)

    if orchestration:
        constraint = "Thin FCIS shell. Load references per-intent only."
        artifacts_placeholder = "references/[topic].md"
    else:
        constraint = "[Primary constraint or routing behavior]"
        artifacts_placeholder = "—"

    content = SKILL_TEMPLATE.format(
        skill_name=skill_name,
        skill_title=skill_title,
        constraint=constraint,
        artifacts_placeholder=artifacts_placeholder,
    )
    (skill_dir / "SKILL.md").write_text(content.lstrip("\n"))
    print(f"Created: {skill_dir}/SKILL.md")

    if orchestration:
        refs_dir = skill_dir / "references"
        refs_dir.mkdir()
        ref_uid = generate_uid()
        ref_name = "example-reference"
        ref_content = REFERENCE_TEMPLATE.format(
            uid=ref_uid, title=f"{skill_title} Reference"
        )
        (refs_dir / f"{ref_name}.md").write_text(ref_content.lstrip("\n"))
        print(f"Created: {refs_dir}/{ref_name}.md")

        agents_rows = f"| references/{ref_name}.md | {ref_uid} | [Purpose] |"
    else:
        agents_rows = "| (no references) | — | — |"

    agents_content = AGENTS_TEMPLATE.format(
        skill_title=skill_title, agents_rows=agents_rows
    )
    (skill_dir / "AGENTS.md").write_text(agents_content.lstrip("\n"))
    print(f"Created: {skill_dir}/AGENTS.md")

    print(f"\nSkill '{skill_name}' initialized at {skill_dir}")
    print(
        f"Validate: python3 .claude/skills/howto-skill-workflow/scripts/validate_skill.py {skill_dir}"
    )
    return skill_dir


def main():
    parser = argparse.ArgumentParser(description="Initialize a new skill.")
    parser.add_argument("skill_name", help="Skill name (lowercase-hyphenated)")
    parser.add_argument("--path", required=True, help="Parent directory for the skill")
    parser.add_argument(
        "--orchestration",
        action="store_true",
        help="Create orchestration pattern with references/",
    )
    args = parser.parse_args()

    result = init_skill(args.skill_name, args.path, args.orchestration)
    sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
