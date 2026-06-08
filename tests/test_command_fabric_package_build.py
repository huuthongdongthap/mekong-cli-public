import json

from typer.testing import CliRunner

from src.cli.app_setup import build_app
from src.command_fabric.package_build import verify_package_builds
from src.command_fabric.release_bundle import materialize_release_bundle


def test_package_build_verifier_checks_generated_ide_scaffolds(tmp_path) -> None:
    materialize_release_bundle(tmp_path, scope="project")
    payload = verify_package_builds(tmp_path)

    assert payload["schema"] == "mekong.command_fabric.package_build.v1"
    assert payload["check_count"] == 19
    hosts = {check["host"] for check in payload["checks"]}
    assert hosts == {
        "vscode",
        "cursor",
        "windsurf",
        "theia",
        "jetbrains",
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


def test_package_build_cli_verifies_bundle(tmp_path) -> None:
    materialize_release_bundle(tmp_path, scope="project")
    result = CliRunner().invoke(
        build_app(),
        ["command-fabric", "package-build-check", "--bundle", str(tmp_path)],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["check_count"] == 19
