from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml


@pytest.fixture
def corpus(tmp_path):
    root = tmp_path / "vault"
    (root / "skills").mkdir(parents=True)
    (root / "supervisor_skills").mkdir()
    (root / "skills/REGISTRY.md").write_text("# Methods\n", encoding="utf-8")
    (root / "supervisor_skills/DOMAIN.md").write_text("# Planning\n", encoding="utf-8")

    def add(name="first", domain="coding", role="worker", related=(), limits=None):
        if role == "worker":
            directory = root / "skills" / domain / name
            directory.mkdir(parents=True, exist_ok=True)
            (directory.parent / "DOMAIN.md").write_text("# Domain\n", encoding="utf-8")
            identifier = f"{domain}.{name}"
        else:
            directory = root / "supervisor_skills" / name
            directory.mkdir(parents=True, exist_ok=True)
            identifier = f"supervisor.{name}"
        metadata = {"id": identifier, "name": name,
                    "domain": domain if role == "worker" else "supervisor",
                    "description": f"Method for {name} work",
                    "related": [{"skill": item, "description": "Related method"} for item in related]}
        if limits is not None:
            metadata["runtime"] = {"tool_limits": limits}
        document = directory / f"{name}.md"
        document.write_text("---\n" + yaml.safe_dump(metadata) + "---\n\n# Method\nUse a careful procedure.\n", encoding="utf-8")
        return document

    add()
    add("coding", role="supervisor")
    return SimpleNamespace(root=root, add=add)
