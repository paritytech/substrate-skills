#!/usr/bin/env python3
"""
Skill Packager — Creates a distributable .skill file (zip) of a skill folder.

Usage:
    package_skill.py <path/to/skill-folder> [output-directory]

Examples:
    package_skill.py .claude/skills/my-skill
    package_skill.py .claude/skills/my-skill ./dist
"""

import os
import sys
import zipfile
from pathlib import Path

# validate_skill.py is in the same directory
script_dir = Path(__file__).parent.resolve()
sys.path.insert(0, str(script_dir))
from validate_skill import SkillValidator, format_diagnostics


def package_skill(
    skill_path: str | Path, output_dir: str | Path | None = None
) -> Path | None:
    """Package a skill folder into a .skill file (zip format)."""
    skill_path = Path(skill_path).resolve()

    if not skill_path.exists() or not skill_path.is_dir():
        print(f"Error: Skill directory not found: {skill_path}")
        return None

    if not (skill_path / "SKILL.md").exists():
        print(f"Error: SKILL.md not found in {skill_path}")
        return None

    # Validate before packaging
    print("Validating skill...")
    result = SkillValidator(skill_path).validate()
    print(format_diagnostics(result))

    if not result.passed:
        print("Fix validation errors before packaging.")
        return None

    skill_name = skill_path.name
    out = Path(output_dir).resolve() if output_dir else Path.cwd()
    out.mkdir(parents=True, exist_ok=True)
    skill_file = out / f"{skill_name}.skill"

    try:
        with zipfile.ZipFile(skill_file, "w", zipfile.ZIP_DEFLATED) as zipf:
            for file_path in skill_path.rglob("*"):
                if file_path.is_file():
                    arcname = file_path.relative_to(skill_path.parent)
                    zipf.write(file_path, arcname)
                    print(f"  Added: {arcname}")

        print(f"\nPackaged: {skill_file}")
        return skill_file

    except Exception as e:
        print(f"Error creating .skill file: {e}")
        return None


def main():
    if len(sys.argv) < 2:
        print("Usage: package_skill.py <path/to/skill-folder> [output-directory]")
        sys.exit(1)

    skill_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None

    result = package_skill(skill_path, output_dir)
    sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
