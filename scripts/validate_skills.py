#!/usr/bin/env python3
"""Validate every skill: frontmatter, name == folder, description size, size limits, referenced files exist."""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent / "skills"
errors: list[str] = []

for skill_dir in sorted(p for p in ROOT.iterdir() if p.is_dir()):
    md = skill_dir / "SKILL.md"
    if not md.exists():
        errors.append(f"{skill_dir.name}: missing SKILL.md")
        continue
    text = md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        errors.append(f"{skill_dir.name}: missing frontmatter")
        continue
    fm = dict(
        line.split(":", 1) for line in m.group(1).splitlines() if ":" in line and not line.startswith(" ")
    )
    name = fm.get("name", "").strip()
    desc = fm.get("description", "").strip()
    if name != skill_dir.name:
        errors.append(f"{skill_dir.name}: name '{name}' != folder")
    if not (40 <= len(desc) <= 1024):
        errors.append(f"{skill_dir.name}: description length {len(desc)} not in 40..1024")
    if len(text.splitlines()) > 500:
        errors.append(f"{skill_dir.name}: SKILL.md over 500 lines")
    for ref in re.findall(r"`(references/[\w./-]+)`", text):
        if not (skill_dir / ref).exists():
            errors.append(f"{skill_dir.name}: referenced file missing: {ref}")

count = len(list(ROOT.iterdir()))
if errors:
    print("\n".join(f"FAIL {e}" for e in errors))
    sys.exit(1)
print(f"OK - {count} skills valid")
