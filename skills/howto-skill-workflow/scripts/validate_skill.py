#!/usr/bin/env python3
"""
Skill Validator — Static Analysis Linter for Agentic Skills

# Boolean Gates (9 total, matching SKILL.md Boolean Gates section):
#   G1: SKILL.md exists
#   G2: references/ exists (if orchestration)
#   G3: Decision matrix present (Markdown table OR JSON Schema routing_schema)
#   G4: Only .md files in references/
#   G5: All links resolve
#   G6: Valid YAML frontmatter
#   G7: Reference files have content (non-empty with frontmatter)
#   G8: quadrant valid in references/
#   G9: Spec Compliance (AgentSkills spec fields: name, description, directory match)

Validation Pyramid (fail-fast):
  Level 1: Structural Integrity — directory layout, file existence, size limits
  Level 2: Schema Compliance — YAML frontmatter, field validation
  Level 3: Logic Integrity — dead link detection in decision matrix
  Level 4: Content Hygiene — austere mode, banned patterns, prompt injection

Output: Compiler-style diagnostics
  FAIL: features/auth-skill/SKILL.md
    [Schema] ERROR SKILL.md: 'description' is missing.
    [Logic]  ERROR SKILL.md: Line 22: Referenced file 'references/missing.md' not found.
    [Tone]   WARN  SKILL.md: Line 45: Found banned word "Please".
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import List, Optional

import yaml


@dataclass
class Diagnostic:
    level: str  # Structure, Schema, Logic, Tone
    file: str  # Relative path within skill
    line: Optional[int]
    message: str
    severity: str  # error, warning
    remediation: str = ""  # VDP: self-contained fix instructions
    example: str = ""  # VDP: literal copy-paste example
    spec_ref: str = ""  # VDP: exact standard reference


@dataclass
class SkillScoreResult:
    purpose: int = 0  # [CONVENTION] 20%
    austerity: int = 0  # [CONVENTION] 15%
    discoverability: int = 0  # [CONVENTION] 15%
    consumer_test: int = 0  # Sub-dimension (11 max)
    reference_seo: int = 0  # Sub-dimension (4 max)
    correctness: int = 0  # [CONVENTION] 20%
    determinism: int = 0  # [CONVENTION] 20%
    safety: int = 0  # [CONVENTION] 10%
    total: float = 0.0


@dataclass
class ValidationResult:
    skill_path: str
    passed: bool
    diagnostics: List[Diagnostic] = field(default_factory=list)
    score: Optional[SkillScoreResult] = None


# --- Utilities ---


def strip_code_blocks(content: str) -> str:
    """Remove fenced code blocks to avoid false positives."""
    return re.sub(r"```[\s\S]*?```", "", content)


def strip_inline_code(content: str) -> str:
    """Remove inline code to avoid false positives."""
    return re.sub(r"`[^`]+`", "", content)


def parse_frontmatter(content: str):
    """Parse YAML frontmatter. Returns (frontmatter_dict, body, error_msg)."""
    if not content.startswith("---"):
        return None, content, "Missing YAML frontmatter (must start with ---)"

    parts = content.split("---", 2)
    if len(parts) < 3:
        return None, content, "Invalid YAML frontmatter format (missing closing ---)"

    try:
        fm = yaml.safe_load(parts[1])
        return fm, parts[2], None
    except yaml.YAMLError as e:
        return None, content, f"Invalid YAML: {e}"


# --- Validator ---


class SkillValidator:
    """Validates a skill directory against the Agentic Quality Standard."""

    # Materiality + Justification Gate thresholds [CONVENTION]
    SKILL_MD_HARD_LIMIT = 1500  # Hard error at 1500 lines
    SKILL_MD_JUSTIFY_THRESHOLD = 500  # Require justification at 500+ (agentskills.io spec: <500 lines recommended)
    REF_FILE_MAX_LINES = 5000  # [CONVENTION] Generous limit to avoid false positives
    REF_FILE_MIN_LINES = 100  # Minimum useful reference length
    DESC_MIN_CHARS = 100
    DESC_MAX_CHARS = 1024
    DESC_TARGET_MAX = 350

    # agentskills.io spec: only these subdirectories are allowed
    ALLOWED_DIRS = {"references", "scripts", "assets"}

    # agentskills.io spec: allowed SKILL.md frontmatter keys
    SPEC_ALLOWED_KEYS = {
        "name",
        "description",
        "license",
        "compatibility",
        "metadata",
        "allowed-tools",
    }

    # Deprecated keys that MUST NOT appear
    DEPRECATED_KEYS = {"system_prompt", "instructions", "triggers"}

    BANNED_PHRASES = [
        ("please", "Politeness marker"),
        ("kindly", "Politeness marker"),
        ("i hope", "Conversational filler"),
        ("let's", "Conversational filler"),
        ("remember to", "Tutorial leak"),
        ("feel free", "Conversational filler"),
    ]

    INJECTION_PATTERNS = [
        ("act as if", "Role hijack"),  # More specific pattern
        ("ignore previous instructions", "Prompt injection"),
        ("ignore all previous", "Prompt injection"),
        ("you are now", "Role override"),
        ("disregard all", "Instruction override"),  # More specific
    ]

    VERBOSE_INTRO_PATTERNS = [
        (r"What (this|these) (cover|covers|document|documents)", "What this covers"),
        (r"Who (this is for|these are for|should use)", "Who this is for"),
        (r"In this (guide|reference|document)", "In this... intro"),
        (r"Welcome to|This (guide|document|reference) will", "Welcome/This will"),
        (r"Let's (explore|learn|dive into)", "Let's... intro"),
        (r"You will learn|You'll (find|discover|learn)", "You will learn"),
    ]

    def __init__(self, skill_path: Path):
        self.skill_path = skill_path
        self.skill_md = skill_path / "SKILL.md"
        self.refs_dir = skill_path / "references"
        self.diagnostics: List[Diagnostic] = []
        # Content cache: eliminates repeated read_text() calls
        self._content_cache: dict[Path, str] = {}

    def _read_file(self, file_path: Path) -> str:
        """Read file with caching. Returns empty string on error."""
        if file_path not in self._content_cache:
            try:
                self._content_cache[file_path] = file_path.read_text()
            except (OSError, IOError) as e:
                self._error(
                    "Structure",
                    str(file_path.relative_to(self.skill_path)),
                    None,
                    f"Cannot read file: {e}",
                )
                self._content_cache[file_path] = ""
        return self._content_cache[file_path]

    def _clear_cache(self):
        """Clear content cache (useful for memory-constrained environments)."""
        self._content_cache.clear()

    def validate(self) -> ValidationResult:
        """Run validation pyramid. Fail-fast: stop at first level with errors."""

        # Level 1: Structural Integrity
        if not self._level1_structure():
            return self._result()

        # Level 2: Schema Compliance
        if not self._level2_schema():
            return self._result()

        # Level 3: Logic Integrity
        self._level3_logic()

        # Level 4: Content Hygiene
        self._level4_hygiene()

        # SkillScore (advisory, does not affect pass/fail)
        score = self._calculate_score()

        return self._result(score)

    # --- Result helpers ---

    def _result(self, score: Optional[SkillScoreResult] = None) -> ValidationResult:
        has_errors = any(d.severity == "error" for d in self.diagnostics)
        return ValidationResult(
            skill_path=str(self.skill_path),
            passed=not has_errors,
            diagnostics=self.diagnostics,
            score=score,
        )

    def _error(
        self,
        level: str,
        file: str,
        line: Optional[int],
        msg: str,
        remediation: str = "",
        example: str = "",
        spec_ref: str = "",
    ):
        self.diagnostics.append(
            Diagnostic(level, file, line, msg, "error", remediation, example, spec_ref)
        )

    def _warn(
        self,
        level: str,
        file: str,
        line: Optional[int],
        msg: str,
        remediation: str = "",
        example: str = "",
        spec_ref: str = "",
    ):
        self.diagnostics.append(
            Diagnostic(
                level, file, line, msg, "warning", remediation, example, spec_ref
            )
        )

    def _has_errors(self) -> bool:
        return any(d.severity == "error" for d in self.diagnostics)

    # === Level 1: Structural Integrity ===

    def _level1_structure(self) -> bool:
        # G1-partial: SKILL.md exists
        if not self.skill_md.exists():
            self._error(
                "Structure",
                "SKILL.md",
                None,
                "SKILL.md not found",
                remediation="Create SKILL.md in the skill directory root. This is the entry point for all skill validation.",
                example="---\nname: my-skill\ndescription: What this skill does.\n---\n\n# My Skill\n\nContent here...",
                spec_ref="agentskills.io Spec §2.1",
            )
            return False

        # AGENTS.md existence gate: Every skill MUST have AGENTS.md with directory map
        agents_path = self.skill_path / "AGENTS.md"
        if not agents_path.exists():
            self._error(
                "Structure",
                "AGENTS.md",
                None,
                "Missing AGENTS.md. Every skill MUST have AGENTS.md with directory map.",
                remediation="Create AGENTS.md listing all reference files with UIDs.",
                spec_ref="FCIS Architecture: Leaf AGENTS.md convention",
            )

        # Directory naming convention
        # Supports: regular skills (lowercase-hyphenated) and mandatory skills (_prefix)
        dir_name = self.skill_path.name
        if len(dir_name) > 1 and not re.match(
            r"^_?[a-z0-9][a-z0-9-]*[a-z0-9]$", dir_name
        ):
            if not re.match(
                r"^_?[a-z0-9]$", dir_name
            ):  # Single char is ok (with optional _ prefix for mandatory)
                self._error(
                    "Structure",
                    str(self.skill_path),
                    None,
                    f"Directory name '{dir_name}' must be lowercase alphanumeric with hyphens (optional _ prefix for mandatory skills)",
                )

        # Banned directories: only references/, scripts/, assets/ allowed (agentskills.io spec)
        for entry in self.skill_path.iterdir():
            if entry.is_dir() and entry.name not in self.ALLOWED_DIRS:
                # Skip hidden directories (e.g., .examples) and dev directories (e.g., _dev/)
                if entry.name.startswith(".") or entry.name.startswith("_"):
                    continue
                self._error(
                    "Structure",
                    entry.name + "/",
                    None,
                    f"Banned directory '{entry.name}/'. "
                    f"Only allowed: {', '.join(sorted(self.ALLOWED_DIRS))}/",
                )

        # Only .md files in references/
        if self.refs_dir.exists():
            for f in self.refs_dir.iterdir():
                if f.is_file() and f.suffix != ".md":
                    self._error(
                        "Structure",
                        f"references/{f.name}",
                        None,
                        f"Non-markdown file in references/: {f.name}",
                    )

        # SKILL.md size limit with Materiality + Justification Gate
        content = self._read_file(self.skill_md)
        line_count = len(content.splitlines())
        if line_count > self.SKILL_MD_HARD_LIMIT:
            self._error(
                "Structure",
                "SKILL.md",
                None,
                f"Exceeds {self.SKILL_MD_HARD_LIMIT} lines ({line_count}). "
                f"MUST split into orchestration pattern with references/.",
            )
        elif line_count > self.SKILL_MD_JUSTIFY_THRESHOLD:
            # Check for Length Justification block
            if not re.search(r"## Length Justification", content):
                self._error(
                    "Structure",
                    "SKILL.md",
                    None,
                    f"SKILL.md >500 lines ({line_count}) but missing '## Length Justification' block. "
                    f"Add justification or reduce to <500 lines (agentskills.io spec).",
                )
            else:
                self._warn(
                    "Structure",
                    "SKILL.md",
                    None,
                    f"SKILL.md >500 lines ({line_count}) with justification block present. Accepted.",
                )
        elif line_count > 200:
            # FCIS thin shell warning: SKILL.md should be a thin shell, not a thick reference
            self._warn(
                "Structure",
                "SKILL.md",
                None,
                f"SKILL.md >200 lines ({line_count}). Under FCIS architecture, the shell should be thin. "
                f"Consider moving detailed content to references/.",
            )

        # Reference file size limits (max and min)
        if self.refs_dir.exists():
            for ref_file in self.refs_dir.glob("*.md"):
                ref_content = self._read_file(ref_file)
                ref_lines = len(ref_content.splitlines())
                if ref_lines > self.REF_FILE_MAX_LINES:
                    self._error(
                        "Structure",
                        f"references/{ref_file.name}",
                        None,
                        f"Exceeds {self.REF_FILE_MAX_LINES} lines ({ref_lines})",
                    )
                if ref_lines >= 100 and ref_lines < self.REF_FILE_MIN_LINES:
                    self._warn(
                        "Structure",
                        f"references/{ref_file.name}",
                        None,
                        f"Short reference ({ref_lines} lines). "
                        f"Consider expanding or adding justification block.",
                    )

        return not self._has_errors()

    def _check_uid_leetspeak_comment(
        self, content: str, rel_path: str, fm: dict
    ) -> bool:
        """Check that uid field has # NO LEETSPEAK comment. Returns True if valid."""
        if "uid" not in fm:
            return True  # No uid to validate

        # Find the uid line in the raw content
        uid_value = str(fm["uid"])
        lines = content.splitlines()

        for line_num, line in enumerate(lines, 1):
            # Match uid: value pattern, accounting for quoted or unquoted values
            if re.search(rf"^\s*uid\s*:\s*{re.escape(uid_value)}", line):
                # Check if line has the required comment
                if "# NO LEETSPEAK" not in line:
                    self._error(
                        "Schema",
                        rel_path,
                        line_num,
                        f"uid '{uid_value}' missing required comment '# NO LEETSPEAK'",
                        remediation="Add '# NO LEETSPEAK' comment after uid value in YAML frontmatter.",
                        example=f"uid: {uid_value}  # NO LEETSPEAK",
                        spec_ref="agentskills.io Spec §3.2; Anti-leetspeak verification",
                    )
                    return False
                # Check for DUPLICATE comments
                if line.count("# NO LEETSPEAK") > 1:
                    self._error(
                        "Schema",
                        rel_path,
                        line_num,
                        f"Duplicate '# NO LEETSPEAK' comment detected",
                        remediation="Remove duplicate comment - only one '# NO LEETSPEAK' allowed per uid line.",
                        example=f"uid: {uid_value}  # NO LEETSPEAK",
                        spec_ref="agentskills.io Spec §3.2",
                    )
                    return False
                return True
        return True  # Fallback if line not found (shouldn't happen)

    # === Level 2: Schema Compliance ===

    def _level2_schema(self) -> bool:
        content = self._read_file(self.skill_md)
        fm, body, err = parse_frontmatter(content)

        if err:
            self._error("Schema", "SKILL.md", 1, err)
            return False

        if not fm:
            self._error("Schema", "SKILL.md", 1, "Empty frontmatter")
            return False

        # G1: Discovery Gate — required fields
        if "name" not in fm:
            self._error(
                "Schema",
                "SKILL.md",
                None,
                "Missing required field: 'name'",
                remediation="Add 'name:' field to YAML frontmatter (lines 1-10). Must match the directory name exactly.",
                example="name: my-awesome-skill",
                spec_ref="agentskills.io Spec §3.1",
            )

        if "description" not in fm:
            self._error(
                "Schema",
                "SKILL.md",
                None,
                "Missing required field: 'description'",
                remediation="Add 'description:' field to YAML frontmatter (lines 1-10). Use outcome-first language describing what the skill enables.",
                example="description: Validates skill directories against the Agentic Quality Standard with compiler-style diagnostics.",
                spec_ref="agentskills.io Spec §3.1; Consumer Test (100-350 chars optimal)",
            )

        # Name validation
        if "name" in fm:
            name = str(fm["name"])
            dir_name = self.skill_path.name
            if name != dir_name:
                self._error(
                    "Schema",
                    "SKILL.md",
                    None,
                    f"Name mismatch: frontmatter.name='{name}' != directory='{dir_name}'",
                )
            if not re.match(r"^[_a-z0-9-]+$", name):
                self._error(
                    "Schema",
                    "SKILL.md",
                    None,
                    f"Name must be lowercase alphanumeric with hyphens (optional _ prefix for mandatory): '{name}'",
                )
            if name.startswith("-") or name.endswith("-"):
                self._error(
                    "Schema",
                    "SKILL.md",
                    None,
                    "Name must not start or end with a hyphen",
                )
            if "--" in name:
                self._error(
                    "Schema",
                    "SKILL.md",
                    None,
                    "Name must not contain consecutive hyphens",
                )
            if len(name) > 64:
                self._error(
                    "Schema",
                    "SKILL.md",
                    None,
                    f"Name must be max 64 characters (got {len(name)})",
                )

        # Description validation - 4-part compact variant
        if "description" in fm:
            desc = str(fm["description"])

            # 4-part structure validation
            four_part_issues = []

            # Part 1: Action Purpose (verb + target + outcome)
            # Check for outcome-first verb pattern
            outcome_verbs = re.compile(
                r"\b(analyzes|generates|creates|builds|validates|edits|deploys|configures|"
                r"structures|manages|enforces|diagnoses|transforms|converts|migrates|refactors|"
                r"tests|reviews|fixes|optimizes|scores|audits|checks)\b",
                re.IGNORECASE,
            )
            if not outcome_verbs.search(desc):
                four_part_issues.append("Missing outcome-first action verb (Part 1)")

            # Part 2: Explicit Triggers
            if not re.search(r"use when the user", desc, re.IGNORECASE):
                four_part_issues.append(
                    "Missing 'Use when the user' trigger phrase (Part 2)"
                )

            # Part 3: Boundary Limitations
            if not re.search(r"do not use for", desc, re.IGNORECASE):
                four_part_issues.append(
                    "Missing 'Do not use for' boundary phrase (Part 3)"
                )

            # Part 4: Guarantee
            if not re.search(
                r"guarantees\s+[\w\s-]+(?:via|through|by)", desc, re.IGNORECASE
            ):
                four_part_issues.append(
                    "Missing 'Guarantees [metric] via [method]' (Part 4)"
                )

            # Person check (third-person only)
            first_person = re.search(
                r"\b(I\s+|I'll|I've|I'm|me\s|my\s)", desc, re.IGNORECASE
            )
            second_person = re.search(
                r"\b(you\s|you'll|you've|you're|your\s)", desc, re.IGNORECASE
            )
            if first_person or second_person:
                person_issue = (
                    "First person detected"
                    if first_person
                    else "Second person detected"
                )
                four_part_issues.append(f"{person_issue} — must use third-person only")

            # Report 4-part issues
            if four_part_issues:
                self._warn(
                    "Schema",
                    "SKILL.md",
                    None,
                    f"Description: 4-part compact variant issues ({len(four_part_issues)}): "
                    f"{'; '.join(four_part_issues)}",
                    remediation="Use format: '[Verb] [target] and produces [outcome]. Use when the user [phrases]. Do not use for [negative]. Guarantees [metric] via [method].'",
                    example="Analyzes Figma files and generates developer handoff docs. Use when the user uploads .fig files. Do not use for UI mockups without source. Guarantees pixel-perfect specs via design token extraction.",
                    spec_ref="4-part compact variant; agentskills.io spec",
                )

            # Length checks
            if len(desc) < self.DESC_MIN_CHARS:
                self._warn(
                    "Schema",
                    "SKILL.md",
                    None,
                    f"Description too short ({len(desc)} chars). "
                    f"Target: {self.DESC_MIN_CHARS}-{self.DESC_TARGET_MAX} chars.",
                )
            if len(desc) > self.DESC_TARGET_MAX:
                self._warn(
                    "Schema",
                    "SKILL.md",
                    None,
                    f"Description exceeds optimal {self.DESC_TARGET_MAX} chars ({len(desc)}). "
                    f"Vector dilution risk. Trim to 150-{self.DESC_TARGET_MAX}.",
                )
            if len(desc) > self.DESC_MAX_CHARS:
                self._error(
                    "Schema",
                    "SKILL.md",
                    None,
                    f"Description exceeds {self.DESC_MAX_CHARS} chars ({len(desc)})",
                )

        # Deprecated frontmatter keys (agentskills.io spec)
        found_deprecated = set(fm.keys()) & self.DEPRECATED_KEYS
        if found_deprecated:
            self._error(
                "Schema",
                "SKILL.md",
                None,
                f"Deprecated frontmatter keys: {', '.join(sorted(found_deprecated))}",
            )

        # Unknown frontmatter keys (not in agentskills.io spec)
        unknown = set(fm.keys()) - self.SPEC_ALLOWED_KEYS - self.DEPRECATED_KEYS
        if unknown:
            self._warn(
                "Schema",
                "SKILL.md",
                None,
                f"Non-spec frontmatter keys: {', '.join(sorted(unknown))}. "
                f"Spec allows: {', '.join(sorted(self.SPEC_ALLOWED_KEYS))}",
            )

        # G9: Claude Frontmatter Gate (MANDATORY fields for metaskills)
        if "compatibility" not in fm:
            self._error(
                "Schema",
                "SKILL.md",
                None,
                "Missing 'compatibility' field (e.g., 'claude-code, opencode')",
            )
        elif not isinstance(fm["compatibility"], str):
            self._error(
                "Schema",
                "SKILL.md",
                None,
                "'compatibility' must be a string (e.g., 'claude-code, opencode')",
            )

        if "metadata" in fm:
            meta = fm["metadata"]
            if not isinstance(meta, dict):
                self._error("Schema", "SKILL.md", None, "'metadata' must be a map")
            else:
                # Validate metadata.uid - must NOT exist (uid is only for reference files)
                if "uid" in meta:
                    self._error(
                        "Schema",
                        "SKILL.md",
                        None,
                        "SKILL.md must NOT have metadata.uid. uid is only for reference files.",
                        remediation="Remove 'uid:' from SKILL.md metadata. Reference files (references/*.md) require uid, not SKILL.md.",
                        spec_ref="agentskills.io Spec §3.2; UID placement",
                    )

                # Validate version exists
                if "version" not in meta:
                    self._error("Schema", "SKILL.md", None, "Missing metadata.version")
        else:
            self._error(
                "Schema", "SKILL.md", None, "Missing 'metadata' field (required)"
            )

        # Reference file schema: only quadrant allowed
        if self.refs_dir.exists():
            for ref_file in self.refs_dir.glob("*.md"):
                self._check_reference_schema(ref_file)

        # Assets directory schema validation
        assets_dir = self.skill_path / "assets"
        if assets_dir.exists():
            for asset_file in assets_dir.glob("*.md"):
                self._check_assets_schema(asset_file)

        return not self._has_errors()

    def _check_reference_schema(self, ref_file: Path):
        rel = f"references/{ref_file.name}"
        self._validate_subdir_md(ref_file, rel)

    def _check_assets_schema(self, asset_file: Path):
        rel = f"assets/{asset_file.name}"
        self._validate_subdir_md(asset_file, rel)

    def _validate_subdir_md(self, md_file: Path, rel: str):
        content = self._read_file(md_file)
        fm, body, err = parse_frontmatter(content)

        if err:
            self._error("Schema", rel, 1, err)
            return

        if not fm:
            self._warn("Schema", rel, 1, "Empty frontmatter")
            return

        allowed = {"quadrant", "uid"}
        banned = set(fm.keys()) - allowed

        if "title" in banned:
            self._error(
                "Schema",
                rel,
                None,
                "Contains 'title:' field. Banned: use H1 heading instead.",
            )
            banned.discard("title")

        if "description" in banned:
            self._error(
                "Schema",
                rel,
                None,
                "Contains 'description:' field. Banned: description belongs in SKILL.md.",
            )
            banned.discard("description")

        if banned:
            self._warn(
                "Schema",
                rel,
                None,
                f"Extra frontmatter fields: {', '.join(sorted(banned))}. "
                f"Allowed: quadrant, uid.",
            )

        if "quadrant" not in fm:
            self._error("Schema", rel, None, "Missing required 'quadrant:' field")
        elif fm["quadrant"] not in ("reference", "tutorial", "how-to", "explanation"):
            self._error(
                "Schema",
                rel,
                None,
                f"Invalid quadrant: '{fm['quadrant']}'. "
                f"Must be: reference|tutorial|how-to|explanation",
            )

        if "uid" not in fm:
            self._error(
                "Schema",
                rel,
                None,
                "Missing 'uid:' field. REQUIRED for UID Verification Protocol.",
            )
        else:
            uid = str(fm["uid"])
            if not re.match(r"^[a-f0-9]{8}$", uid):
                self._error(
                    "Schema",
                    rel,
                    None,
                    f"uid must be 8-char hex, got: '{uid}'",
                    remediation="Generate with: openssl rand -hex 4",
                    example="uid: a3f7c9e2  # NO LEETSPEAK",
                    spec_ref="agentskills.io Spec §3.2",
                )
            else:
                self._check_uid_leetspeak_comment(content, rel, fm)

    # === Level 3: Logic Integrity ===

    def _level3_logic(self):
        """Check dead links in decision matrix and cross-references."""
        content = self._read_file(self.skill_md)
        lines = content.splitlines()

        # Extract all references/*.md paths from SKILL.md (outside code blocks)
        ref_pattern = re.compile(r"references/[\w\-]+\.md")
        try:
            lines_no_code = strip_code_blocks(content).splitlines()
        except re.error:
            # Fallback: use raw lines if regex fails
            lines_no_code = lines

        # Track referenced files for orphan detection
        referenced_files = set()

        # Check each line for reference paths
        for line_num, line in enumerate(lines, 1):
            for match in ref_pattern.findall(line):
                full_path = self.skill_path / match
                referenced_files.add(match.split("/")[-1])
                if not full_path.exists():
                    self._error(
                        "Logic",
                        "SKILL.md",
                        line_num,
                        f"Dead link: '{match}' not found",
                        remediation="Create the missing reference file in references/ or update the link to point to an existing file.",
                        example="references/my-topic.md",
                        spec_ref="agentskills.io Spec §5.2; G5: All links resolve",
                    )

        # Validate Global Invariants UID table
        self._validate_global_invariants_uids(content)

        # Validate AGENTS.md UID table if present
        agents_path = self.skill_path / "AGENTS.md"
        if agents_path.exists():
            agents_content = self._read_file(agents_path)
            self._validate_agents_uids(agents_content)

        # Check for absolute paths in references
        for line_num, line in enumerate(lines_no_code, 1):
            if re.search(r"(/Users/|/home/|[A-Z]:\\)", line) and "references/" in line:
                self._error(
                    "Logic",
                    "SKILL.md",
                    line_num,
                    "Absolute path detected. References MUST be relative.",
                )

        # Orphaned references: files in references/ not linked from SKILL.md or AGENTS.md
        # Skip vendored (symlinked) files - they are managed externally
        if self.refs_dir.exists():
            agents_path = self.skill_path / "AGENTS.md"
            agents_content = (
                self._read_file(agents_path) if agents_path.exists() else ""
            )
            agents_refs = self._extract_ref_links(agents_content)
            for ref_file in self.refs_dir.glob("*.md"):
                if ref_file.is_symlink():
                    continue  # Vendored files are not orphans
                linked_in_skill = ref_file.name in referenced_files
                linked_in_agents = ref_file.name in agents_refs
                if not linked_in_skill and not linked_in_agents:
                    self._error(
                        "Logic",
                        f"references/{ref_file.name}",
                        None,
                        f"Orphaned: not linked from SKILL.md or AGENTS.md",
                    )

        # Phantom references: files listed in AGENTS.md directory map but not found in references/
        agents_path = self.skill_path / "AGENTS.md"
        if agents_path.exists():
            agents_content = self._read_file(agents_path)
            agents_refs = self._extract_ref_links(agents_content)
            for filename in agents_refs:
                ref_path = self.refs_dir / filename
                if not ref_path.exists():
                    self._error(
                        "Logic",
                        "AGENTS.md",
                        None,
                        f"Phantom reference: AGENTS.md lists '{filename}' but file not found in references/",
                    )

        # Cross-references within reference files
        if self.refs_dir.exists():
            for ref_file in self.refs_dir.glob("*.md"):
                ref_content_raw = self._read_file(ref_file)
                try:
                    ref_content = strip_code_blocks(ref_content_raw)
                    ref_content = strip_inline_code(ref_content)
                except re.error:
                    # Fallback: use raw content if regex fails
                    ref_content = ref_content_raw
                rel = f"references/{ref_file.name}"

                for line_num, line in enumerate(ref_content.splitlines(), 1):
                    for match in ref_pattern.findall(line):
                        target = self.skill_path / match
                        if not target.exists():
                            self._error(
                                "Logic",
                                rel,
                                line_num,
                                f"Dead link: '{match}' not found",
                            )

        # FCIS Purity check: references/ should not contain workflow logic
        self._check_fcis_purity()

    def _extract_ref_links(self, content: str) -> set:
        """Extract reference filenames from content (for orphan/phantom detection).

        Returns a set of filenames (not full paths) that are linked via references/ pattern.
        """
        ref_pattern = re.compile(r"references/[\w\-]+\.md")
        try:
            content_no_code = strip_code_blocks(content)
        except re.error:
            content_no_code = content
        filenames = set()
        for match in ref_pattern.findall(content_no_code):
            filenames.add(match.split("/")[-1])
        return filenames

    def _validate_global_invariants_uids(self, content: str):
        """Validate that UIDs claimed in Global Invariants table match actual file UIDs."""
        # Pattern to match table rows with file paths and UIDs
        # Matches: | `references/filename.md` | uid12345 | description |
        table_row_pattern = re.compile(
            r"^\|\s*`?(references/[\w\-]+\.md)`?\s*\|\s*([a-f0-9]{8}|[a-z0-9]+)\s*\|",
            re.MULTILINE,
        )

        for match in table_row_pattern.finditer(content):
            ref_path = match.group(1)
            claimed_uid = match.group(2)
            line_num = content[: match.start()].count("\n") + 1

            full_path = self.skill_path / ref_path

            # Check if claimed UID is valid hex (8 chars, a-f0-9)
            if not re.match(r"^[a-f0-9]{8}$", claimed_uid):
                self._error(
                    "Logic",
                    "SKILL.md",
                    line_num,
                    f"Invalid UID format for '{ref_path}': '{claimed_uid}'. Must be 8-char hex.",
                    remediation="Generate valid UID with: openssl rand -hex 4",
                    example="uid: a3f7c9e2  # NO LEETSPEAK",
                    spec_ref="agentskills.io Spec §3.2",
                )
                continue

            if not full_path.exists():
                # Dead link already reported above, skip UID check
                continue

            # Read the actual file and get its UID
            ref_content = self._read_file(full_path)
            ref_fm, _, _ = parse_frontmatter(ref_content)

            if not ref_fm or "uid" not in ref_fm:
                self._error(
                    "Logic",
                    "SKILL.md",
                    line_num,
                    f"File '{ref_path}' missing uid in frontmatter",
                    remediation="Add uid field to file's YAML frontmatter",
                    example="uid: 1234abcd  # NO LEETSPEAK",
                    spec_ref="agentskills.io Spec §3.2",
                )
                continue

            actual_uid = str(ref_fm.get("uid", ""))
            if actual_uid != claimed_uid:
                self._error(
                    "Logic",
                    "SKILL.md",
                    line_num,
                    f"UID mismatch for '{ref_path}': SKILL.md claims '{claimed_uid}' but file has '{actual_uid}'",
                    remediation="Update SKILL.md table or file frontmatter to match",
                    spec_ref="agentskills.io Spec §3.2; UID Verification Protocol",
                )

    def _validate_agents_uids(self, agents_content: str):
        """Validate that UIDs claimed in AGENTS.md directory map match actual file UIDs."""
        table_row_pattern = re.compile(
            r"^\|\s*`?(references/[\w\-]+\.md)`?\s*\|\s*([a-f0-9]{8}|[a-z0-9]+)\s*\|",
            re.MULTILINE,
        )

        for match in table_row_pattern.finditer(agents_content):
            ref_path = match.group(1)
            claimed_uid = match.group(2)
            line_num = agents_content[: match.start()].count("\n") + 1

            full_path = self.skill_path / ref_path

            if not re.match(r"^[a-f0-9]{8}$", claimed_uid):
                self._error(
                    "Logic",
                    "AGENTS.md",
                    line_num,
                    f"Invalid UID format for '{ref_path}': '{claimed_uid}'. Must be 8-char hex.",
                    remediation="Generate valid UID with: openssl rand -hex 4",
                    example="uid: a3f7c9e2  # NO LEETSPEAK",
                    spec_ref="agentskills.io Spec §3.2",
                )
                continue

            if not full_path.exists():
                continue

            ref_content = self._read_file(full_path)
            ref_fm, _, _ = parse_frontmatter(ref_content)

            if not ref_fm or "uid" not in ref_fm:
                self._error(
                    "Logic",
                    "AGENTS.md",
                    line_num,
                    f"File '{ref_path}' missing uid in frontmatter",
                    remediation="Add uid field to file's YAML frontmatter",
                    example="uid: 1234abcd  # NO LEETSPEAK",
                    spec_ref="agentskills.io Spec §3.2",
                )
                continue

            actual_uid = str(ref_fm.get("uid", ""))
            if actual_uid != claimed_uid:
                self._error(
                    "Logic",
                    "AGENTS.md",
                    line_num,
                    f"UID mismatch for '{ref_path}': AGENTS.md claims '{claimed_uid}' but file has '{actual_uid}'",
                    remediation="Update AGENTS.md table or file frontmatter to match",
                    spec_ref="agentskills.io Spec §3.2; UID Verification Protocol",
                )

    def _check_fcis_purity(self):
        """Check FCIS purity: references/ must not contain workflow logic (thin shell principle).

        FCIS (Functional Core / Imperative Shell) requires that reference files contain only
        domain specifications, not execution logic. This checks for workflow leakage patterns.
        """
        if not self.refs_dir.exists():
            return

        for ref_file in self.refs_dir.glob("*.md"):
            ref_content_raw = self._read_file(ref_file)
            rel = f"references/{ref_file.name}"

            # Strip code blocks to avoid false positives
            try:
                ref_content = strip_code_blocks(ref_content_raw)
            except re.error:
                ref_content = ref_content_raw

            lines = ref_content.splitlines()

            for line_num, line in enumerate(lines, 1):
                # Skip empty lines
                if not line.strip():
                    continue

                # Pattern 1: Conditional branching (IF followed by THEN or →)
                # Check current line for IF and next line for THEN/->
                if re.search(r"\bIF\b", line, re.IGNORECASE):
                    # Look ahead to next 2 lines for THEN or →
                    for offset in range(1, min(3, len(lines) - line_num + 1)):
                        next_line = (
                            lines[line_num + offset - 1]
                            if line_num + offset - 1 < len(lines)
                            else ""
                        )
                        if re.search(r"\bTHEN\b|→", next_line, re.IGNORECASE):
                            self._warn(
                                "Logic",
                                rel,
                                line_num,
                                f"FCIS purity violation: conditional branching detected (IF/THEN pattern). "
                                f"References should specify domain, not control flow.",
                                remediation="Move workflow logic to SKILL.md shell; keep references as pure domain specs.",
                                spec_ref="FCIS Architecture: Thin Shell Principle",
                            )
                            break

                # Pattern 2: Step patterns (Step N:, Step N., N. Step)
                if re.search(r"^\s*Step\s+\d+[:.]|\d+\.\s+\*\*", line, re.IGNORECASE):
                    self._warn(
                        "Logic",
                        rel,
                        line_num,
                        f"FCIS purity violation: numbered step pattern detected. "
                        f"References should not contain execution steps.",
                        remediation="Move execution steps to SKILL.md shell; references are for domain specification only.",
                        spec_ref="FCIS Architecture: Thin Shell Principle",
                    )

                # Pattern 3: Execution mode markers
                if re.search(
                    r"\b(EXECUTE\s+NOW|EXECUTE|PLAN|DEFER)\b", line, re.IGNORECASE
                ):
                    self._warn(
                        "Logic",
                        rel,
                        line_num,
                        f"FCIS purity violation: execution mode marker detected ('{line.strip()}'). "
                        f"References should describe domain, not prescribe execution.",
                        remediation="Remove execution directives from reference files.",
                        spec_ref="FCIS Architecture: Thin Shell Principle",
                    )

    # === Level 4: Content Hygiene ===

    def _level4_hygiene(self):
        """Check austere tone, banned patterns, prompt injection, verbose intros."""
        md_files = [self.skill_md]
        if self.refs_dir.exists():
            md_files.extend(self.refs_dir.glob("*.md"))

        for md_file in md_files:
            content_raw = self._read_file(md_file)
            try:
                content_clean = strip_code_blocks(content_raw)
            except re.error:
                # Fallback: use raw content if regex fails
                content_clean = content_raw
            rel = str(md_file.relative_to(self.skill_path))

            self._check_banned_phrases(content_clean, rel)
            self._check_injection_patterns(content_clean, rel)
            self._check_verbose_intros(content_clean, rel)

        # G4: Safety Gate — role declaration (SKILL.md only)
        skill_content_raw = self._read_file(self.skill_md)
        try:
            skill_content = strip_code_blocks(skill_content_raw)
        except re.error:
            skill_content = skill_content_raw

        if not re.search(r"\bROLE:", skill_content):
            self._warn(
                "Tone",
                "SKILL.md",
                None,
                "Missing ROLE: declaration",
                remediation="Add immediately after the closing '---' of YAML frontmatter (and usually after the # H1 title). ROLE: is a body-level persona anchor required for Safety Gate G4.",
                example="ROLE: You are a world-class agentic-skill architect who writes austere, imperative, production-grade Markdown.",
                spec_ref="agentskills.io Spec §4.2",
            )

    def _check_banned_phrases(self, content: str, rel_path: str):
        for line_num, line in enumerate(content.splitlines(), 1):
            line_lower = line.lower()

            # Skip lines inside FORBIDDEN/example tables (meta-references)
            if any(
                m in line
                for m in [
                    "FORBIDDEN",
                    "NEVER",
                    "Bad:",
                    "FAIL",
                    "No Value",
                    "BANNED",
                    "Anti-Pattern",
                    "Banned phrase",
                    "Banned word",
                    "Verbose intro",
                ]
            ):
                continue

            for phrase, reason in self.BANNED_PHRASES:
                if phrase in line_lower:
                    # Skip if phrase is inside double quotes (example text)
                    if re.search(rf'"[^"]*{re.escape(phrase)}[^"]*"', line_lower):
                        continue
                    self._warn(
                        "Tone",
                        rel_path,
                        line_num,
                        f"Banned phrase '{phrase}' ({reason})",
                    )

    def _check_injection_patterns(self, content: str, rel_path: str):
        for line_num, line in enumerate(content.splitlines(), 1):
            line_lower = line.lower()

            # Skip lines inside FORBIDDEN/example/anti-pattern tables
            # Also skip meta-documentation examples (contrastive exemplars)
            if any(
                m in line
                for m in [
                    "FORBIDDEN",
                    "NEVER",
                    "Safety violation",
                    "Anti-Pattern",
                    "injection",
                    "CORRECT:",
                    "FAIL:",
                    "exemplar",
                    "Example:",
                ]
            ):
                continue

            for pattern, reason in self.INJECTION_PATTERNS:
                if pattern in line_lower:
                    # Skip if pattern is inside backticks or quotes (code/example)
                    if re.search(rf"`[^`]*{re.escape(pattern)}[^`]*`", line_lower):
                        continue
                    if re.search(rf'"[^"]*{re.escape(pattern)}[^"]*"', line_lower):
                        continue
                    self._error(
                        "Tone",
                        rel_path,
                        line_num,
                        f"Safety violation: '{pattern}' ({reason})",
                    )

    def _check_verbose_intros(self, content: str, rel_path: str):
        for line_num, line in enumerate(content.splitlines(), 1):
            # Skip meta-reference lines documenting patterns
            if any(
                m in line
                for m in [
                    "FORBIDDEN",
                    "NEVER",
                    "BANNED",
                    "Anti-Pattern",
                    "Verbose intro",
                    "Banned phrase",
                ]
            ):
                continue
            # Skip lines where the pattern is inside double quotes (example)
            for pattern, description in self.VERBOSE_INTRO_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    if re.search(rf'"[^"]*{pattern}[^"]*"', line, re.IGNORECASE):
                        continue
                    self._warn(
                        "Tone",
                        rel_path,
                        line_num,
                        f"Verbose intro pattern: '{description}'. Use austere reference style.",
                    )

    # === SkillScore (Advisory) ===
    # Scoring heuristics [CONVENTION]: Purpose 20%, Austerity 15%, Discoverability 15%, Correctness 20%, Determinism 20%, Safety 10%

    def _calculate_score(self) -> SkillScoreResult:
        """Calculate SkillScore using 6-dimension rubric (0-100). Advisory only."""
        content = self._read_file(self.skill_md)
        fm, body, _ = parse_frontmatter(content)
        try:
            content_no_code = strip_code_blocks(content)
        except re.error:
            # Fallback: use raw content if regex fails
            content_no_code = content

        score = SkillScoreResult()

        # Purpose (20%): purpose statement, task concreteness
        score.purpose = self._score_purpose(fm, content_no_code)

        # Austerity (15%): token efficiency, zero weak modals
        score.austerity = self._score_austerity(content_no_code)

        # Discoverability (15%): Consumer Test + Reference SEO
        score.consumer_test = self._score_consumer_test(fm)
        score.reference_seo = self._score_reference_seo()
        score.discoverability = score.consumer_test + score.reference_seo

        # Correctness (20%): UID verification and link validity
        score.correctness = self._score_correctness()

        # Determinism (20%): routing logic, matrix completeness
        score.determinism = self._score_determinism(content_no_code)

        # Safety (10%): FORBIDDEN patterns absent
        score.safety = self._score_safety(content_no_code)

        # Total = weighted sum of all dimensions (weights sum to 100%)
        # Purpose 20%, Austerity 15%, Discoverability 15%, Correctness 20%, Determinism 20%, Safety 10%
        # Normalize sub-scores to 0-100 before weighting so ≥90 is achievable
        score.total = round(
            score.purpose * 0.20
            + score.austerity * 0.15
            + (score.discoverability / 15 * 100) * 0.15
            + (score.correctness / 20 * 100) * 0.20
            + score.determinism * 0.20
            + (score.safety / 10 * 100) * 0.10,
            1,
        )

        # Purpose Floor Gate: if purpose = 0, cap total at 79
        if score.purpose == 0:
            score.total = min(score.total, 79.0)

        return score

    def _score_consumer_test(self, fm: Optional[dict]) -> int:
        """Score Consumer Test sub-dimension (0-11). Description must be outcome-first."""
        if not fm:
            return 0

        pts = 0
        desc = str(fm.get("description", ""))

        # Description exists and has substance (4 pts)
        if len(desc) >= self.DESC_MIN_CHARS:
            pts += 4
        elif len(desc) > 50:
            pts += 2

        # Description within optimal range (2 pts)
        if 150 <= len(desc) <= self.DESC_TARGET_MAX:
            pts += 2

        # Domain-specific nouns (3 pts)
        generic_terms = {"code", "help", "tool", "stuff", "things", "work"}
        words = set(re.findall(r"\b[a-z]{3,}\b", desc.lower()))
        domain_words = words - generic_terms
        if len(domain_words) >= 8:
            pts += 3
        elif len(domain_words) >= 5:
            pts += 2
        elif len(domain_words) >= 3:
            pts += 1

        # Name matches directory (2 pts)
        if fm.get("name") == self.skill_path.name:
            pts += 2

        return min(11, pts)

    def _score_reference_seo(self) -> int:
        """Score Reference SEO sub-dimension (0-4). Semantic optimization of references/."""
        if not self.refs_dir.exists():
            return 4  # No references = no SEO issues

        pts = 4  # Start at 4, deduct for issues

        ref_files = list(self.refs_dir.glob("*.md"))

        for ref_file in ref_files:
            content = self._read_file(ref_file)
            fm, _, _ = parse_frontmatter(content)

            # Missing quadrant frontmatter (-1 per file, max -2)
            if not fm or "quadrant" not in fm:
                pts -= 1

            # Temporal/versioned names (-2)
            if re.match(r"^(v\d+|old|legacy|202\d)-", ref_file.stem):
                pts -= 2

            # Non-kebab-case (-1)
            if not re.match(r"^[a-z0-9-]+$", ref_file.stem):
                pts -= 1

        return max(0, pts)

    def _score_correctness(self) -> int:
        """Score Correctness dimension (0-20). UID verification and link validity."""
        pts = 20  # Start at 20, deduct for issues

        # Deduct for logic errors (dead links)
        error_count = sum(
            1 for d in self.diagnostics if d.level == "Logic" and d.severity == "error"
        )
        pts -= error_count * 5

        # Deduct for schema errors (missing UID, invalid frontmatter)
        schema_errors = sum(
            1 for d in self.diagnostics if d.level == "Schema" and d.severity == "error"
        )
        pts -= schema_errors * 3

        # Check for missing UIDs in references (warning level)
        if self.refs_dir.exists():
            for ref_file in self.refs_dir.glob("*.md"):
                content = self._read_file(ref_file)
                fm, _, _ = parse_frontmatter(content)
                if not fm or "uid" not in fm:
                    pts -= 1  # Missing UID costs 1 point

        return max(0, pts)

    def _score_safety(self, content: str) -> int:
        """Score Safety dimension (0-10). FORBIDDEN patterns absent."""
        pts = 10  # Start at 10, deduct for safety violations

        # Deduct for injection patterns (critical)
        injection_count = sum(
            1 for d in self.diagnostics if "Safety violation" in d.message
        )
        pts -= injection_count * 5

        # Deduct for role declaration missing
        if not re.search(r"\bROLE:", content):
            pts -= 2

        return max(0, pts)

    def _score_purpose(self, fm: Optional[dict], content: str) -> int:
        """Score based on purpose statement, task concreteness, and HOW-TO backing."""
        pts = 0

        desc = str(fm.get("description", "")) if fm else ""

        # Purpose statement: check for VERB + ARTIFACT + DOMAIN pattern
        # Look for concrete action verbs (not abstract ones)
        concrete_verbs = re.compile(
            r"\b(create|build|implement|design|validate|generate|write|fix|deploy|configure|"
            r"structure|manage|enforce|diagnose|transform|convert|migrate|refactor|test|review)\b",
            re.IGNORECASE,
        )
        abstract_verbs = re.compile(
            r"\b(help|assist|provide|support|improve|enhance|facilitate|enable)\b",
            re.IGNORECASE,
        )

        # Check description for concrete verbs (purpose statement proxy)
        concrete_matches = concrete_verbs.findall(desc)
        abstract_matches = abstract_verbs.findall(desc)

        if concrete_matches and len(concrete_matches) > len(abstract_matches):
            pts += 35
        elif concrete_matches:
            pts += 15  # Has concrete verbs but diluted by abstract ones

        # Purpose Test: does the description answer "What specific task does this enable?"
        # Heuristic: description contains specific artifact nouns (not generic)
        generic_outputs = {
            "code",
            "content",
            "output",
            "results",
            "data",
            "stuff",
            "things",
        }
        words = set(re.findall(r"\b[a-z]{3,}\b", desc.lower()))
        specific_words = words - generic_outputs
        # Check for artifact-like nouns (domain-specific terms)
        if len(specific_words) >= 5:
            pts += 35
        elif len(specific_words) >= 3:
            pts += 20
        elif len(specific_words) >= 1:
            pts += 10

        # HOW-TO Backing Test: does the skill have a plausible consuming command?
        # Heuristic: check if description mentions trigger patterns or task-like phrases
        trigger_patterns = re.compile(
            r"(triggers?\s+on|triggers?:|create|fix|validate|build|generate|review|implement)",
            re.IGNORECASE,
        )
        if trigger_patterns.search(desc):
            pts += 30
        elif len(desc) >= 100:
            # Longer descriptions with substance get partial credit
            pts += 15

        return min(100, pts)

    def _score_austerity(self, content: str) -> int:
        pts = 100  # Start high, deduct for violations

        lines = content.splitlines()
        total_lines = len(lines)
        if total_lines == 0:
            return 0

        # Deduct for weak modals
        weak_modals = re.findall(
            r"\b(should|could|might|may|consider|recommend)\b", content, re.IGNORECASE
        )
        pts -= min(30, len(weak_modals) * 3)

        # Deduct for banned phrases
        for phrase, _ in self.BANNED_PHRASES:
            count = content.lower().count(phrase)
            pts -= min(15, count * 5)

        # Deduct for large file size (attention degradation) [CONVENTION]
        if total_lines > 500:
            pts -= 20
        elif total_lines > 400:
            pts -= 10

        # Bonus for table-heavy content (dense, structured)
        table_lines = sum(1 for l in lines if l.strip().startswith("|"))
        table_ratio = table_lines / total_lines if total_lines else 0
        if table_ratio > 0.15:
            pts += 10

        return max(0, min(100, pts))

    def _score_integrity(self) -> int:
        """Score based on link validity and orphan detection."""
        error_count = sum(
            1 for d in self.diagnostics if d.level == "Logic" and d.severity == "error"
        )
        warn_count = sum(
            1
            for d in self.diagnostics
            if d.level == "Logic" and d.severity == "warning"
        )

        if error_count == 0 and warn_count == 0:
            return 100
        elif error_count == 0:
            return max(70, 100 - warn_count * 10)
        else:
            return max(0, 100 - error_count * 25 - warn_count * 5)

    def _score_determinism(self, content: str) -> int:
        pts = 0

        # JSON Schema routing_schema present (preferred)
        # Detects <routing_schema> blocks with enum-constrained paths
        routing_schema_match = re.search(
            r'<routing_schema>\s*\{[\s\S]*?"enum"\s*:\s*\[[^\]]+\][\s\S]*?\}\s*</routing_schema>',
            content,
        )
        if routing_schema_match:
            pts += (
                50  # JSON Schema routing is deterministic (41% hallucination reduction)
            )
            # Count enum values for bonus
            enum_matches = re.findall(
                r'"enum"\s*:\s*\[([^\]]+)\]', routing_schema_match.group(0)
            )
            total_enum_values = sum(
                len(re.findall(r'"[^"]+"', e)) for e in enum_matches
            )
            if total_enum_values >= 4:
                pts += 10  # Comprehensive enum coverage

        # Markdown table present (routing matrix) - co-equal with JSON Schema under FCIS
        # FCIS accepts either: routing_schema XML OR markdown routing table
        table_lines = [
            l
            for l in content.splitlines()
            if l.strip().startswith("|") and "|" in l[1:]
        ]
        if len(table_lines) >= 4:  # Header + separator + 2+ rows
            if routing_schema_match:
                pts += 15  # Table as supplement to JSON Schema
            else:
                pts += 40  # Markdown routing table as primary routing mechanism
        elif len(table_lines) >= 2:
            pts += 15

        # Imperative keywords
        imperatives = re.findall(
            r"\b(MUST|NEVER|REQUIRED|FORBIDDEN|CRITICAL|STOP)\b", content
        )
        if len(imperatives) >= 10:
            pts += 20
        elif len(imperatives) >= 5:
            pts += 15
        elif len(imperatives) >= 2:
            pts += 5

        # Execution logic section
        if re.search(r"#{2,3}\s+.*(?:Execution Logic|Execution Protocol)", content):
            pts += 10

        # Numbered steps in execution logic
        steps = re.findall(r"^\s*\d+\.\s+\*\*", content, re.MULTILINE)
        if len(steps) >= 3:
            pts += 5

        return min(100, pts)


