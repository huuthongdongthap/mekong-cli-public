"""Core DNA and Binh Phap doctrine subcommands."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.binh_phap.operating_system import BinhPhapOperatingSystem, validate_doctrine
from src.core.core_dna import CoreDnaManifest, attest_core_dna, check_feature_gate
from src.harness.core.control_loop import load_control_loop


console = Console()


def register_binh_phap_dna_commands(app: typer.Typer) -> None:
    """Register doctrine and Core DNA commands on the Binh Phap sub-app."""

    @app.command("doctrine")
    def doctrine(
        as_json: bool = typer.Option(False, "--json", help="Output the doctrine manifest as JSON"),
    ) -> None:
        """Show the Binh Phap operating doctrine."""
        operating_system = BinhPhapOperatingSystem.load()
        validation = validate_doctrine(operating_system)

        if as_json:
            console.print_json(data={
                "schema": operating_system.schema,
                "version": operating_system.version,
                "mission": operating_system.mission,
                "valid": validation.valid,
                "errors": validation.errors,
                "layers": operating_system.layers,
                "chapters": operating_system.chapters,
            })
            raise typer.Exit(0 if validation.valid else 2)

        table = Table(title="Binh Phap Operating Doctrine")
        table.add_column("Layer", style="cyan")
        table.add_column("Agent", style="green")
        table.add_column("Gate")
        for layer in operating_system.layers:
            table.add_row(
                str(layer.get("id", "")),
                str(layer.get("agent", "")),
                str(layer.get("gate", "")),
            )
        console.print(table)
        if validation.valid:
            console.print("[green]Doctrine valid.[/green]")
        else:
            console.print(Panel("\n".join(validation.errors), title="Doctrine Errors", style="red"))
            raise typer.Exit(2)

    @app.command("dna")
    def dna(
        feature: str | None = typer.Option(None, "--feature", "-f", help="Check a feature gate"),
        attest: bool = typer.Option(False, "--attest", help="Print Core DNA attestation"),
    ) -> None:
        """Show Core DNA, feature gates, and harness control-loop state."""
        manifest = CoreDnaManifest.load()
        _print_core_dna(manifest)

        if attest:
            _print_attestation(manifest)

        if feature:
            result = check_feature_gate(feature, manifest=manifest)
            style = "green" if result.allowed else "red"
            body = f"feature={result.feature}\nallowed={result.allowed}\nreason={result.reason}"
            if result.required_action:
                body += f"\nrequired_action={result.required_action}"
            console.print(Panel(body, title="Feature Gate", style=style))
            raise typer.Exit(0 if result.allowed else 2)


def _print_core_dna(manifest: CoreDnaManifest) -> None:
    table = Table(title="Mekong Core DNA")
    table.add_column("Key", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Project", manifest.project)
    table.add_row("Version", manifest.version)
    table.add_row("Free commands", str(len(manifest.free_commands)))
    table.add_row("Advanced features", str(len(manifest.advanced_features)))
    console.print(table)

    loop = load_control_loop(manifest)
    loop_table = Table(title="Harness Control Loop")
    loop_table.add_column("Surface", style="cyan")
    loop_table.add_column("Count", style="green")
    loop_table.add_row("Feedforward", str(len(loop.feedforward_guides)))
    loop_table.add_row("Feedback", str(len(loop.feedback_sensors)))
    loop_table.add_row("Steering", str(len(loop.steering_controls)))
    loop_table.add_row("Missing roots", str(len(loop.missing_roots)))
    console.print(loop_table)


def _print_attestation(manifest: CoreDnaManifest) -> None:
    attestation = attest_core_dna(manifest)
    console.print(Panel(
        f"algorithm={attestation.algorithm}\n"
        f"digest={attestation.digest}\n"
        f"files={len(attestation.files)}\n"
        f"missing={attestation.missing}",
        title="Core DNA Attestation",
        style="green" if attestation.complete else "red",
    ))


__all__ = ["register_binh_phap_dna_commands"]
