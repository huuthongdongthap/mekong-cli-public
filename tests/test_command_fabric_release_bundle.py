import json

from typer.testing import CliRunner

from src.cli.app_setup import build_app
from src.command_fabric.release_bundle import materialize_release_bundle


def test_release_bundle_materializes_all_portability_surfaces(tmp_path) -> None:
    payload = materialize_release_bundle(tmp_path, scope="project")

    assert payload["schema"] == "mekong.command_fabric.release_bundle.v1"
    assert payload["command_count"] == 91
    assert payload["section_count"] == 25
    section_names = {section["name"] for section in payload["sections"]}
    assert section_names == {
        "manifests",
        "ide-vscode",
        "ide-cursor",
        "ide-windsurf",
        "ide-theia",
        "ide-jetbrains",
        "shell-completion",
        "agent-cli",
        "contracts",
        "marketplace",
        "package-managers",
        "npm-package",
        "mcp-package",
        "visual-studio-package",
        "eclipse-package",
        "nova-package",
        "lapce-package",
        "kakoune-package",
        "micro-package",
        "vim-package",
        "neovim-package",
        "helix-package",
        "zed-package",
        "emacs-package",
        "sublime-package",
    }
    assert (tmp_path / "manifests" / "canonical.json").exists()
    assert (tmp_path / "manifests" / "adapters.json").exists()
    assert (tmp_path / "ide-extensions" / "vscode" / "package.json").exists()
    assert (tmp_path / "ide-extensions" / "cursor" / "src" / "extension.ts").exists()
    assert (tmp_path / "ide-extensions" / "windsurf" / "src" / "extension.ts").exists()
    assert (tmp_path / "ide-extensions" / "theia" / "src" / "extension.ts").exists()
    assert (
        tmp_path
        / "ide-extensions"
        / "jetbrains"
        / "src"
        / "main"
        / "resources"
        / "META-INF"
        / "plugin.xml"
    ).exists()
    assert (tmp_path / "shell-completion" / "shell" / "zsh" / "_mekong").exists()
    assert (tmp_path / "shell-completion" / "shell" / "powershell" / "mekong.ps1").exists()
    assert (tmp_path / "shell-completion" / "shell" / "nushell" / "mekong.nu").exists()
    assert (tmp_path / "shell-completion" / "shell" / "elvish" / "mekong.elv").exists()
    assert (tmp_path / "agent-cli" / "claude-code" / "commands" / "cook.md").exists()
    assert (tmp_path / "agent-cli" / "codex" / "manifest.json").exists()
    assert (tmp_path / "agent-cli" / "cursor-agent" / "manifest.json").exists()
    assert (tmp_path / "agent-cli" / "amp" / "manifest.json").exists()
    assert (tmp_path / "agent-cli" / "goose" / "manifest.json").exists()
    assert (tmp_path / "agent-cli" / "crush" / "manifest.json").exists()
    assert (tmp_path / "contracts" / "contracts" / "commands" / "cook.json").exists()
    assert (tmp_path / "marketplace" / "marketplace.json").exists()
    assert (tmp_path / "package-managers" / "homebrew" / "mekong-cli.rb").exists()
    assert (tmp_path / "package-managers" / "scoop" / "mekong-cli.json").exists()
    assert (tmp_path / "package-managers" / "winget" / "Mekong.MekongCLI.yaml").exists()
    assert (tmp_path / "package-managers" / "nix" / "flake.nix").exists()
    assert (tmp_path / "npm-package" / "package.json").exists()
    assert (tmp_path / "npm-package" / "data" / "adapters.json").exists()
    assert (tmp_path / "mcp-package" / "src" / "server.ts").exists()
    assert (tmp_path / "visual-studio-package" / "source.extension.vsixmanifest").exists()
    assert (tmp_path / "eclipse-package" / "plugin.xml").exists()
    assert (tmp_path / "nova-package" / "extension.js").exists()
    assert (tmp_path / "lapce-package" / "lapce-plugin.toml").exists()
    assert (tmp_path / "kakoune-package" / "kakrc").exists()
    assert (tmp_path / "micro-package" / "mekong.lua").exists()
    assert (tmp_path / "vim-package" / "plugin" / "mekong_command_fabric.vim").exists()
    assert (tmp_path / "neovim-package" / "lua" / "mekong.lua").exists()
    assert (tmp_path / "helix-package" / "bin" / "mekong-helix").exists()
    assert (tmp_path / "zed-package" / "extension.toml").exists()
    assert (tmp_path / "emacs-package" / "mekong-command-fabric.el").exists()
    assert (tmp_path / "sublime-package" / "mekong_command_fabric.py").exists()


def test_release_bundle_cli_supports_host_selection(tmp_path) -> None:
    result = CliRunner().invoke(
        build_app(),
        [
            "command-fabric",
            "bundle",
            "--scope",
            "project",
            "--ide-host",
            "vscode",
            "--agent-host",
            "codex",
            "--out",
            str(tmp_path),
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    section_names = {section["name"] for section in payload["sections"]}
    assert "ide-vscode" in section_names
    assert "ide-cursor" not in section_names
    assert (tmp_path / "agent-cli" / "codex" / "README.md").exists()
    assert not (tmp_path / "agent-cli" / "claude-code").exists()
