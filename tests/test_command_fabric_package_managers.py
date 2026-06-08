import json

from typer.testing import CliRunner

from src.cli.app_setup import build_app
from src.command_fabric.catalog import build_command_catalog
from src.command_fabric.package_managers import (
    PACKAGE_MANAGER_TARGETS,
    materialize_package_manager_metadata,
)


def test_package_manager_metadata_materializes_global_cli_targets(tmp_path) -> None:
    payload = materialize_package_manager_metadata(tmp_path, build_command_catalog())

    assert payload["schema"] == "mekong.command_fabric.package_managers.v1"
    assert payload["command_count"] == 91
    assert payload["target_count"] == len(PACKAGE_MANAGER_TARGETS)
    assert set(payload["targets"]) == set(PACKAGE_MANAGER_TARGETS)
    assert (tmp_path / "package-managers.json").exists()
    assert (tmp_path / "homebrew" / "mekong-cli.rb").exists()
    assert (tmp_path / "scoop" / "mekong-cli.json").exists()
    assert (tmp_path / "winget" / "Mekong.MekongCLI.yaml").exists()
    assert (tmp_path / "chocolatey" / "mekong-cli.nuspec").exists()
    assert (tmp_path / "nix" / "flake.nix").exists()
    assert (tmp_path / "aur" / "PKGBUILD").exists()
    assert (tmp_path / "debian" / "control").exists()
    assert (tmp_path / "rpm" / "mekong-cli.spec").exists()
    assert "Mekong command fabric CLI with 91 command definitions" in (
        tmp_path / "homebrew" / "mekong-cli.rb"
    ).read_text(encoding="utf-8")


def test_command_fabric_cli_materializes_package_manager_metadata(tmp_path) -> None:
    result = CliRunner().invoke(
        build_app(),
        ["command-fabric", "package-managers", "--scope", "project", "--out", str(tmp_path)],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["target_count"] == len(PACKAGE_MANAGER_TARGETS)
    assert (tmp_path / "package-managers.json").exists()
