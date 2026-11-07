from pathlib import Path

from skills import check_vault as diagnostics
from skills.registry import Skill


def make_skill(tmp_path, text="Instructions", **kwargs):
    path = tmp_path / "vault" / "math" / "test.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return Skill("test", kwargs.get("description", "A test skill"), path,
                 kwargs.get("tools", {"verify"}))


def test_real_vault_is_valid():
    report = diagnostics.check_vault()
    assert report["ok"], report["issues"]
    assert report["checked"] > 10


def test_missing_and_empty_files_are_diagnosed_without_writes(tmp_path):
    skill = make_skill(tmp_path, "  ")
    assert diagnostics.check_vault({"test": skill}, root=tmp_path)["issues"][0]["code"] == "empty_prompt"
    skill.path.unlink()
    result = diagnostics.check_vault({"test": skill}, root=tmp_path)
    assert result["issues"][0]["code"] == "missing_prompt"
    assert not skill.path.exists()


def test_invalid_metadata_produces_independent_diagnostics(tmp_path):
    skill = make_skill(tmp_path, description="", tools={"bad tool"})
    codes = {r["code"] for r in diagnostics.check_vault({"different": skill}, root=tmp_path)["issues"]}
    assert codes == {"name_mismatch", "empty_description", "invalid_tool"}


def test_outside_files_are_never_read(tmp_path):
    skill = Skill("test", "Description", tmp_path / "secret.txt", set())
    result = diagnostics.check_vault({"test": skill}, root=tmp_path)
    assert [r["code"] for r in result["issues"]] == ["outside_vault"]


def test_invalid_encoding_has_actionable_code(tmp_path):
    skill = make_skill(tmp_path)
    skill.path.write_bytes(bytes([255, 254, 255]))
    assert diagnostics.check_vault({"test": skill}, root=tmp_path)["issues"][0]["code"] == "unreadable_prompt"


def test_cli_exit_code_and_json_output(monkeypatch, capsys):
    monkeypatch.setattr(diagnostics, "check_vault", lambda: {"ok": False, "checked": 1, "issues": []})
    assert diagnostics.main(["--json"]) == 1
    import json
    assert json.loads(capsys.readouterr().out)["ok"] is False


def test_empty_registry_is_valid(tmp_path):
    assert diagnostics.check_vault({}, root=tmp_path) == {"ok": True, "checked": 0, "issues": []}


def test_non_string_tool_names_are_diagnosed_without_crashing(tmp_path):
    skill = make_skill(tmp_path, tools={"verify", 7, None})
    report = diagnostics.check_vault({"test": skill}, root=tmp_path)
    assert not report["ok"]
    assert len(report["issues"]) == 2
    assert all(issue["code"] == "invalid_tool" for issue in report["issues"])