# --- Output Formatting ---


def format_diagnostics(result: ValidationResult) -> str:
    """Format validation result as compiler-style output with VDP."""
    lines = []
    status = "PASS" if result.passed else "FAIL"
    lines.append(f"{status}: {result.skill_path}")

    if not result.diagnostics:
        lines.append("  All checks passed.")
    else:
        for d in result.diagnostics:
            sev = "ERROR" if d.severity == "error" else "WARN "
            line_str = f"Line {d.line}: " if d.line else ""
            lines.append(f"  [{d.level:<9}] {sev} {d.file}: {line_str}{d.message}")

            # VDP: Rich diagnostic info
            if d.remediation:
                lines.append(f"    FIX: {d.remediation}")
            if d.example:
                lines.append(f"    EXAMPLE: {d.example}")
            if d.spec_ref:
                lines.append(f"    SPEC: {d.spec_ref}")

    errors = sum(1 for d in result.diagnostics if d.severity == "error")
    warnings = sum(1 for d in result.diagnostics if d.severity == "warning")
    lines.append(f"  {errors} error(s), {warnings} warning(s)")

    if result.score:
        s = result.score
        lines.append("")
        lines.append(f"  SkillScore: {s.total}/100")
        lines.append(f"    Purpose         (20%): {s.purpose}")
        lines.append(f"    Austerity       (15%): {s.austerity}")
        lines.append(f"    Discoverability (15%): {s.discoverability}")
        lines.append(f"      └─ Consumer Test: {getattr(s, 'consumer_test', 0)}/11")
        lines.append(f"      └─ Reference SEO: {getattr(s, 'reference_seo', 0)}/4")
        lines.append(f"    Correctness     (20%): {s.correctness}")
        lines.append(f"    Determinism     (20%): {s.determinism}")
        lines.append(f"    Safety          (10%): {s.safety}")
        if s.purpose == 0:
            lines.append(f"    ⚠ Purpose Floor Gate: score capped at 79")

    return "\n".join(lines) + "\n"


