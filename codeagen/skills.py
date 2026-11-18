from pathlib import Path

import yaml

SKILL_DIRS = [
    Path.cwd() / ".agents" / "skills",
    Path.home() / ".agents" / "skills",
]


def find_skills():
    skills = {}
    for skill_dir in SKILL_DIRS:
        for path in sorted(skill_dir.glob("*/SKILL.md")):
            parts = path.read_text().split("---", 2)
            if len(parts) != 3:
                continue
            meta = yaml.safe_load(parts[1])
            if not isinstance(meta, dict):
                continue
            name = meta.get("name")
            description = meta.get("description")
            if not name or not description:
                continue
            skills[name] = {
                "description": " ".join(description.split()),
                "path": path,
            }
    return skills


SKILLS = find_skills()


def skills_prompt():
    lines = []
    for name, s in SKILLS.items():
        lines.append(f"- {name}: {s['description']}")
    return "\n".join(lines)


def read_skill(name: str) -> str:
    if name not in SKILLS:
        return f"No skill named '{name}'."

    return SKILLS[name]["path"].read_text()
