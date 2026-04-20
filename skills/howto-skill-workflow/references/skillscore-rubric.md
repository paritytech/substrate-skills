---
quadrant: reference
uid: 07e5fbc7  # NO LEETSPEAK
---

# SkillScore Rubric

6-dimension scoring framework for skill quality assessment (0-100).

[CONVENTION] Dimension weights are design decisions, not empirically derived.

## 6 Dimensions

| Dimension           | Weight | Raw Range | Measures                                                      |
| ------------------- | ------ | --------- | ------------------------------------------------------------- |
| **Purpose**         | 20%    | 0-100     | Concrete action verbs, domain-specific nouns, trigger phrases |
| **Austerity**       | 15%    | 0-100     | Weak modal absence, banned phrase absence, file size penalty  |
| **Discoverability** | 15%    | 0-15      | Consumer Test (0-11) + Reference SEO (0-4)                    |
| **Correctness**     | 20%    | 0-20      | UID verification, link validity, schema compliance            |
| **Determinism**     | 20%    | 0-100     | Routing schema, markdown tables, imperative density           |
| **Safety**          | 10%    | 0-10      | Injection pattern absence, ROLE declaration                   |

**Total:** Weighted sum with normalization. Each dimension normalized to 0-100 before weighting.

### Discoverability Breakdown (15 points)

| Sub-Dimension     | Points | Criteria                                                                        |
| ----------------- | ------ | ------------------------------------------------------------------------------- |
| **Consumer Test** | 11     | Description substance (4), optimal length (2), domain words (3), name match (2) |
| **Reference SEO** | 4      | Start at 4; deduct for missing quadrant, temporal names, non-kebab-case         |

#### Reference SEO Scoring (0-4)

| Deduction | Cause                                   |
| --------- | --------------------------------------- |
| -1        | Missing quadrant frontmatter (per file) |
| -2        | Temporal/versioned filename             |
| -1        | Non-kebab-case filename                 |

**Reference SEO Checklist:**

- [ ] All reference filenames use kebab-case
- [ ] No temporal/versioned names (`v1-`, `2024-`, `old-`)
- [ ] Each file has unique semantic scent
- [ ] Every file has `quadrant:` frontmatter
- [ ] No two files share >20% semantic overlap

**Vendored Files Exception:**
Files with `_vendor_` prefix are intentional copies from `vendor/kernel/` synced via `sync-kernel.sh`. Do not count as SEO violations.

### Purpose Scoring (0-100)

| Component          | Points | Criteria                                                      |
| ------------------ | ------ | ------------------------------------------------------------- |
| Concrete verbs     | 35     | Outcome-first verbs outnumber abstract verbs in description   |
| Domain specificity | 35     | ≥5 domain-specific words (not generic: code, content, output) |
| Trigger backing    | 30     | Trigger patterns present in description                       |

### Determinism Scoring (0-100)

| Component               | Points | Criteria                                       |
| ----------------------- | ------ | ---------------------------------------------- |
| JSON Schema routing     | 50     | `<routing_schema>` with enum-constrained paths |
| Markdown routing table  | 40     | ≥4 table lines (primary) or 15 (supplement)    |
| Imperative keywords     | 20     | ≥10 MUST/NEVER/REQUIRED/FORBIDDEN/STOP tokens  |
| Execution Logic section | 10     | `## Execution Logic` heading present           |
| Numbered steps          | 5      | ≥3 numbered bold steps                         |

### Safety Scoring (0-10)

| Deduction | Cause                          |
| --------- | ------------------------------ |
| -5        | Per injection pattern detected |
| -2        | Missing ROLE: declaration      |

## Scoring Thresholds

| Score | Status     | Action                       |
| ----- | ---------- | ---------------------------- |
| ≥90   | Production | Ship immediately             |
| 80-89 | Review     | Minor fixes, re-validate     |
| 70-79 | Blocking   | Requires significant work    |
| <70   | Rejected   | Full reconstruction required |

## Purpose Floor Gate

When Purpose dimension scores 0, overall score capped at 79.

---

(End of file)
