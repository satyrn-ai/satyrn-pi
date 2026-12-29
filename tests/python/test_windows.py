"""Finding and starting Pi on Windows. Plain files and argv: no process is started."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from satyrn_pi import cli, windows


def install(node_modules: Path, declared: object) -> Path:
    """An npm install of Pi, with its manifest and its entry script."""
    package = node_modules / "@earendil-works" / "pi-coding-agent"
    (package / "dist").mkdir(parents=True)
    (package / "dist" / "cli.js").write_text("", encoding="utf-8")
    manifest = {"version": "1.5.2", "bin": declared}
    (package / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    return package / "dist" / "cli.js"


@pytest.mark.parametrize("declared", [{"pi": "dist/cli.js"}, "dist/cli.js"])
def test_a_project_shim_leads_to_the_entry_script(tmp_path: Path, declared: object) -> None:
    entry = install(tmp_path / "node_modules", declared)
    shim = tmp_path / "node_modules" / ".bin" / "pi"
    assert windows.shim_target(shim, cli.PEER_PACKAGE, "pi") == entry.resolve()


def test_a_global_shim_leads_to_the_entry_script(tmp_path: Path) -> None:
    entry = install(tmp_path / "node_modules", {"pi": "dist/cli.js"})
    shim = tmp_path / "pi.CMD"
    assert windows.shim_target(shim, cli.PEER_PACKAGE, "pi") == entry.resolve()


def test_the_entry_script_gives_pis_version_not_the_projects(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(json.dumps({"version": "0.1.0"}), encoding="utf-8")
    install(tmp_path / "node_modules", {"pi": "dist/cli.js"})
    shim = tmp_path / "node_modules" / ".bin" / "pi"
    assert cli.version_beside(windows.shim_target(shim, cli.PEER_PACKAGE, "pi")) == "1.5.2"


@pytest.mark.parametrize("declared", [None, {}, {"other": "dist/cli.js"}, "dist/missing.js"])
def test_a_shim_with_no_known_target_is_left_alone(tmp_path: Path, declared: object) -> None:
    install(tmp_path / "node_modules", declared)
    shim = tmp_path / "pi.CMD"
    assert windows.shim_target(shim, cli.PEER_PACKAGE, "pi") == shim


def test_a_shim_beside_a_broken_manifest_is_left_alone(tmp_path: Path) -> None:
    install(tmp_path / "node_modules", {"pi": "dist/cli.js"})
    manifest = tmp_path / "node_modules" / "@earendil-works" / "pi-coding-agent" / "package.json"
    manifest.write_text("{not json", encoding="utf-8")
    shim = tmp_path / "pi.CMD"
    assert windows.shim_target(shim, cli.PEER_PACKAGE, "pi") == shim


def test_a_script_starts_through_node_with_its_prompt_whole() -> None:
    prompt = 'First line.\nSecond line, 100% "quoted" & more.'
    assert windows.launch_argv(["C:/pi/cli.js", "--", prompt]) == [
        "node", "C:/pi/cli.js", "--", prompt,
    ]


def test_a_program_starts_as_itself() -> None:
    assert windows.launch_argv(["uv", "run", "cli.js"]) == ["uv", "run", "cli.js"]