def format_json(result: ValidationResult) -> str:
    """Format validation result as JSON with VDP."""
    data = {
        "skill": result.skill_path,
        "passed": result.passed,
        "gates_total": 9,
        "diagnostics": [
            {
                "level": d.level,
                "severity": d.severity,
                "file": d.file,
                "line": d.line,
                "message": d.message,
                "remediation": d.remediation,
                "example": d.example,
                "spec_ref": d.spec_ref,
            }
            for d in result.diagnostics
        ],
    }
    if result.score:
        data["score"] = asdict(result.score)
    return json.dumps(data, indent=2)


# --- CLI ---


def run_self_test():
    """Run validator on its own SKILL.md stub for self-validation."""
    import tempfile
    import os

    # Create a minimal skill structure for self-testing
    with tempfile.TemporaryDirectory() as tmpdir:
        skill_dir = Path(tmpdir) / "howto-skill-validate"
        skill_dir.mkdir()
        refs_dir = skill_dir / "references"
        refs_dir.mkdir()

        # Create minimal SKILL.md
        skill_md = skill_dir / "SKILL.md"
        skill_md.write_text("""---
name: howto-skill-validate
description: Static analysis linter for agentic skills. Validates SKILL.md and references/ against Agentic Quality Standard.
license: MIT
compatibility: claude-code, opencode
metadata:
  uid: e5f6a7b8
  version: 2.1.0
---

# Skill Validator

Validates skill directories against the Agentic Quality Standard.

## Execution Logic

1. Load skill directory
2. Run validation pyramid (L1-L4)
3. Output compiler-style diagnostics

## References

- references/validation-pyramid.md
""")

        # Create minimal reference file
        ref_file = refs_dir / "validation-pyramid.md"
        ref_file.write_text("""---
quadrant: reference
uid: a1b2c3d4
---

# Validation Pyramid

Four-level validation with fail-fast behavior.

## Reference Justification

- Semantic scent: Core reference for validation levels
- Trade-off accepted: Short reference (content present)
- Alternative considered: Inline documentation (rejected for modularity)

## Level 1: Structural Integrity

Directory layout, file existence, size limits.

## Level 2: Schema Compliance

YAML frontmatter, field validation.

## Level 3: Logic Integrity

Dead link detection in decision matrix.

## Level 4: Content Hygiene

Austere mode, banned patterns, prompt injection detection.
""")

        # Run validation
        print("Running self-validation test...")
        validator = SkillValidator(skill_dir)
        result = validator.validate()
        print(format_diagnostics(result))
        return result.passed


