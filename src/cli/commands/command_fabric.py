"""CLI command for exporting the neutral Mekong command fabric catalog."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

import typer
from rich.console import Console
from rich.table import Table

from src.command_fabric.adapters import SUPPORTED_ADAPTERS, export_adapter_manifest
from src.command_fabric.artifacts import DEFAULT_ARTIFACT_DIR, materialize_command_fabric
from src.command_fabric.catalog import (
    build_command_catalog,
    build_global_command_catalog,
    export_command_catalog,
)
from src.command_fabric.packs import export_command_packs, validate_command_packs
from src.cli.commands.command_fabric_agent_cli import register_agent_cli_command
from src.cli.commands.command_fabric_bundle import register_bundle_command
from src.cli.commands.command_fabric_contracts import register_contract_commands
from src.cli.commands.command_fabric_eclipse import register_eclipse_command
from src.cli.commands.command_fabric_emacs import register_emacs_command
from src.cli.commands.command_fabric_helix import register_helix_command
from src.cli.commands.command_fabric_ide import register_ide_command
from src.cli.commands.command_fabric_install import register_install_command
from src.cli.commands.command_fabric_lightweight_editors import register_lightweight_editor_command
from src.cli.commands.command_fabric_marketplace import register_marketplace_command
from src.cli.commands.command_fabric_mcp import register_mcp_command
from src.cli.commands.command_fabric_neovim import register_neovim_command
from src.cli.commands.command_fabric_npm import register_npm_command
from src.cli.commands.command_fabric_package_build import register_package_build_command
from src.cli.commands.command_fabric_package_managers import register_package_managers_command
from src.cli.commands.command_fabric_readiness import register_readiness_command
from src.cli.commands.command_fabric_shell import register_shell_command
from src.cli.commands.command_fabric_sublime import register_sublime_command
from src.cli.commands.command_fabric_vim import register_vim_command
from src.cli.commands.command_fabric_visual_studio import register_visual_studio_command
from src.cli.commands.command_fabric_zed import register_zed_command

console = Console()


def register(cli: typer.Typer) -> None:
    """Register `mekong command-fabric` adapter commands."""

    app = typer.Typer(help="Command fabric: export portable IDE/CLI command metadata")

    @app.command("export")
    def export_cmd(
        output_format: Literal["json", "table"] = typer.Option(
            "json",
            "--format",
            "-f",
            help="Output format.",
        ),
        adapter: str = typer.Option(
            "canonical",
            "--adapter",
            "-a",
            help="Adapter manifest to export.",
        ),
        scope: Literal["global", "project"] = typer.Option(
            "global",
            "--scope",
            "-s",
            help="Command scope: global merges Mekong project and user ClaudeKit commands.",
        ),
    ) -> None:
        """Export command catalog for IDE, CLI, SDK, and MCP adapters."""
        if adapter not in SUPPORTED_ADAPTERS:
            allowed = ", ".join(SUPPORTED_ADAPTERS)
            raise typer.BadParameter(f"Unsupported adapter '{adapter}'. Use one of: {allowed}")

        records = build_global_command_catalog() if scope == "global" else build_command_catalog()
        if output_format == "json":
            if adapter == "canonical":
                payload = export_command_catalog(records)
            else:
                payload = export_adapter_manifest(adapter, records)
            typer.echo(json.dumps(payload, indent=2))
            return

        if adapter != "canonical":
            raise typer.BadParameter("Table output is only supported for --adapter canonical")

        table = Table(title="Mekong Command Fabric")
        table.add_column("Command", style="cyan")
        table.add_column("Layer", style="green")
        table.add_column("Source", style="dim")
        table.add_column("Targets", style="white")
        for record in records:
            table.add_row(
                record.name,
                record.layer or "",
                record.source,
                ", ".join(record.portability_targets),
            )
        console.print(table)

    @app.command("adapters")
    def adapters_cmd() -> None:
        """List supported command fabric adapters."""
        for adapter in SUPPORTED_ADAPTERS:
            typer.echo(adapter)

    @app.command("packs")
    def packs_cmd(
        as_json: bool = typer.Option(False, "--json", help="Output JSON for scripting"),
    ) -> None:
        """Validate and export native command packs."""
        payload = export_command_packs()
        validation = validate_command_packs()
        if as_json:
            typer.echo(json.dumps(payload, indent=2))
            if not validation.valid:
                raise typer.Exit(code=2)
            return

        table = Table(title="Mekong Command Packs")
        table.add_column("Pack", style="cyan")
        table.add_column("Layer", style="green")
        table.add_column("Commands", style="white")
        for pack in payload["packs"]:
            table.add_row(
                pack["id"],
                pack["layer"],
                ", ".join(pack["commands"]),
            )
        console.print(table)
        if not validation.valid:
            console.print_json(data=payload["validation"])
            raise typer.Exit(code=2)

    @app.command("materialize")
    def materialize_cmd(
        output_dir: Path = typer.Option(
            DEFAULT_ARTIFACT_DIR,
            "--out",
            "-o",
            help="Directory to write command fabric artifacts.",
        ),
        scope: Literal["global", "project"] = typer.Option(
            "global",
            "--scope",
            "-s",
            help="Command scope to materialize.",
        ),
        adapter: list[str] = typer.Option(
            [],
            "--adapter",
            "-a",
            help="Adapter to materialize. Repeat or omit for all adapters.",
        ),
        no_packs: bool = typer.Option(
            False,
            "--no-packs",
            help="Skip command-packs.json artifact.",
        ),
    ) -> None:
        """Write command fabric artifacts for SDK, IDE, MCP, and package builds."""
        selected = adapter or None
        payload = materialize_command_fabric(
            output_dir=output_dir,
            scope=scope,
            adapters=selected,
            include_packs=not no_packs,
        )
        typer.echo(json.dumps(payload, indent=2))

    register_agent_cli_command(app)
    register_bundle_command(app)
    register_contract_commands(app)
    register_eclipse_command(app)
    register_emacs_command(app)
    register_helix_command(app)
    register_ide_command(app)
    register_install_command(app)
    register_lightweight_editor_command(app)
    register_marketplace_command(app)
    register_mcp_command(app)
    register_neovim_command(app)
    register_npm_command(app)
    register_package_build_command(app)
    register_package_managers_command(app)
    register_readiness_command(app)
    register_shell_command(app)
    register_sublime_command(app)
    register_vim_command(app)
    register_visual_studio_command(app)
    register_zed_command(app)
    cli.add_typer(app, name="command-fabric")
