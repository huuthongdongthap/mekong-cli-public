"""Verify generated IDE package build contracts without publishing."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PackageBuildCheck:
    """One generated package build verification result."""

    host: str
    package_path: str
    checks: list[str]


def _load_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _verify_vscode_like(root: Path, host: str) -> PackageBuildCheck:
    package = _load_json(root / "package.json")
    tsconfig = _load_json(root / "tsconfig.json")
    extension = (root / "src" / "extension.ts").read_text(encoding="utf-8")
    build_script = (root / "build-package.sh").read_text(encoding="utf-8")

    scripts = package.get("scripts")
    contributes = package.get("contributes")
    compiler_options = tsconfig.get("compilerOptions")
    if not isinstance(scripts, dict) or scripts.get("compile") != "tsc -p ./":
        raise ValueError(f"{host} package.json missing compile script")
    if not isinstance(contributes, dict) or not contributes.get("commands"):
        raise ValueError(f"{host} package.json missing command contributions")
    if not isinstance(compiler_options, dict) or compiler_options.get("strict") is not True:
        raise ValueError(f"{host} tsconfig must enable strict mode")
    if "vscode.commands.registerCommand" not in extension:
        raise ValueError(f"{host} extension does not register commands")
    if "npm run compile" not in build_script or "npm run package" not in build_script:
        raise ValueError(f"{host} build script missing package build steps")

    return PackageBuildCheck(host, root.as_posix(), ["package-json", "tsconfig", "extension-entrypoint", "build-script"])


def _verify_jetbrains(root: Path) -> PackageBuildCheck:
    gradle = (root / "build.gradle.kts").read_text(encoding="utf-8")
    plugin_path = root / "src" / "main" / "resources" / "META-INF" / "plugin.xml"
    action = (
        root / "src" / "main" / "kotlin" / "com" / "mekong" / "commandfabric" / "MekongCommandAction.kt"
    ).read_text(encoding="utf-8")
    build_script = (root / "build-package.sh").read_text(encoding="utf-8")
    plugin = ET.parse(plugin_path).getroot()
    actions = plugin.findall(".//action")

    if "org.jetbrains.intellij" not in gradle or 'kotlin("jvm")' not in gradle:
        raise ValueError("JetBrains Gradle build missing plugin declarations")
    if not actions:
        raise ValueError("JetBrains plugin.xml missing generated actions")
    if "RunContentExecutor(project, handler)" not in action:
        raise ValueError("JetBrains action missing run console execution")
    if "gradle buildPlugin" not in build_script:
        raise ValueError("JetBrains build script missing buildPlugin step")

    return PackageBuildCheck("jetbrains", root.as_posix(), ["gradle", "plugin-xml", "kotlin-action", "build-script"])


def _verify_npm_package(root: Path) -> PackageBuildCheck:
    package = _load_json(root / "package.json")
    tsconfig = _load_json(root / "tsconfig.json")
    index = (root / "src" / "index.ts").read_text(encoding="utf-8")
    canonical = _load_json(root / "data" / "canonical.json")

    scripts = package.get("scripts")
    compiler_options = tsconfig.get("compilerOptions")
    if package.get("name") != "@mekongcli/command-fabric":
        raise ValueError("npm package has unexpected name")
    if not isinstance(scripts, dict) or scripts.get("build") != "tsc -p tsconfig.json":
        raise ValueError("npm package missing build script")
    if not isinstance(compiler_options, dict) or compiler_options.get("strict") is not True:
        raise ValueError("npm package tsconfig must enable strict mode")
    if "export function findCommand" not in index:
        raise ValueError("npm package missing helper API")
    if canonical.get("schema") != "mekong.command_fabric.v1":
        raise ValueError("npm package missing canonical command data")

    return PackageBuildCheck("npm-package", root.as_posix(), ["package-json", "tsconfig", "helper-api", "data"])


def _verify_mcp_package(root: Path) -> PackageBuildCheck:
    package = _load_json(root / "package.json")
    tsconfig = _load_json(root / "tsconfig.json")
    server = (root / "src" / "server.ts").read_text(encoding="utf-8")
    mcp = _load_json(root / "data" / "mcp.json")

    scripts = package.get("scripts")
    compiler_options = tsconfig.get("compilerOptions")
    if package.get("name") != "@mekongcli/command-fabric-mcp":
        raise ValueError("MCP package has unexpected name")
    if not isinstance(package.get("bin"), dict):
        raise ValueError("MCP package missing bin entry")
    if not isinstance(scripts, dict) or scripts.get("build") != "tsc -p tsconfig.json":
        raise ValueError("MCP package missing build script")
    if not isinstance(compiler_options, dict) or compiler_options.get("strict") is not True:
        raise ValueError("MCP package tsconfig must enable strict mode")
    if "tools/list" not in server or "tools/call" not in server:
        raise ValueError("MCP package missing tool handlers")
    if mcp.get("schema") != "mekong.command_fabric.adapter.mcp.v1":
        raise ValueError("MCP package missing MCP adapter data")

    return PackageBuildCheck("mcp-package", root.as_posix(), ["package-json", "tsconfig", "stdio-server", "data"])


def _verify_visual_studio_package(root: Path) -> PackageBuildCheck:
    manifest = ET.parse(root / "source.extension.vsixmanifest").getroot()
    csproj = (root / "Mekong.CommandFabric.VisualStudio.csproj").read_text(encoding="utf-8")
    package = (root / "MekongCommandFabricPackage.cs").read_text(encoding="utf-8")
    adapter = _load_json(root / "data" / "visual-studio.json")

    if "PackageManifest" not in manifest.tag:
        raise ValueError("Visual Studio package missing VSIX manifest")
    if "Microsoft.VisualStudio.SDK" not in csproj:
        raise ValueError("Visual Studio package missing SDK dependency")
    if "MekongCommandFabricPackage" not in package or "Process.Start" not in package:
        raise ValueError("Visual Studio package missing command runner")
    if adapter.get("schema") != "mekong.command_fabric.adapter.visual-studio.v1":
        raise ValueError("Visual Studio package missing adapter data")

    return PackageBuildCheck("visual-studio-package", root.as_posix(), ["vsix-manifest", "csproj", "package-entrypoint", "data"])


def _verify_eclipse_package(root: Path) -> PackageBuildCheck:
    plugin = ET.parse(root / "plugin.xml").getroot()
    pom = (root / "pom.xml").read_text(encoding="utf-8")
    handler = (root / "src" / "com" / "mekong" / "commandfabric" / "MekongCommandHandler.java").read_text(encoding="utf-8")
    adapter = _load_json(root / "data" / "eclipse.json")

    if plugin.tag != "plugin" or not plugin.findall(".//command"):
        raise ValueError("Eclipse package missing plugin commands")
    if "<packaging>eclipse-plugin</packaging>" not in pom:
        raise ValueError("Eclipse package missing plugin packaging")
    if "extends AbstractHandler" not in handler or "ProcessBuilder" not in handler:
        raise ValueError("Eclipse package missing command handler")
    if adapter.get("schema") != "mekong.command_fabric.adapter.eclipse.v1":
        raise ValueError("Eclipse package missing adapter data")

    return PackageBuildCheck("eclipse-package", root.as_posix(), ["plugin-xml", "pom", "java-handler", "data"])


def _verify_lightweight_editor_package(root: Path, host: str) -> PackageBuildCheck:
    adapter = _load_json(root / "data" / f"{host}.json")
    if adapter.get("schema") != f"mekong.command_fabric.adapter.{host}.v1":
        raise ValueError(f"{host} package missing adapter data")
    if host == "nova" and "nova.commands.register" not in (root / "extension.js").read_text(encoding="utf-8"):
        raise ValueError("Nova package missing extension command registration")
    if host == "lapce" and "display-name" not in (root / "lapce-plugin.toml").read_text(encoding="utf-8"):
        raise ValueError("Lapce package missing plugin metadata")
    if host == "kakoune" and "define-command mekong-" not in (root / "kakrc").read_text(encoding="utf-8"):
        raise ValueError("Kakoune package missing command definitions")
    if host == "micro" and "config.MakeCommand" not in (root / "mekong.lua").read_text(encoding="utf-8"):
        raise ValueError("micro package missing Lua command registration")
    return PackageBuildCheck(f"{host}-package", root.as_posix(), ["entrypoint", "data"])


def _verify_neovim_package(root: Path) -> PackageBuildCheck:
    plugin = (root / "lua" / "mekong.lua").read_text(encoding="utf-8")
    canonical = _load_json(root / "data" / "canonical.json")
    neovim = _load_json(root / "data" / "neovim.json")

    if "vim.api.nvim_create_user_command" not in plugin:
        raise ValueError("Neovim package missing user command registration")
    if canonical.get("schema") != "mekong.command_fabric.v1":
        raise ValueError("Neovim package missing canonical command data")
    if neovim.get("schema") != "mekong.command_fabric.adapter.neovim.v1":
        raise ValueError("Neovim package missing Neovim adapter data")

    return PackageBuildCheck("neovim-package", root.as_posix(), ["lua-plugin", "data"])


def _verify_vim_package(root: Path) -> PackageBuildCheck:
    plugin = (root / "plugin" / "mekong_command_fabric.vim").read_text(encoding="utf-8")
    canonical = _load_json(root / "data" / "canonical.json")
    vim = _load_json(root / "data" / "vim.json")

    if "command! -nargs=+" not in plugin or "terminal " not in plugin:
        raise ValueError("Vim package missing command registration")
    if canonical.get("schema") != "mekong.command_fabric.v1":
        raise ValueError("Vim package missing canonical command data")
    if vim.get("schema") != "mekong.command_fabric.adapter.vim.v1":
        raise ValueError("Vim package missing Vim adapter data")

    return PackageBuildCheck("vim-package", root.as_posix(), ["vim-plugin", "data"])


def _verify_helix_package(root: Path) -> PackageBuildCheck:
    runner = (root / "bin" / "mekong-helix").read_text(encoding="utf-8")
    config = (root / "config.toml").read_text(encoding="utf-8")
    canonical = _load_json(root / "data" / "canonical.json")
    helix = _load_json(root / "data" / "helix.json")

    if "COMMANDS = json.loads" not in runner or "subprocess.call" not in runner:
        raise ValueError("Helix package missing runner script")
    if "[keys.normal.space.m]" not in config or ":sh mekong-helix" not in config:
        raise ValueError("Helix package missing keybinding snippets")
    if canonical.get("schema") != "mekong.command_fabric.v1":
        raise ValueError("Helix package missing canonical command data")
    if helix.get("schema") != "mekong.command_fabric.adapter.helix.v1":
        raise ValueError("Helix package missing Helix adapter data")

    return PackageBuildCheck("helix-package", root.as_posix(), ["runner", "config", "data"])


def _verify_zed_package(root: Path) -> PackageBuildCheck:
    extension = (root / "extension.toml").read_text(encoding="utf-8")
    cargo = (root / "Cargo.toml").read_text(encoding="utf-8")
    lib = (root / "src" / "lib.rs").read_text(encoding="utf-8")
    zed = _load_json(root / "data" / "zed.json")

    if '[context_servers.mekong-command-fabric]' not in extension:
        raise ValueError("Zed package missing context server manifest")
    if "zed_extension_api" not in cargo:
        raise ValueError("Zed package missing extension API dependency")
    if "context_server_command" not in lib:
        raise ValueError("Zed package missing context server command")
    if zed.get("schema") != "mekong.command_fabric.adapter.zed.v1":
        raise ValueError("Zed package missing Zed adapter data")

    return PackageBuildCheck("zed-package", root.as_posix(), ["extension-toml", "cargo", "rust-entrypoint", "data"])


def _verify_scripted_editor_package(root: Path, host: str) -> PackageBuildCheck:
    adapter = _load_json(root / "data" / f"{host}.json")
    files = {path.name for path in root.iterdir()}
    if adapter.get("schema") != f"mekong.command_fabric.adapter.{host}.v1":
        raise ValueError(f"{host} package missing adapter data")
    if host == "emacs" and "mekong-command-fabric.el" not in files:
        raise ValueError("Emacs package missing elisp entrypoint")
    if host == "sublime" and "mekong_command_fabric.py" not in files:
        raise ValueError("Sublime package missing plugin entrypoint")
    return PackageBuildCheck(f"{host}-package", root.as_posix(), ["entrypoint", "data"])


def verify_package_builds(bundle_dir: Path) -> dict[str, object]:
    """Verify generated package build plans in a release bundle."""
    ide_root = bundle_dir / "ide-extensions"
    checks = [
        _verify_vscode_like(ide_root / "vscode", "vscode"),
        _verify_vscode_like(ide_root / "cursor", "cursor"),
        _verify_vscode_like(ide_root / "windsurf", "windsurf"),
        _verify_vscode_like(ide_root / "theia", "theia"),
        _verify_jetbrains(ide_root / "jetbrains"),
        _verify_npm_package(bundle_dir / "npm-package"),
        _verify_mcp_package(bundle_dir / "mcp-package"),
        _verify_visual_studio_package(bundle_dir / "visual-studio-package"),
        _verify_eclipse_package(bundle_dir / "eclipse-package"),
        _verify_lightweight_editor_package(bundle_dir / "nova-package", "nova"),
        _verify_lightweight_editor_package(bundle_dir / "lapce-package", "lapce"),
        _verify_lightweight_editor_package(bundle_dir / "kakoune-package", "kakoune"),
        _verify_lightweight_editor_package(bundle_dir / "micro-package", "micro"),
        _verify_vim_package(bundle_dir / "vim-package"),
        _verify_neovim_package(bundle_dir / "neovim-package"),
        _verify_helix_package(bundle_dir / "helix-package"),
        _verify_zed_package(bundle_dir / "zed-package"),
        _verify_scripted_editor_package(bundle_dir / "emacs-package", "emacs"),
        _verify_scripted_editor_package(bundle_dir / "sublime-package", "sublime"),
    ]
    return {
        "schema": "mekong.command_fabric.package_build.v1",
        "bundle_dir": bundle_dir.as_posix(),
        "check_count": len(checks),
        "checks": [check.__dict__ for check in checks],
    }


__all__ = ["PackageBuildCheck", "verify_package_builds"]
