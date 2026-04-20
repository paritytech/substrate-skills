---
quadrant: reference
uid: c4d5e6f7  # NO LEETSPEAK
---

# Authoring Standards Reference

## Imperative Vocabulary

### REQUIRED Tokens (Use Freely)

| Token         | Usage                       | Example                       |
| ------------- | --------------------------- | ----------------------------- |
| **MUST**      | Non-negotiable requirements | "You MUST verify the UID"     |
| **REQUIRED**  | Mandatory elements          | "REQUIRED: Decision Matrix"   |
| **FORBIDDEN** | Prohibited patterns         | "FORBIDDEN: Weak modals"      |
| **NEVER**     | Absolute prohibitions       | "NEVER skip UID verification" |
| **STOP**      | Halting conditions          | "STOP if mismatch detected"   |

### FORBIDDEN Tokens (Weak Modals)

| Token    | Status    | Replacement        |
| -------- | --------- | ------------------ |
| should   | FORBIDDEN | MUST or REQUIRED   |
| could    | FORBIDDEN | MUST or REQUIRED   |
| consider | FORBIDDEN | Evaluate → Decide  |
| might    | FORBIDDEN | MUST or clarify    |
| maybe    | FORBIDDEN | Explicit condition |

---

## Austere Tone

### Characteristics

- **Direct:** No conversational filler
- **Precise:** Specific numbers, not ranges
- **Imperative:** Commands, not suggestions
- **Minimal:** Every line serves routing or behavior

### Examples

| ❌ FAIL (Conversational)     | ✅ PASS (Austere)          |
| ---------------------------- | -------------------------- |
| "You might want to check..." | "Verify: [specific check]" |
| "It's a good idea to..."     | "MUST: [specific action]"  |
| "Consider using..."          | "Use: [specific tool]"     |
| "As an AI assistant..."      | (Delete entirely)          |

---

## Numeric Constraints

### Rule: ALL Limits MUST Have Numbers

| ❌ FAIL         | ✅ PASS      |
| --------------- | ------------ |
| "Keep it short" | "<500 lines" |
| "Not too many"  | "4-6 rows"   |
| "Small files"   | "<150 lines" |

---

## Description Field Standards

**Description field:** MUST use compact 4-part variant (see first-principles-manifesto.md Principle 3).

### 4-Part Compact Variant Structure

| Part | Name                              | Content                                        |
| ---- | --------------------------------- | ---------------------------------------------- |
| 1    | **Action Purpose (WHAT)**         | Crisp verb + target + outcome                  |
| 2    | **Explicit Triggers (WHEN)**      | "Use when the user [exact phrases / scenario]" |
| 3    | **Boundary Limitations (DO NOT)** | Negative triggers to prevent context clash     |
| 4    | **Guarantee / Approach (HOW)**    | "Guarantees [metric] via [method]"             |

### Format Requirements

- **Length**: ≤1024 characters (spec constraint: description field max 1024 chars)
- **Voice**: Third-person, present tense
- **Forbidden**: First/second person ("I create", "you can"), weak modals

---

## Consumer Test

**Question:** "Does this tell me what problem it solves?"

### Outcome-First (PASS)

- "Create REST APIs. Triggers on: 'create api'"
- "Validate skill quality. Triggers on: 'score skill'"

### Implementation-First (FAIL)

- "Uses COSTAR + CLEAR + Diataxis framework"
- "Implements advanced patterns"

---

## Information Scent

### File Naming Rules

| Rule                | Constraint             | FAIL                 | PASS                        |
| ------------------- | ---------------------- | -------------------- | --------------------------- |
| High Scent          | Name predicts contents | `utils.md`           | `jwt-validation-rules.md`   |
| Kebab-Case          | Hyphens as separators  | `AuthSecurity_v2.md` | `auth-security-patterns.md` |
| No Temporal Pinning | Version in frontmatter | `api-2026.md`        | `api-patterns.md`           |

### Orthogonality Principle

Files sharing >20% semantic overlap should be consolidated.

---

## FORBIDDEN

- Weak modals (should, could, consider)
- Vague numeric constraints ("few", "some", "many")
- Conversational filler ("As an AI...", "It's important to...")
- Implementation inventory in descriptions
- Writing descriptions without 4-part compact variant (purpose + triggers + boundaries + guarantee)

---
