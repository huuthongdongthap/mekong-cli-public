import json

from typer.testing import CliRunner

from src.cli.app_setup import build_app
from src.command_fabric.catalog import build_command_catalog
from src.command_fabric.lightweight_editor_packages import (
    kakoune_rc,
    materialize_lightweight_editor_package,
    micro_plugin_lua,
    nova_extension_js,
    shell_runner,
)


def test_nova_extension_registers_commands() -> None:
    source = nova_extension_js(build_command_catalog())

    assert "nova.commands.register" in source
    assert '"cook":' in source


def test_kakoune_rc_defines_commands() -> None:
    source = kakoune_rc(build_command_catalog())

    assert "define-command mekong-cook" in source
    assert "mekong-kakoune cook" in source


def test_micro_plugin_registers_mekong_command() -> None:
    source = micro_plugin_lua(build_command_catalog())

    assert 'config.MakeCommand("mekong"' in source
    assert "mekong-micro" in source


def test_shell_runner_executes_lightweight_editor_commands() -> None:
    source = shell_runner("lapce", build_command_catalog())

    assert 'HOST = "lapce"' in source
    assert "shlex.split" in source
    assert "subprocess.call" in source
    assert "shell=True" not in source
    assert "$ARGUMENTS" in source


def test_lightweight_editor_packages_materialize_all_hosts(tmp_path) -> None:
    for host in ("nova", "lapce", "kakoune", "micro"):
        payload = materialize_lightweight_editor_package(tmp_path / host, host, build_command_catalog())

        assert payload["schema"] == f"mekong.command_fabric.{host.replace('-', '_')}_package.v1"
        assert payload["command_count"] == 91
        manifest = json.loads((tmp_path / host / "data" / f"{host}.json").read_text(encoding="utf-8"))
        assert manifest["schema"] == f"mekong.command_fabric.adapter.{host}.v1"


def test_command_fabric_cli_materializes_lightweight_editor_package(tmp_path) -> None:
    result = CliRunner().invoke(
        build_app(),
        [
            "command-fabric",
            "lightweight-editor-package",
            "--host",
            "kakoune",
            "--scope",
            "project",
            "--out",
            str(tmp_path),
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["host"] == "kakoune"
    assert (tmp_path / "kakrc").exists()
