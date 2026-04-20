---
quadrant: reference
uid: a3f7c9e2  # NO LEETSPEAK
---

# Architecture & Anatomy Reference

## 5-Section Anatomy (Non-Negotiable)

### Section Order

| # | Section                   | Purpose                                                 |
| - | ------------------------- | ------------------------------------------------------- |
| 1 | **Mode & Protocol**       | Execution mode, role, constraints, protected invariants |
| 2 | **Global Invariants**     | UID verification gate, reference files, universal rules |
| 3 | **Decision Matrix**       | Intent classification, routing schema, artifact mapping |
| 4 | **Contrastive Exemplars** | ✅ CORRECT vs ❌ FAIL with Thinking Traces              |
| 5 | **Anti-Patterns**         | FORBIDDEN patterns, output contracts, recency gate      |

**Rationale:** Section order follows P2 (U-shaped attention): TOP = primacy (first impression), BOTTOM = recency (last impression). Attention-aware placement maximizes relevant information retrieval within finite context.

---

## Frontmatter Specification (AgentSkills)

### Required Fields

| Field         | Type   | Constraint               |
| ------------- | ------ | ------------------------ |
| `name`        | string | Max 64 chars, kebab-case |
| `description` | string | Max 1024 chars           |

### Optional Fields

| Field           | Type   | Constraint                 |
| --------------- | ------ | -------------------------- |
| `license`       | string | -                          |
| `compatibility` | string | Max 500 chars              |
| `metadata`      | object | Arbitrary key-value pairs  |
| `allowed-tools` | string | Space-separated tool names |

**Note:** `metadata.uid` is an internal convention, not part of the AgentSkills spec.

---

## Protected Invariants

Artifacts MAY declare frozen architectural decisions:

```markdown
## Protected Invariants

1. **5-Section Anatomy:** Mode → Global → Matrix → Exemplars → Anti-Patterns
2. **UID Verification:** 8-char hex extraction REQUIRED
3. **Attention-Aware Placement:** Declarative TOP (primacy), Behavioral BOTTOM (recency)
```

**Rule:** Protected Invariants are EXCLUDED from Destructive Review assumption surfacing.

---

## Skill Types

### Atomic Skill

- **Structure:** Single responsibility (create, validate, or fix)
- **Examples:** skill-validator, skill-fixer

### Orchestration Skill

- **Structure:** Delegates to atomic skills
- **Examples:** skill-creator-v7

---

## Line Budgets

**AgentSkills spec:** SKILL.md <500 lines, instructions <5k tokens.

| Document     | Budget       | Basis                     |
| :----------- | :----------- | :------------------------ |
| SKILL.md     | <500 lines   | AgentSkills spec          |
| instructions | <5k tokens   | AgentSkills spec          |
| AGENTS.md    | Concise (P1) | No spec limit; P1 applies |

---

## FORBIDDEN Patterns

- Missing or reordered sections
- Frontmatter without required fields
- Predictable UIDs (version strings, headings)
- SKILL.md exceeding 500 lines
