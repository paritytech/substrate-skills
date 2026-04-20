---
quadrant: reference
uid: e1f2a3b4  # NO LEETSPEAK
---

# First Principles of Agent Skill Design

> Design axioms for agent skills, grounded in the AgentSkills spec (agentskills.io) and established LLM behavior.

---

## Grounding Derivation

The AgentSkills spec (agentskills.io/specification) defines skills as directories: SKILL.md + optional scripts/, references/, assets/. Skills with code, docs, and resources are programs. Software architecture patterns apply to programs. This yields FCIS:

| Step | Claim                                                                                       | Source                          | Type              |
| ---- | ------------------------------------------------------------------------------------------- | ------------------------------- | ----------------- |
| 1    | Skills = directories with SKILL.md + scripts/ + references/ + assets/                       | AgentSkills spec                | SPEC              |
| 2    | Skills with code, docs, and resources are programs                                          | Software engineering definition | AXIOM             |
| 3    | Programs benefit from separation of concerns                                                | Software architecture           | AXIOM             |
| 4    | FCIS maps: SKILL.md = imperative shell (routing), references/ = functional core (knowledge) | Derived: steps 1-3              | CONVENTION        |
| 5    | Progressive disclosure = FCIS loading: metadata → instructions → resources on demand        | AgentSkills spec + step 4       | SPEC + CONVENTION |

Every principle below is tagged: **SPEC** (from agentskills.io), **EMPIRICAL** (established LLM behavior), **CONVENTION** (our design decision with derivation chain), or **DERIVED** (follows from tagged foundations).

---

## Foundational Constraints

| ID | Name               | Source                                                           | Type      |
| -- | ------------------ | ---------------------------------------------------------------- | --------- |
| P1 | Finite Context     | AgentSkills spec (<500 lines, <5k tokens)                        | SPEC      |
| P2 | U-shaped Attention | Established LLM behavior ("Lost in the Middle", Liu et al. 2024) | EMPIRICAL |
| P3 | Signal Dilution    | Derived: P1 + P2                                                 | DERIVED   |
| P4 | Token-by-Token Gen | LLM architecture property                                        | EMPIRICAL |
| P5 | Two Subsystems     | AgentSkills spec: YAML frontmatter (tooling) + MD body (LLM)     | SPEC      |
| P6 | Loading Cost       | Derived: P1 — content loaded by >1 skill externalized            | DERIVED   |

---

## Principle 1: Bottom-Up Reconstruction

Delete first, then rebuild only what is essential.

**4 Phases:**

| Phase | Action   | Description                                       |
| ----- | -------- | ------------------------------------------------- |
| 1     | Audit    | Inventory files, map semantic overlaps            |
| 2     | Extract  | Merge overlapping concepts, split monoliths       |
| 3     | Rebuild  | Create new reference files from extracted essence |
| 4     | Validate | Run G1-G9 gates, calculate SkillScore             |

**Source:** Bottom-up reconstruction methodology (Deletion Categories section below).

---

## Principle 2: Cohesive Workflow Design

Single-verb descriptions with procedural unity and shared internal state.

**Execution:**

- Scope skills to single-verb descriptions
- Maintain procedural unity across steps
- Preserve shared internal state for sequential dependencies
- AVOID over-atomicization (micro-services fallacy)
- USE primitives (Read/Grep/Glob/Bash) over wrappers

**Rationale:** Over-atomicization fractures reasoning, consumes tokens, triggers hallucination snowball.

**Source:** references/authoring-standards.md, references/architecture-anatomy.md

---

## Principle 3: Progressive Disclosure + 4-Part Description

Level-1 description uses 4-part compact format. Derived from P1 (token economy) and P5 (machine-parseable routing data).

**4-Part Compact Format (≤1024 chars, third-person present):**

| Part | Name      | Content                                      |
| ---- | --------- | -------------------------------------------- |
| 1    | WHAT      | Action + target + outcome                    |
| 2    | WHEN      | "Use when the user [exact phrases/scenario]" |
| 3    | DO NOT    | Negative boundaries                          |
| 4    | Guarantee | "Guarantees [metric] via [method]"           |

**Example:**

```
Analyzes Figma files and generates developer handoff docs. Use when the user uploads .fig files or asks for 'design specs'. Do not use for UI mockups without Figma source. Guarantees pixel-perfect specs via design token extraction.
```

**Source:** references/authoring-standards.md (uid: c4d5e6f7)

---

## Principle 4: Diataxis Purity

NEVER mix REFERENCE and HOW-TO modes in one skill.

**REFERENCE Mode:** Declarative knowledge — tables, definitions, principles, specifications.

