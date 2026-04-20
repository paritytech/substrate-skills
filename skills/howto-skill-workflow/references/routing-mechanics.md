---
quadrant: reference
uid: b7d2e8f1  # NO LEETSPEAK
---

# Routing Mechanics Reference

## JSON Schema Routing

Derived from P5 (two subsystems): structured routing data is machine-parseable by tooling.

```json
{
  "type": "object",
  "properties": {
    "user_intents": {
      "type": "array",
      "items": { "type": "string" },
      "minItems": 1
    },
    "complexity": {
      "type": "string",
      "enum": ["low", "medium", "high"]
    },
    "risk": {
      "type": "string",
      "enum": ["low", "medium", "high"]
    },
    "artifacts": {
      "type": "array",
      "items": { "type": "string" }
    }
  },
  "required": ["user_intents", "artifacts"]
}
```

### Decision Matrix Format

```markdown
| User Intent     | Action                    | Complexity/Risk | Artifacts                                |
| :-------------- | :------------------------ | :-------------- | :--------------------------------------- |
| "Intent phrase" | Load artifacts → delegate | Low/Low         | references/file1.md, references/file2.md |
| STOP condition  | **STOP** — Reason         | —               | —                                        |
```

Every intent row MUST list specific artifact files. STOP rows have no artifacts.

---

## Attention-Aware Placement

Derived from P2 (U-shaped attention): Liu et al (TACL 2024), Guo & Vosoughi (ACL 2025) — attention is strongest at START (primacy) and END (recency) of context.

| Zone   | Content                                            | Attention Weight |
| :----- | :------------------------------------------------- | :--------------- |
| TOP    | Routing decisions, intent classification, matrices | Primacy (max)    |
| BOTTOM | FORBIDDEN/NEVER/STOP, output contracts             | Recency (max)    |
| MIDDLE | Supporting detail, exemplars, references           | Attenuated       |

---

## Intent Classification

```markdown
<intent_classification>
BEFORE loading local artifacts: Analyze the user request. Identify ALL intents.
Load merged artifacts from ALL applicable rows.
</intent_classification>
```

Multi-intent requests require loading artifacts from all matching routing rows.

---

## Reference Loading Strategies

Derived from P1 (token economy), P5 (two subsystems), P9 (FCIS separation).

The Decision Matrix routes intent to action, but does NOT tell the LLM _which reference files to actually Read_. Without explicit loading instructions, LLMs skip references/ and answer from memory — violating P9 (the whole point of externalizing knowledge).

**Each skill MUST include loading instructions in its SKILL.md.** The strategies below are validated patterns. The skill author picks based on reference count, file relationships, and domain complexity.

### Tier 1: Task-Cluster Routing (RECOMMENDED for skills with 5+ references)

Group reference files by user task. The LLM matches the user's task, then `Read` ALL files in that cluster.

```xml
<routing_matrix>
  <cluster task="Define API endpoints">
    <file>endpoint-schema.md</file>
    <file>error-format.md</file>
    <file>auth-requirements.md</file>
  </cluster>
  <cluster task="Configure middleware">
    <file>middleware-order.md</file>
    <file>rate-limits.md</file>
  </cluster>
</routing_matrix>
```

**Resolution Rules:**

- One task → `Read` ALL files in that cluster (parallel reads encouraged)
- Two tasks → merge both clusters, deduplicate filenames
- No match → answer from SKILL.md body only
- NEVER load reference files not in the matched cluster(s)

**Why clusters, not intent→single-file:** Single-file routing produces 3 failure modes: (1) LLM reads nothing and answers from memory, (2) LLM reads the wrong file because the intent mapping was too granular, (3) LLM needs context from multiple files but only loaded one. Clusters load the complete context for a task.

### Tier 2: Verification Gate (REQUIRED for all skills with references/)

After each `Read`, extract the `uid:` value from the file's YAML frontmatter (first 5 lines). Match it against the UID inventory in this skill's AGENTS.md.

- MISMATCH → STOP → re-read the file.
- Still fails → report the UID mismatch to the user.
- Do NOT proceed with stale or missing references.

### Tier 3: Citation Requirement (REQUIRED for architecture/design skills)

Every architectural decision or pattern recommendation in the response MUST cite the specific H2/H3 heading from the reference file.

Example: `Use Problem Details for error responses (→ error-format.md § RFC 9457).`

### Loading Anti-Patterns

| Pattern                          | Status    | Reason                                      |
| :------------------------------- | :-------- | :------------------------------------------ |
| Intent → single file             | FORBIDDEN | Too narrow; LLM answers from memory instead |
| Loading all references always    | FORBIDDEN | Violates P1 (token economy)                 |
| Loading without UID verification | FORBIDDEN | Stale/mismatched references undetected      |
| Answering without reading refs   | FORBIDDEN | LLM hallucinates patterns not in references |
| No loading instruction in SKILL  | FORBIDDEN | LLM skips references by default             |

---

## FORBIDDEN

- Empty "Artifacts" column
- Missing decision matrix
- Overlapping intents (ambiguous routing)
- Predictable artifact names ("utils.md", "common.md")

---
