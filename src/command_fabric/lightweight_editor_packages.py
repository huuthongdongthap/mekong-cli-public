"""Generate lightweight editor command bridge packages."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from src.command_fabric.adapters import export_adapter_manifest
from src.command_fabric.catalog import CommandRecord, build_command_catalog, export_command_catalog


LightweightEditorHost = Literal["nova", "lapce", "kakoune", "micro"]


@dataclass(frozen=True)
class LightweightEditorArtifact:
    """One generated lightweight editor package artifact."""

    name: str
    path: str


def _command_payload(records: list[CommandRecord]) -> str:
    commands = {
        record.name: {
            "execution": record.execution,
            "description": record.description,
            "argument_hint": record.argument_hint,
        }
        for record in records
    }
    return json.dumps(commands, indent=2)


def nova_extension_js(records: list[CommandRecord]) -> str:
    """Return a Nova extension entrypoint."""
    payload = _command_payload(records)
    return f"""const COMMANDS = {payload};

function runMekong(name, args) {{
  const command = COMMANDS[name];
  if (!command) {{
    throw new Error(`Unknown Mekong command: ${{name}}`);
  }}
  let invocation = command.execution.includes('$ARGUMENTS')
    ? command.execution.replace('$ARGUMENTS', args || '')
    : [command.execution, args || ''].filter(Boolean).join(' ');
  const process = new Process('/bin/sh', {{ args: ['-lc', invocation] }});
  process.start();
}}

exports.activate = function() {{
  for (const name of Object.keys(COMMANDS)) {{
    nova.commands.register(`mekong.${{name}}`, () => runMekong(name, ''));
  }}
}};
"""


def lapce_plugin_toml() -> str:
    """Return Lapce plugin metadata."""
    return """name = "mekong-command-fabric"
display-name = "Mekong Command Fabric"
version = "0.0.0"
author = "Mekong"
description = "Lapce command bridge generated from Mekong command fabric."
wasm = "bin/mekong-lapce.wasm"
"""


def shell_runner(host: LightweightEditorHost, records: list[CommandRecord]) -> str:
    """Return a POSIX runner for editor shell integrations."""
    payload = json.dumps({record.name: record.execution for record in records}, indent=2)
    return f"""#!/usr/bin/env python3
import json
import shlex
import subprocess
import sys

COMMANDS = json.loads(r'''{payload}''')
HOST = "{host}"


def build_argv(execution: str, args: list[str]) -> list[str]:
    template = shlex.split(execution)
    argv = []
    used_placeholder = False
    for part in template:
        if part == "$ARGUMENTS":
            argv.extend(args)
            used_placeholder = True
        else:
            argv.append(part)
    if not used_placeholder:
        argv.extend(args)
    return argv


def main() -> int:
    if len(sys.argv) < 2:
        print(f"Usage: mekong-{{HOST}} <command> [arguments...]", file=sys.stderr)
        return 2
    name = sys.argv[1]
    args = sys.argv[2:]
    invocation = COMMANDS.get(name)
    if invocation is None:
        print(f"Unknown Mekong command: {{name}}", file=sys.stderr)
        return 2
    return subprocess.call(build_argv(invocation, args))


if __name__ == "__main__":
    raise SystemExit(main())
"""


def kakoune_rc(records: list[CommandRecord]) -> str:
    """Return Kakoune command definitions."""
    lines = ["# Mekong Command Fabric for Kakoune"]
    for record in records:
        lines.append(f"define-command mekong-{record.name} %{{ evaluate-commands %sh{{ mekong-kakoune {record.name} }} }}")
    return "\n".join(lines) + "\n"


def micro_plugin_lua(records: list[CommandRecord]) -> str:
    """Return a micro editor Lua plugin."""
    names = ", ".join(f'"{record.name}"' for record in records[:24])
    return f"""VERSION = "0.0.0"

local micro = import("micro")
local shell = import("micro/shell")

local commands = {{{names}}}

function init()
  config.MakeCommand("mekong", runMekong, config.NoComplete)
end

function runMekong(bp, args)
  if #args < 1 then
    micro.InfoBar():Error("Usage: mekong <command> [arguments]")
    return
  end
  shell.RunCommand("mekong-micro " .. table.concat(args, " "))
end
"""


def _write(path: Path, content: str) -> LightweightEditorArtifact:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return LightweightEditorArtifact(path.name, path.as_posix())


def materialize_lightweight_editor_package(
    output_dir: Path,
    host: LightweightEditorHost,
    records: list[CommandRecord] | None = None,
) -> dict[str, object]:
    """Write a lightweight editor package scaffold."""
    command_records = records if records is not None else build_command_catalog()
    artifacts = [
        _write(output_dir / "data" / "canonical.json", json.dumps(export_command_catalog(command_records), indent=2) + "\n"),
        _write(output_dir / "data" / f"{host}.json", json.dumps(export_adapter_manifest(host, command_records), indent=2) + "\n"),
        _write(output_dir / "README.md", f"# Mekong {host.title()}\n\nCommand bridge generated from Mekong command fabric.\n"),
        _write(output_dir / "BUILD.md", "# Build\n\nPackage this directory with the target editor's extension tooling.\n"),
    ]
    if host == "nova":
        artifacts.append(_write(output_dir / "extension.js", nova_extension_js(command_records)))
    elif host == "lapce":
        artifacts.append(_write(output_dir / "lapce-plugin.toml", lapce_plugin_toml()))
        artifacts.append(_write(output_dir / "bin" / "mekong-lapce", shell_runner(host, command_records)))
    elif host == "kakoune":
        artifacts.append(_write(output_dir / "kakrc", kakoune_rc(command_records)))
        artifacts.append(_write(output_dir / "bin" / "mekong-kakoune", shell_runner(host, command_records)))
    else:
        artifacts.append(_write(output_dir / "repo.json", json.dumps({"repo": "mekong-command-fabric", "versions": [{"version": "0.0.0"}]}, indent=2) + "\n"))
        artifacts.append(_write(output_dir / "mekong.lua", micro_plugin_lua(command_records)))
        artifacts.append(_write(output_dir / "bin" / "mekong-micro", shell_runner(host, command_records)))

    for runner in (output_dir / "bin").glob("mekong-*") if (output_dir / "bin").exists() else []:
        runner.chmod(runner.stat().st_mode | 0o111)

    return {
        "schema": f"mekong.command_fabric.{host.replace('-', '_')}_package.v1",
        "host": host,
        "output_dir": output_dir.as_posix(),
        "command_count": len(command_records),
        "artifact_count": len(artifacts),
        "artifacts": [artifact.__dict__ for artifact in artifacts],
    }


__all__ = [
    "LightweightEditorArtifact",
    "LightweightEditorHost",
    "kakoune_rc",
    "lapce_plugin_toml",
    "materialize_lightweight_editor_package",
    "micro_plugin_lua",
    "nova_extension_js",
    "shell_runner",
]
