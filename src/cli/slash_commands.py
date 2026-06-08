"""Data-driven registration for `.claude/commands/` command specs.

The generated wrapper version called `python3 -m src.main <same-command>` for
each markdown command. That overwrote native Typer commands and could recurse
forever for catalog-only commands. This module reads the command fabric catalog
and registers only commands not already implemented natively.
"""

from __future__ import annotations

import typer
from rich.console import Console
from rich.panel import Panel
from typer.main import get_group

from src.command_fabric.catalog import CommandRecord, build_command_catalog
from src.command_fabric.runtime import invoke_command_fabric


console = Console()


def _native_command_names(app: typer.Typer) -> set[str]:
    """Return command names already wired by native Typer registrations."""
    return set(get_group(app).commands.keys())


def _show_catalog_only_command(record: CommandRecord) -> None:
    """Show a non-recursive command card for catalog-only commands."""
    lines = [
        f"[bold]{record.name}[/bold]",
        record.description or "No description in command source.",
        "",
        f"[bold]Source:[/bold] {record.source}",
    ]
    if record.argument_hint:
        lines.append(f"[bold]Arguments:[/bold] {record.argument_hint}")
    if record.contract:
        lines.append(f"[bold]Contract:[/bold] {record.contract}")
    if record.execution:
        lines.append(f"[bold]Declared execution:[/bold] {record.execution}")
    lines.extend([
        "",
        "This command is catalog-only in the Python runtime.",
        "Use `mekong command-fabric export` to consume it from an IDE, MCP, SDK, or agent CLI adapter.",
    ])
    console.print(Panel("\n".join(lines), title="Command Fabric", border_style="cyan"))


def _run_record(record: CommandRecord, args: str) -> None:
    """Run a command record without self-recursive dispatch."""
    result = invoke_command_fabric(record.name, args=args, scope="project")
    if result.mode == "catalog-only":
        _show_catalog_only_command(record)
        raise typer.Exit(code=0)

    if result.stdout:
        console.print(result.stdout, end="")
    if result.stderr:
        console.print(result.stderr, end="", style="red")
    raise typer.Exit(code=result.exit_code)


def _register_catalog_command(app: typer.Typer, record: CommandRecord) -> None:
    """Register one catalog-backed command."""

    def command_callback(
        args: str = typer.Argument(default="", help="Arguments to pass through"),
    ) -> None:
        _run_record(record, args)

    command_callback.__name__ = f"catalog_{record.name.replace('-', '_')}"
    command_callback.__doc__ = record.description or f"{record.name}: command fabric catalog entry"
    app.command(name=record.name)(command_callback)


def register_slash_commands(app: typer.Typer) -> None:
    """Register markdown command specs without overwriting native commands."""
    native_names = _native_command_names(app)
    for record in build_command_catalog():
        if record.name in native_names:
            continue
        _register_catalog_command(app, record)


__all__ = ["register_slash_commands"]
