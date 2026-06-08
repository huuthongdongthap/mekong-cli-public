"""Generate a Visual Studio VSIX scaffold from command fabric records."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from src.command_fabric.adapters import export_adapter_manifest
from src.command_fabric.catalog import CommandRecord, build_command_catalog, export_command_catalog


@dataclass(frozen=True)
class VisualStudioPackageArtifact:
    """One generated Visual Studio package artifact."""

    name: str
    path: str


def _escape_xml(value: str) -> str:
    return value.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def _escape_csharp(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def vsix_manifest() -> str:
    """Return a minimal VSIX manifest."""
    return """<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata>
    <Identity Id="Mekong.CommandFabric.VisualStudio" Version="0.0.0" Language="en-US" Publisher="Mekong" />
    <DisplayName>Mekong Command Fabric</DisplayName>
    <Description xml:space="preserve">Visual Studio command bridge generated from Mekong command fabric.</Description>
  </Metadata>
  <Installation>
    <InstallationTarget Id="Microsoft.VisualStudio.Community" Version="[17.0,18.0)" />
  </Installation>
  <Prerequisites>
    <Prerequisite Id="Microsoft.VisualStudio.Component.CoreEditor" Version="[17.0,18.0)" DisplayName="Visual Studio core editor" />
  </Prerequisites>
  <Assets>
    <Asset Type="Microsoft.VisualStudio.VsPackage" Path="MekongCommandFabric.pkgdef" />
  </Assets>
</PackageManifest>
"""


def csproj() -> str:
    """Return a minimal SDK-style C# project."""
    return """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net472</TargetFramework>
    <LangVersion>latest</LangVersion>
    <GeneratePkgDefFile>true</GeneratePkgDefFile>
    <IncludeAssemblyInVSIXContainer>true</IncludeAssemblyInVSIXContainer>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.VisualStudio.SDK" Version="17.9.37000" PrivateAssets="all" />
  </ItemGroup>
</Project>
"""


def package_cs(records: list[CommandRecord]) -> str:
    """Return a Visual Studio package entrypoint with generated command metadata."""
    entries = ",\n".join(
        f'            ["{record.name}"] = "{_escape_csharp(record.execution)}"' for record in records
    )
    return f"""using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using Microsoft.VisualStudio.Shell;

namespace Mekong.CommandFabric.VisualStudio
{{
    [PackageRegistration(UseManagedResourcesOnly = true, AllowsBackgroundLoading = true)]
    [Guid("f866a992-28d3-44f3-9a66-6d3c63f7b381")]
    public sealed class MekongCommandFabricPackage : AsyncPackage
    {{
        internal static readonly IReadOnlyDictionary<string, string> Commands = new Dictionary<string, string>
        {{
{entries}
        }};

        protected override async System.Threading.Tasks.Task InitializeAsync(
            CancellationToken cancellationToken,
            IProgress<ServiceProgressData> progress)
        {{
            await JoinableTaskFactory.SwitchToMainThreadAsync(cancellationToken);
        }}

        internal static void Run(string name, string args)
        {{
            if (!Commands.TryGetValue(name, out var execution))
            {{
                throw new ArgumentException("Unknown Mekong command: " + name);
            }}
            var argv = BuildArgv(execution, SplitArgs(args ?? string.Empty));
            if (argv.Count == 0)
            {{
                throw new ArgumentException("Empty Mekong command invocation");
            }}
            var start = new ProcessStartInfo(argv[0])
            {{
                UseShellExecute = false,
                Arguments = string.Join(" ", argv.Skip(1).Select(QuoteArg)),
            }};
            Process.Start(start);
        }}

        private static IReadOnlyList<string> BuildArgv(string execution, IReadOnlyList<string> args)
        {{
            var argv = new List<string>();
            var usedPlaceholder = false;
            foreach (var part in SplitArgs(execution))
            {{
                if (part == "$ARGUMENTS")
                {{
                    argv.AddRange(args);
                    usedPlaceholder = true;
                }}
                else
                {{
                    argv.Add(part);
                }}
            }}
            if (!usedPlaceholder)
            {{
                argv.AddRange(args);
            }}
            return argv;
        }}

        private static IReadOnlyList<string> SplitArgs(string value)
        {{
            var args = new List<string>();
            var current = new System.Text.StringBuilder();
            var inQuote = false;
            foreach (var ch in value)
            {{
                if (ch == '"')
                {{
                    inQuote = !inQuote;
                }}
                else if (char.IsWhiteSpace(ch) && !inQuote)
                {{
                    if (current.Length > 0)
                    {{
                        args.Add(current.ToString());
                        current.Clear();
                    }}
                }}
                else
                {{
                    current.Append(ch);
                }}
            }}
            if (current.Length > 0)
            {{
                args.Add(current.ToString());
            }}
            return args;
        }}

        private static string QuoteArg(string value)
        {{
            if (value.Length == 0 || value.Any(char.IsWhiteSpace) || value.Contains("\\""))
            {{
                return "\\"" + value.Replace("\\\\", "\\\\\\\\").Replace("\\"", "\\\\\\"") + "\\"";
            }}
            return value;
        }}
    }}
}}
"""


def _write(path: Path, content: str) -> VisualStudioPackageArtifact:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return VisualStudioPackageArtifact(path.name, path.as_posix())


def materialize_visual_studio_package(
    output_dir: Path,
    records: list[CommandRecord] | None = None,
) -> dict[str, object]:
    """Write a Visual Studio VSIX scaffold."""
    command_records = records if records is not None else build_command_catalog()
    artifacts = [
        _write(output_dir / "source.extension.vsixmanifest", vsix_manifest()),
        _write(output_dir / "Mekong.CommandFabric.VisualStudio.csproj", csproj()),
        _write(output_dir / "MekongCommandFabricPackage.cs", package_cs(command_records)),
        _write(output_dir / "data" / "canonical.json", json.dumps(export_command_catalog(command_records), indent=2) + "\n"),
        _write(output_dir / "data" / "visual-studio.json", json.dumps(export_adapter_manifest("visual-studio", command_records), indent=2) + "\n"),
        _write(output_dir / "README.md", "# Mekong Visual Studio\n\nVisual Studio VSIX scaffold generated from Mekong command fabric.\n"),
        _write(output_dir / "BUILD.md", "# Build\n\nBuild with MSBuild or Visual Studio VSIX tooling on Windows.\n"),
    ]
    return {
        "schema": "mekong.command_fabric.visual_studio_package.v1",
        "output_dir": output_dir.as_posix(),
        "command_count": len(command_records),
        "artifact_count": len(artifacts),
        "artifacts": [artifact.__dict__ for artifact in artifacts],
    }


__all__ = ["VisualStudioPackageArtifact", "csproj", "materialize_visual_studio_package", "package_cs", "vsix_manifest"]