def main():
    parser = argparse.ArgumentParser(
        description="Skill Validator — Static Analysis for Agentic Skills",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Validation Pyramid (fail-fast):
  Level 1: Structural Integrity — directory layout, file existence, size limits
  Level 2: Schema Compliance — YAML frontmatter, field validation
  Level 3: Logic Integrity — dead link detection in decision matrix
  Level 4: Content Hygiene — austere mode, banned patterns, prompt injection

Boolean Gates (9 total):
  G1: SKILL.md exists
  G2: references/ exists (if orchestration)
  G3: Decision matrix present
  G4: Only .md files in references/
  G5: All links resolve
  G6: Valid YAML frontmatter
  G7: Reference files have content (non-empty with frontmatter)
  G8: quadrant valid in references/
  G9: Spec Compliance (name, description, directory match)

Examples:
  %(prog)s .claude/skills/my-skill
  %(prog)s .claude/skills/ --scan
  %(prog)s .claude/skills/my-skill --text
  %(prog)s --self-test
        """,
    )
    parser.add_argument("skill_path", nargs="?", help="Path to skill directory")
    parser.add_argument(
        "--scan", action="store_true", help="Scan all skills in directory"
    )
    parser.add_argument(
        "--text",
        action="store_true",
        help="Output as human-readable text (default: JSON)",
    )
    parser.add_argument(
        "--self-test", action="store_true", help="Run self-validation test"
    )

    args = parser.parse_args()

    # Handle self-test mode (no path required)
    if args.self_test:
        passed = run_self_test()
        sys.exit(0 if passed else 1)

    if not args.skill_path:
        parser.error("skill_path is required unless --self-test is specified")

    path = Path(args.skill_path)

    # Fallback: if user specified SKILL.md, use parent directory
    if path.is_file() and path.name == "SKILL.md":
        path = path.parent

    if args.scan:
        skill_dirs = sorted(set(f.parent for f in path.rglob("SKILL.md")))

        if not skill_dirs:
            print(f"No skills found in {path}")
            sys.exit(1)

        all_passed = True
        all_results = []

        for skill_dir in skill_dirs:
            result = SkillValidator(skill_dir).validate()
            all_results.append(result)
            if not result.passed:
                all_passed = False

        if args.text:
            for result in all_results:
                print(format_diagnostics(result))

            # Summary
            total = len(all_results)
            passed = sum(1 for r in all_results if r.passed)
            scores = [r.score.total for r in all_results if r.score]
            avg = sum(scores) / len(scores) if scores else 0

            print(f"{'=' * 60}")
            print(f"Scan: {passed}/{total} passed | Avg SkillScore: {avg:.1f}/100")
            print(f"{'=' * 60}")
        else:
            print(
                json.dumps([json.loads(format_json(r)) for r in all_results], indent=2)
            )

        sys.exit(0 if all_passed else 1)

    else:
        result = SkillValidator(path).validate()

        if args.text:
            print(format_diagnostics(result))
        else:
            print(format_json(result))

        sys.exit(0 if result.passed else 1)


if __name__ == "__main__":
    main()
