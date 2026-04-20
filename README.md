# substrate-skills

Claude Code skill plugin for Substrate / Polkadot SDK development.

## Skills included

| Skill | Description |
|---|---|
| `frame-pallet-guide` | FRAME pallet development best practices, patterns, and anti-patterns for Substrate runtime development. Covers pallet structure, storage types, extrinsics, testing, and benchmarking. |
| `howto-skill-workflow` | Meta-skill for creating, validating, and improving Claude Code skills using FCIS architecture and the validation pyramid (G1–G9 gates). |

## Installation

Add the marketplace and install the plugin:

```
/plugin marketplace add paritytech/substrate-skills
/plugin install substrate-skills@substrate-skills
```

To verify it's installed, run `/plugin` to open the plugin manager.

## Usage

Once installed, the skills are available automatically. Claude will invoke them when relevant, or you can call them explicitly:

```
/substrate-skills:frame-pallet-guide
/substrate-skills:howto-skill-workflow
```

### frame-pallet-guide

Use when building new pallets, reviewing pallet code, or debugging pallet issues. Enforces:

- `no_std` compliance
- Bounded storage with `MaxEncodedLen`
- Safe arithmetic (`checked_*` / `saturating_*`)
- Proper extrinsic structure (`call_index`, weight, origin checks)
- Deterministic execution (no `HashMap`, `f32/f64`, OS randomness)

### howto-skill-workflow

Use when creating, editing, or validating Claude Code skills. Provides:

- FCIS (Frontmatter-Compatibility-Information-Shell) architecture
- 5-section skill anatomy
- G1–G9 boolean gate validation
- SkillScore 6-dimension rubric
- `validate_skill.py` for automated quality checks

## License

GPL-3.0-only
