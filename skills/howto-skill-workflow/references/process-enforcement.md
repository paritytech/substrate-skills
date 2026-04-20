---
quadrant: reference
uid: 2203220b  # NO LEETSPEAK
---

# Process Enforcement via Attention Positioning

## The Problem: Unenforced Process Invariants

Structural invariants (UID format, file limits, frontmatter schema) are enforced by `validate_skill.py`. Process invariants (brainstorm-before-edit, big-fish lens, framework challenge) have NO enforcement mechanism. An agent reads them as documentation and skips them.

## Root Cause: Context Inertia (P2)

LLM attention follows a U-shaped curve (Liu et al TACL 2024; Guo & Vosoughi ACL 2025):

| Position | Attention Strength | Content Type       |
| -------- | ------------------ | ------------------ |
| TOP      | High (primacy)     | First instructions |
| MIDDLE   | Attenuated         | Reference material |
| BOTTOM   | High (recency)     | Last instructions  |

Process invariants placed in Global Invariants tables (middle) decay. The agent encounters the Decision Matrix, begins routing, and never returns to check process compliance.

## Two Types of Invariants

| Type       | Enforcement      | Failure Mode                  | Placement          |
| ---------- | ---------------- | ----------------------------- | ------------------ |
| Structural | Validator (code) | Hard error, blocks deployment | Anywhere (checked) |
| Process    | Attention (text) | Silent skip, bad output       | Primacy + Recency  |

Structural invariants can go anywhere — `validate_skill.py` checks them regardless of position. Process invariants MUST be in primacy/recency positions because attention is their only enforcement.

## The Sandwich Pattern

Place process gates at BOTH the top and bottom of SKILL.md:

### Primacy Gate (Section 1, after ROLE)

```
*** PROCESS GATE — MANDATORY BEFORE ANY EDIT ***
BEFORE touching any file: (1) BRAINSTORM — diverge approaches, converge.
(2) BIG-FISH CHECK — "Does this improve output quality?"
FAILURE TO BRAINSTORM FIRST = PROCESS VIOLATION.
*** END PROCESS GATE ***
```

### Recency Gate (Bottom of file, after Anti-Patterns)

```
*** RUNTIME CONTRACT — RECENCY ENFORCEMENT ***
BEFORE generating final output, verify:
1. DID YOU BRAINSTORM? IF no divergent approaches → STOP.
2. DID YOU APPLY BIG-FISH LENS? IF changes only fix gates → STOP.
3. Run validate_skill.py. Output MUST include gates_passed.
*** END RUNTIME CONTRACT ***
```

## Directive Syntax Rules

From `prompt-engineering/references/directive-prompting.md`:

| Element           | Purpose                   | Required |
| ----------------- | ------------------------- | -------- |
| `***` delimiters  | Visual attention breaker  | REQUIRED |
| ALL CAPS keywords | Signal urgency            | REQUIRED |
| Numbered steps    | Sequential compliance     | REQUIRED |
| STOP condition    | Explicit failure handling | REQUIRED |

**Principle:** "If you inject, you MUST command." (directive-prompting.md)

Weak: "Every edit MUST brainstorm first" (declarative, table row, middle)
Strong: `*** PROCESS GATE *** BEFORE touching any file: BRAINSTORM.` (imperative, delimiter, primacy)

## Contrastive Evidence

| Approach                       | Compliance | Source              |
| ------------------------------ | ---------- | ------------------- |
| Table row in middle section    | Skipped    | howto-skill v5 test |
| Directive in primacy + recency | Followed   | Sandwich Pattern    |
| Directive in primacy only      | Partial    | P2 single-bias      |

The Sandwich Pattern covers BOTH attention biases (primacy AND recency). Single-position placement only covers one.

## FORBIDDEN

- Process invariants as table rows in Section 2 without matching directives
- Process gates without `***` delimiter formatting
- Process gates in middle sections only (must be primacy OR recency)
- Weak modals in process gates ("should brainstorm", "consider checking")
