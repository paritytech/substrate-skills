---
quadrant: reference
uid: 2de4f5ba  # NO LEETSPEAK
---

# Materiality Gate

Pre-screen assessment before Destructive Review. Prevents over-engineering.

## Check Categories

| Check                      | PASS Criteria              | Typical Status      |
| -------------------------- | -------------------------- | ------------------- |
| Decision matrix functional | ≥4 rows with User Intent   | MATERIAL if <4      |
| Anti-patterns present      | Section 5 has ≥5 FORBIDDEN | TRIVIAL if <5       |
| References coherent        | All paths resolve          | MATERIAL if broken  |
| Exemplar count sufficient  | ≥3 pairs (atomic)          | TRIVIAL if <3       |
| Weak modal density         | Weak modals not dominant   | TRIVIAL if dominant |
| Imperative density         | Imperative tokens present  | TRIVIAL if absent   |

## Classification

| Status        | Definition         | Action                                 |
| ------------- | ------------------ | -------------------------------------- |
| PASS          | Meets criteria     | None                                   |
| FAIL-MATERIAL | Structural failure | Opens Destructive Review               |
| FAIL-TRIVIAL  | Cosmetic issue     | Iterative fix, skip Destructive Review |

## Gate Criteria Specification

Gate OPEN conditions:

- Any check results in FAIL-MATERIAL status

Gate CLOSED conditions:

- All checks result in PASS status
- All checks result in FAIL-TRIVIAL status (no material failures)

---

(End of file)
