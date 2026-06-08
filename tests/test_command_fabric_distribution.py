import json

from typer.testing import CliRunner

from src.cli.app_setup import build_app
from src.command_fabric.catalog import build_command_catalog
from src.command_fabric.distribution import (
    marketplace_manifest,
    materialize_marketplace_metadata,
)


def test_marketplace_manifest_covers_global_distribution_targets() -> None:
    payload = marketplace_manifest(build_command_catalog())

    assert payload["schema"] == "mekong.command_fabric.marketplace.v1"
    assert payload["command_count"] == 91
    hosts = {target["host"] for target in payload["targets"]}
    assert hosts == {
        "vscode",
        "cursor",
        "windsurf",
        "theia",
        "jetbrains",
        "visual-studio",
        "eclipse",
        "nova",
        "lapce",
        "kakoune",
        "micro",
        "vim",
        "neovim",
        "helix",
        "zed",
        "emacs",
        "sublime",
        "claude-code",
        "gemini-cli",
        "opencode",
        "codex",
        "aider",
        "continue-dev",
        "copilot-cli",
        "cursor-agent",
        "amp",
        "goose",
        "crush",
        "shell",
        "homebrew",
        "scoop",
        "winget",
        "chocolatey",
        "nix",
        "aur",
        "debian",
        "rpm",
    }


def test_marketplace_metadata_materializes_manifest(tmp_path) -> None:
    payload = materialize_marketplace_metadata(tmp_path, build_command_catalog())

    assert payload["schema"] == "mekong.command_fabric.marketplace.materialized.v1"
    assert payload["target_count"] == 37
    manifest = json.loads((tmp_path / "marketplace.json").read_text(encoding="utf-8"))
    assert manifest["targets"][0]["host"] == "vscode"


def test_command_fabric_cli_materializes_marketplace_metadata(tmp_path) -> None:
    result = CliRunner().invoke(
        build_app(),
        ["command-fabric", "marketplace-metadata", "--scope", "project", "--out", str(tmp_path)],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["target_count"] == 37
    assert (tmp_path / "marketplace.json").exists()
