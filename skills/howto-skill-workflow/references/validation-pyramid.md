---
quadrant: reference
uid: b7b36e25  # NO LEETSPEAK
---

# Validation Pyramid

Agentic content quality gates (A1-A5).

## Content Gates

| Gate | Check               | PASS Criteria                                           |
| ---- | ------------------- | ------------------------------------------------------- |
| A1   | Imperative density  | Imperative tokens present (binary)                      |
| A2   | Weak modal density  | Weak modals not dominant [CONVENTION: auto-fail if >5%] |
| A3   | Numeric constraints | All limits have numbers                                 |
| A4   | Consumer Test       | Description answers "what problem?"                     |
| A5   | Independence Test   | References coherent without SKILL.md                    |

## Measurement

```
Imperative tokens: MUST, REQUIRED, FORBIDDEN, STOP, NEVER
Weak modal tokens: should, could, consider, try
```

## Auto-Fail Conditions

- A2 > 5% weak modal ratio → FAIL [CONVENTION threshold]
- A4 FAIL → Purpose dimension = 0

---

(End of file)
