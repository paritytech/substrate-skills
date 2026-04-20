#!/usr/bin/env python3
"""
Generate cryptographically secure 8-character hex UIDs for skill reference files.

Usage:
    generate_uid.py                    # Generate single UID
    generate_uid.py --count N          # Generate N UIDs
    generate_uid.py --update <file>    # Update UID in file frontmatter
    generate_uid.py --batch <pattern>  # Update all matching files

Examples:
    python3 generate_uid.py
    python3 generate_uid.py --count 5
    python3 generate_uid.py --update references/my-file.md
    python3 generate_uid.py --batch ".claude/vendor/kernel/*.md"
"""

import argparse
import secrets
import sys
from pathlib import Path
import re


def generate_uid() -> str:
    """
    Generate 8-character cryptographically secure hexadecimal UID.

    Uses secrets module for cryptographic randomness (os.urandom-based).
    8 chars = 4 bytes = 32 bits of entropy = ~4 billion possible values.
    """
    return secrets.token_hex(4)


def generate_uids(count: int) -> list[str]:
    """Generate multiple UIDs."""
    return [generate_uid() for _ in range(count)]


def extract_current_uid(content: str) -> str | None:
    """Extract current UID from YAML frontmatter."""
    match = re.search(r'^uid:\s*(\w+)', content, re.MULTILINE)
    return match.group(1) if match else None


def update_file_uid(
    file_path: Path, new_uid: str | None = None
) -> tuple[bool, str, str | None]:
    """
    Update UID in a file's YAML frontmatter.

    Returns: (success, message, old_uid)
    """
    if not file_path.exists():
        return False, f"File not found: {file_path}", None

    content = file_path.read_text()
    old_uid = extract_current_uid(content)

    if not new_uid:
        new_uid = generate_uid()

    uid_pattern = r"^(uid:\s*)(\w+)"

    if not re.search(uid_pattern, content, re.MULTILINE):
        if content.startswith("---"):
            content = content.replace("---", f"---\nuid: {new_uid}", 1)
            file_path.write_text(content)
            return True, f"Added UID {new_uid} to {file_path}", None
        else:
            content = f"---\nuid: {new_uid}\n---\n\n{content}"
            file_path.write_text(content)
            return True, f"Added frontmatter with UID {new_uid} to {file_path}", None

    new_content = re.sub(
        uid_pattern, f"\\g<1>{new_uid}", content, flags=re.MULTILINE
    )

    if new_content == content:
        return False, f"No UID field found to update in {file_path}", old_uid

    file_path.write_text(new_content)
    return True, f"Updated {file_path}: {old_uid or 'none'} → {new_uid}", old_uid


def is_leet_speak(uid: str) -> bool:
    """Check if UID uses leet speak patterns (predictable)."""
    leet_patterns = [
        "v3nd0r",
        "v3nd",
        "sk1ll",
        "sc0r3",
        "rul3",
        "g4t3",
        "l1f3",
        "l1f",
        "wr1t1ng",
        "wr1t",
    ]
    uid_lower = uid.lower()
    return any(pattern in uid_lower for pattern in leet_patterns)


def batch_update(pattern: str, dry_run: bool = False, fix_leet: bool = False) -> None:
    """
    Batch update UIDs in files matching pattern.

    Args:
        pattern: Glob pattern to match files
        dry_run: Show what would be changed without making changes
        fix_leet: Only update files with leet-speak UIDs
    """
    files = list(Path(".").glob(pattern))

    if not files:
        print(f"No files matched pattern: {pattern}")
        return

    updated = 0
    skipped = 0

    for file_path in files:
        content = file_path.read_text()
        old_uid = extract_current_uid(content)

        if not old_uid:
            print(f"SKIP: {file_path} - no UID field")
            skipped += 1
            continue

        if fix_leet and not is_leet_speak(old_uid):
            print(f"SKIP: {file_path} - UID {old_uid} is not leet-speak")
            skipped += 1
            continue

        if dry_run:
            print(f"DRY-RUN: {file_path} - would update {old_uid} → [new random UID]")
            updated += 1
            continue

        success, message, _ = update_file_uid(file_path)
        if success:
            print(message)
            updated += 1
        else:
            print(f"ERROR: {message}")

    print(f"\nSummary: {updated} updated, {skipped} skipped")


def main():
    parser = argparse.ArgumentParser(
        description="Generate cryptographically secure 8-character hex UIDs for skills"
    )
    parser.add_argument(
        "--count",
        "-n",
        type=int,
        default=1,
        help="Number of UIDs to generate (default: 1)",
    )
    parser.add_argument("--update", "-u", type=str, help="Update UID in specific file")
    parser.add_argument(
        "--batch", "-b", type=str, help="Batch update files matching glob pattern"
    )
    parser.add_argument(
        "--dry-run",
        "-d",
        action="store_true",
        help="Show changes without applying (for batch mode)",
    )
    parser.add_argument(
        "--fix-leet",
        "-l",
        action="store_true",
        help="Only update files with leet-speak UIDs (e.g., v3nd0r...)",
    )
    parser.add_argument(
        "--uid",
        "-i",
        type=str,
        help="Use specific UID value instead of generating (with --update)",
    )

    args = parser.parse_args()

    # Validate UID if provided
    if args.uid:
        if not re.match(r"^[a-f0-9]{8}$", args.uid.lower()):
            print(f"ERROR: Invalid UID format. Must be 8-character hex: {args.uid}")
            sys.exit(1)
        if is_leet_speak(args.uid):
            print(f"WARNING: Provided UID appears to be leet-speak: {args.uid}")

    if args.batch:
        batch_update(args.batch, args.dry_run, args.fix_leet)
    elif args.update:
        success, message, old = update_file_uid(Path(args.update), args.uid)
        print(message)
        sys.exit(0 if success else 1)
    else:
        # Generate and print UIDs
        uids = generate_uids(args.count)
        for uid in uids:
            print(uid)

        # Warn if any generated UID looks like leet-speak (extremely unlikely)
        for uid in uids:
            if is_leet_speak(uid):
                print(
                    f"\nWARNING: Generated UID {uid} resembles leet-speak. "
                    f"This is extremely rare coincidence.",
                    file=sys.stderr,
                )


if __name__ == "__main__":
    main()
