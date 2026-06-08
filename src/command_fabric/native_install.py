"""Install generated command fabric packages into native runtime locations."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from src.command_fabric.agent_cli_package import SUPPORTED_AGENT_CLI_HOSTS
from src.command_fabric.artifacts import (
    CommandScope,
    materialize_agent_cli_packages,
)
from src.command_fabric.catalog import build_command_catalog, build_global_command_catalog
from src.command_fabric.eclipse_package import materialize_eclipse_package
from src.command_fabric.emacs_package import materialize_emacs_package
from src.command_fabric.helix_package import materialize_helix_package
from src.command_fabric.lightweight_editor_packages import materialize_lightweight_editor_package
from src.command_fabric.neovim_package import materialize_neovim_package
from src.command_fabric.shell_package import materialize_shell_completion
from src.command_fabric.sublime_package import materialize_sublime_package
from src.command_fabric.vim_package import materialize_vim_package
from src.command_fabric.visual_studio_package import materialize_visual_studio_package
from src.command_fabric.zed_package import materialize_zed_package


SUPPORTED_INSTALL_HOSTS: tuple[str, ...] = (
    *SUPPORTED_AGENT_CLI_HOSTS,
    "shell",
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
)


@dataclass(frozen=True)
class NativeInstallRecord:
    """One native command-fabric install target."""

    host: str
    source: str
    target: str
    command_count: int
    dry_run: bool
    installed: bool


def _records_for_scope(scope: CommandScope):
    if scope == "project":
        return build_command_catalog()
    return build_global_command_catalog()


def _target_for_host(host: str, target_root: Path | None) -> Path:
    root = target_root if target_root is not None else Path.home()
    targets = {
        "claude-code": root / ".claude" / "commands" / "mekong",
        "gemini-cli": root / ".gemini" / "commands" / "mekong",
        "opencode": root / ".config" / "opencode" / "commands" / "mekong",
        "codex": root / ".codex" / "command-fabric" / "mekong",
        "aider": root / ".mekong" / "command-fabric" / "aider",
        "continue-dev": root / ".mekong" / "command-fabric" / "continue-dev",
        "copilot-cli": root / ".mekong" / "command-fabric" / "copilot-cli",
        "cursor-agent": root / ".mekong" / "command-fabric" / "cursor-agent",
        "amp": root / ".mekong" / "command-fabric" / "amp",
        "goose": root / ".mekong" / "command-fabric" / "goose",
        "crush": root / ".mekong" / "command-fabric" / "crush",
        "shell": root / ".mekong" / "completions",
        "visual-studio": root / ".mekong" / "command-fabric" / "visual-studio",
        "eclipse": root / "eclipse" / "dropins" / "mekong-command-fabric",
        "nova": root / "Library" / "Application Support" / "Nova" / "Extensions" / "mekong-command-fabric.novaextension",
        "lapce": root / ".local" / "share" / "lapce" / "plugins" / "mekong-command-fabric",
        "kakoune": root / ".config" / "kak" / "autoload" / "mekong-command-fabric",
        "micro": root / ".config" / "micro" / "plug" / "mekong-command-fabric",
        "vim": root / ".vim" / "pack" / "mekong" / "start" / "command-fabric",
        "neovim": root / ".local" / "share" / "nvim" / "site" / "pack" / "mekong" / "start" / "command-fabric",
        "helix": root / ".config" / "helix" / "mekong-command-fabric",
        "zed": root / ".local" / "share" / "zed" / "extensions" / "installed" / "mekong-command-fabric",
        "emacs": root / ".emacs.d" / "site-lisp" / "mekong-command-fabric",
        "sublime": root / ".config" / "sublime-text" / "Packages" / "Mekong Command Fabric",
    }
    return targets[host]


def _copy_tree(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)


def materialize_native_install(
    output_dir: Path,
    scope: CommandScope = "project",
    hosts: list[str] | None = None,
    target_root: Path | None = None,
    dry_run: bool = True,
) -> dict[str, object]:
    """Generate and optionally install command fabric packages."""
    selected_hosts = hosts or list(SUPPORTED_INSTALL_HOSTS)
    unsupported = sorted(set(selected_hosts) - set(SUPPORTED_INSTALL_HOSTS))
    if unsupported:
        raise ValueError(f"Unsupported native install hosts: {', '.join(unsupported)}")

    records = _records_for_scope(scope)
    staging_dir = output_dir / "staging"
    install_records: list[NativeInstallRecord] = []

    agent_hosts = [host for host in selected_hosts if host in SUPPORTED_AGENT_CLI_HOSTS]
    if agent_hosts:
        materialize_agent_cli_packages(staging_dir / "agent-cli", scope=scope, hosts=agent_hosts)
        for host in agent_hosts:
            source = staging_dir / "agent-cli" / host
            target = _target_for_host(host, target_root)
            if not dry_run:
                _copy_tree(source, target)
            install_records.append(
                NativeInstallRecord(host, source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
            )

    if "shell" in selected_hosts:
        materialize_shell_completion(staging_dir / "shell-completion", records)
        source = staging_dir / "shell-completion" / "shell"
        target = _target_for_host("shell", target_root)
        if not dry_run:
            _copy_tree(source, target)
        install_records.append(
            NativeInstallRecord("shell", source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
        )

    if "visual-studio" in selected_hosts:
        source = staging_dir / "visual-studio-package"
        materialize_visual_studio_package(source, records)
        target = _target_for_host("visual-studio", target_root)
        if not dry_run:
            _copy_tree(source, target)
        install_records.append(
            NativeInstallRecord("visual-studio", source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
        )

    if "eclipse" in selected_hosts:
        source = staging_dir / "eclipse-package"
        materialize_eclipse_package(source, records)
        target = _target_for_host("eclipse", target_root)
        if not dry_run:
            _copy_tree(source, target)
        install_records.append(
            NativeInstallRecord("eclipse", source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
        )

    for host in ("nova", "lapce", "kakoune", "micro"):
        if host in selected_hosts:
            source = staging_dir / f"{host}-package"
            materialize_lightweight_editor_package(source, host, records)
            target = _target_for_host(host, target_root)
            if not dry_run:
                _copy_tree(source, target)
            install_records.append(
                NativeInstallRecord(host, source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
            )

    if "vim" in selected_hosts:
        source = staging_dir / "vim-package"
        materialize_vim_package(source, records)
        target = _target_for_host("vim", target_root)
        if not dry_run:
            _copy_tree(source, target)
        install_records.append(
            NativeInstallRecord("vim", source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
        )

    if "neovim" in selected_hosts:
        source = staging_dir / "neovim-package"
        materialize_neovim_package(source, records)
        target = _target_for_host("neovim", target_root)
        if not dry_run:
            _copy_tree(source, target)
        install_records.append(
            NativeInstallRecord("neovim", source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
        )

    if "helix" in selected_hosts:
        source = staging_dir / "helix-package"
        materialize_helix_package(source, records)
        target = _target_for_host("helix", target_root)
        if not dry_run:
            _copy_tree(source, target)
        install_records.append(
            NativeInstallRecord("helix", source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
        )

    if "zed" in selected_hosts:
        source = staging_dir / "zed-package"
        materialize_zed_package(source, records)
        target = _target_for_host("zed", target_root)
        if not dry_run:
            _copy_tree(source, target)
        install_records.append(
            NativeInstallRecord("zed", source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
        )

    if "emacs" in selected_hosts:
        source = staging_dir / "emacs-package"
        materialize_emacs_package(source, records)
        target = _target_for_host("emacs", target_root)
        if not dry_run:
            _copy_tree(source, target)
        install_records.append(
            NativeInstallRecord("emacs", source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
        )

    if "sublime" in selected_hosts:
        source = staging_dir / "sublime-package"
        materialize_sublime_package(source, records)
        target = _target_for_host("sublime", target_root)
        if not dry_run:
            _copy_tree(source, target)
        install_records.append(
            NativeInstallRecord("sublime", source.as_posix(), target.as_posix(), len(records), dry_run, not dry_run)
        )

    return {
        "schema": "mekong.command_fabric.native_install.v1",
        "scope": scope,
        "output_dir": output_dir.as_posix(),
        "target_root": target_root.as_posix() if target_root else str(Path.home()),
        "dry_run": dry_run,
        "install_count": len(install_records),
        "installs": [record.__dict__ for record in install_records],
    }


__all__ = [
    "NativeInstallRecord",
    "SUPPORTED_INSTALL_HOSTS",
    "materialize_native_install",
]