**HOW-TO Mode:** Procedural knowledge — Goal, Prerequisites, Step 1, Step 2, ..., Result.

**Rationale:** Mixing modes creates semantic confusability. REFERENCE = declarative. HOW-TO = procedural.

**Source:** references/architecture-anatomy.md (uid: a3f7c9e2)

---

## Principle 5: Machine-Readable Constraints

Imperative vocabulary only. All limits numeric. Derived from P2 (primacy/recency placement).

**Imperative Vocabulary:**

- **MUST** — Non-negotiable requirements
- **REQUIRED** — Mandatory elements
- **FORBIDDEN** — Prohibited patterns
- **NEVER** — Absolute prohibitions
- **STOP** — Halting conditions

**Weak Modals (FORBIDDEN):** should, could, consider, might, maybe

**Structural Placement (from P2):**

- **TOP** (primacy): Routing, schemas, structural constraints
- **BOTTOM** (recency): Behavioral constraints — FORBIDDEN, NEVER, STOP

**Source:** references/authoring-standards.md (uid: c4d5e6f7)

---

## Principle 6: UID + Protected Invariants + Destructive Review

Every skill MUST have UID verification, Protected Invariants, and Destructive Review integration.

**UID Protocol:**

- 8-character hexadecimal (NO LEETSPEAK)
- Stored in frontmatter: `uid: a3f7c9e2`
- Verified before ANY file load

**Protected Invariants:**

- Declare frozen architectural decisions
- Excluded from Destructive Review assumption surfacing
- Example: "5-Section Anatomy", "UID Verification", "FCIS Separation"

**Destructive Review:**

1. Surface assumptions from Original Skill Thesis
2. Apply ONE rotated mutation lens (Scope/Adherence/Efficiency)
3. Diverge: Draft alternative architecture
4. Converge: Produce Delta Report + Remediation Report

---

## Principle 7: Attention-Aware Structure

Structural content at TOP (primacy), behavioral constraints at BOTTOM (recency). Derived from P2.

**Placement by Attention Pattern:**

| Position | Content Type                | Attention Strength |
| -------- | --------------------------- | ------------------ |
| TOP      | Routing, schemas, decisions | High (primacy)     |
| BOTTOM   | FORBIDDEN, NEVER, STOP      | High (recency)     |

**Source:** references/routing-mechanics.md (uid: b7d2e8f1)

---

## Principle 8: Objective + Criteria Delegation

Define success criteria, never prescribe reasoning path. Derived from P4 (model finds its own optimal path).

**Ticket Format:**

```
OBJECTIVE: [What to achieve]
SUCCESS CRITERIA: [Measurable outcomes]
FAILURE MODES: [What could go wrong]
CONSTRAINTS: [Boundaries]
```

**NOT:**

```
Step 1: Do X
Step 2: Do Y
Step 3: Do Z
```

**Rationale:** Micro-step prescriptions limit model capability. Objectives + criteria enable optimal pathfinding.

**Source:** references/authoring-standards.md

---

## Principle 9: FCIS — Functional Core / Imperative Shell

FCIS boundary is WITHIN SKILL.md. Derived from P5 (two subsystems with different parsing capabilities).

**Architecture:**

| Layer       | Format | Consumed By     | Contains                     |
| ----------- | ------ | --------------- | ---------------------------- |
| Frontmatter | YAML   | Tooling         | Routing, deps, permissions   |
| Body        | MD     | LLM             | Domain knowledge, pure logic |
| references/ | MD     | LLM (on demand) | Externalized knowledge       |

**FCIS Rules:**

- References/ contain ONLY: tables, definitions, principles, specifications
- SKILL.md frontmatter contains ONLY: routing, workflow dispatch, security boundaries
- No reference file may contain: IF/THEN branching, Step N procedures, conditional routing
- No SKILL.md may contain: domain definitions that belong in references

**Reference Loading (derived from P1, P5, P9):** Skills with references/ MUST include explicit loading instructions in SKILL.md. Without them, LLMs skip references and answer from memory — negating P9. Strategy is domain-specific (see routing-mechanics.md § Reference Loading Problem).

**Violation Detection:** Any reference file containing `IF`, `THEN`, `Step N`, `when X do Y` fails FCIS.

---

## Deletion Categories (from Bottom-Up Reconstruction)

Delete reference files in these categories:

| Category              | Definition                        | Example          |
| --------------------- | --------------------------------- | ---------------- |
| Base Model Redundancy | Knowledge already in base model   | "What is JSON?"  |
| Unreachable Reference | Not linked from Decision Matrix   | orphan-file.md   |
| Vibe Instruction      | Subjective without constraints    | "Be helpful"     |
| Tutorial Leak         | Step-by-step instead of reference | "First, do X..." |
