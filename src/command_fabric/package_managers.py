"""Generate package-manager distribution metadata for Mekong CLI."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from src.command_fabric.catalog import CommandRecord, build_command_catalog
from src.command_fabric.package_manager_templates import (
    aur_pkgbuild,
    chocolatey_spec,
    debian_control,
    homebrew_formula,
    nix_flake,
    rpm_spec,
    scoop_manifest,
    winget_manifest,
)


PACKAGE_MANAGER_TARGETS: tuple[str, ...] = (
    "homebrew",
    "scoop",
    "winget",
    "chocolatey",
    "nix",
    "aur",
    "debian",
    "rpm",
)


@dataclass(frozen=True)
class PackageManagerArtifact:
    """One generated package-manager artifact."""

    host: str
    path: str
    publish_hint: str


def _write(host: str, path: Path, content: str, publish_hint: str) -> PackageManagerArtifact:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return PackageManagerArtifact(host, path.as_posix(), publish_hint)


def materialize_package_manager_metadata(
    output_dir: Path,
    records: list[CommandRecord] | None = None,
) -> dict[str, object]:
    """Write package-manager manifests for global CLI distribution."""
    command_records = records if records is not None else build_command_catalog()
    command_count = len(command_records)
    artifacts = [
        _write("homebrew", output_dir / "homebrew" / "mekong-cli.rb", homebrew_formula(command_count), "publish to a Homebrew tap"),
        _write("scoop", output_dir / "scoop" / "mekong-cli.json", scoop_manifest(command_count), "publish to a Scoop bucket"),
        _write("winget", output_dir / "winget" / "Mekong.MekongCLI.yaml", winget_manifest(command_count), "submit to winget-pkgs"),
        _write("chocolatey", output_dir / "chocolatey" / "mekong-cli.nuspec", chocolatey_spec(command_count), "publish with choco push"),
        _write("nix", output_dir / "nix" / "flake.nix", nix_flake(command_count), "publish flake or nixpkgs overlay"),
        _write("aur", output_dir / "aur" / "PKGBUILD", aur_pkgbuild(command_count), "publish to AUR"),
        _write("debian", output_dir / "debian" / "control", debian_control(command_count), "build and publish deb package"),
        _write("rpm", output_dir / "rpm" / "mekong-cli.spec", rpm_spec(command_count), "build and publish rpm package"),
    ]
    payload = {
        "schema": "mekong.command_fabric.package_managers.v1",
        "output_dir": output_dir.as_posix(),
        "command_count": command_count,
        "target_count": len(PACKAGE_MANAGER_TARGETS),
        "targets": list(PACKAGE_MANAGER_TARGETS),
        "artifacts": [artifact.__dict__ for artifact in artifacts],
    }
    (output_dir / "package-managers.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


__all__ = [
    "PACKAGE_MANAGER_TARGETS",
    "PackageManagerArtifact",
    "materialize_package_manager_metadata",
]
