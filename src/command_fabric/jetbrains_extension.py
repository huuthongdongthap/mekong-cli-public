"""Generate JetBrains plugin scaffolds from command fabric records."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.command_fabric.catalog import CommandRecord, build_command_catalog
from src.command_fabric.ide_build_plan import materialize_ide_build_plan


@dataclass(frozen=True)
class JetBrainsExtensionArtifact:
    """One generated JetBrains plugin file."""

    name: str
    path: str
    command_count: int


def _action_id(record: CommandRecord) -> str:
    normalized = "".join(part.title() for part in record.name.replace("_", "-").split("-"))
    return f"Mekong{normalized}Action"


def _escape_xml(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace('"', "&quot;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _escape_kotlin(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def plugin_xml(records: list[CommandRecord]) -> str:
    """Return a JetBrains plugin descriptor with generated command actions."""
    actions = "\n".join(
        (
            f'    <action id="{_action_id(record)}" '
            f'class="com.mekong.commandfabric.MekongCommandAction" '
            f'text="Mekong: {_escape_xml(record.name)}" '
            f'description="{_escape_xml(record.description or record.name)}">'
            f'\n      <add-to-group group-id="ToolsMenu" anchor="last"/>'
            f"\n    </action>"
        )
        for record in records
    )
    return f"""<idea-plugin>
  <id>com.mekong.commandfabric</id>
  <name>Mekong Command Fabric</name>
  <vendor>Mekong</vendor>
  <description>Portable Mekong commands generated from command fabric.</description>
  <depends>com.intellij.modules.platform</depends>
  <actions>
{actions}
  </actions>
</idea-plugin>
"""


def build_gradle_kts() -> str:
    """Return a minimal Gradle build for a JetBrains Platform plugin."""
    return """plugins {
    id("org.jetbrains.intellij") version "1.17.4"
    kotlin("jvm") version "1.9.24"
}

group = "com.mekong"
version = "0.0.0"

repositories {
    mavenCentral()
}

intellij {
    version.set("2024.1")
    type.set("IC")
}

kotlin {
    jvmToolchain(17)
}
"""


def action_kt(records: list[CommandRecord]) -> str:
    """Return a generic JetBrains action class backed by command metadata."""
    entries = ",\n".join(
        (
            f'            "{_action_id(record)}" to MekongCommand('
            f'"{_escape_kotlin(record.name)}", '
            f'"{_escape_kotlin(record.execution)}", '
            f'"{_escape_kotlin(record.argument_hint)}")'
        )
        for record in records
    )
    return f"""package com.mekong.commandfabric

import com.intellij.openapi.actionSystem.AnAction
import com.intellij.openapi.actionSystem.AnActionEvent
import com.intellij.openapi.actionSystem.ActionManager
import com.intellij.openapi.ui.Messages
import com.intellij.execution.configurations.GeneralCommandLine
import com.intellij.execution.process.OSProcessHandler
import com.intellij.execution.process.ProcessTerminatedListener
import com.intellij.execution.ui.RunContentExecutor

data class MekongCommand(
    val name: String,
    val execution: String,
    val argumentHint: String,
)

class MekongCommandAction : AnAction() {{
    override fun actionPerformed(event: AnActionEvent) {{
        val actionId = ActionManager.getInstance().getId(this) ?: return
        val command = COMMANDS[actionId] ?: return
        val args = Messages.showInputDialog(
            event.project,
            command.argumentHint.ifBlank {{ "Optional arguments" }},
            "Mekong: ${{command.name}}",
            Messages.getQuestionIcon(),
        ) ?: ""
        val invocation = if (command.execution.contains("$" + "ARGUMENTS")) {{
            command.execution.replace("$" + "ARGUMENTS", args)
        }} else {{
            listOf(command.execution, args).filter {{ it.isNotBlank() }}.joinToString(" ")
        }}
        val project = event.project ?: return
        val commandLine = GeneralCommandLine("/bin/sh", "-lc", invocation)
            .withWorkDirectory(project.basePath)
        val handler = OSProcessHandler(commandLine)
        ProcessTerminatedListener.attach(handler)
        RunContentExecutor(project, handler)
            .withTitle("Mekong: ${{command.name}}")
            .run()
    }}

    companion object {{
        private val COMMANDS: Map<String, MekongCommand> = mapOf(
{entries}
        )
    }}
}}
"""


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def materialize_jetbrains_extension(
    output_dir: Path,
    records: list[CommandRecord] | None = None,
) -> dict[str, object]:
    """Write a JetBrains plugin scaffold generated from command fabric."""
    command_records = records if records is not None else build_command_catalog()
    root = output_dir / "jetbrains"
    plugin_path = root / "src" / "main" / "resources" / "META-INF" / "plugin.xml"
    gradle_path = root / "build.gradle.kts"
    action_path = root / "src" / "main" / "kotlin" / "com" / "mekong" / "commandfabric" / "MekongCommandAction.kt"

    _write(plugin_path, plugin_xml(command_records))
    _write(gradle_path, build_gradle_kts())
    _write(action_path, action_kt(command_records))

    artifacts = [
        JetBrainsExtensionArtifact("plugin", plugin_path.as_posix(), len(command_records)),
        JetBrainsExtensionArtifact("gradle", gradle_path.as_posix(), len(command_records)),
        JetBrainsExtensionArtifact("action", action_path.as_posix(), len(command_records)),
    ]
    artifacts.extend(
        JetBrainsExtensionArtifact(artifact.name, artifact.path, len(command_records))
        for artifact in materialize_ide_build_plan(root, "jetbrains")
    )
    return {
        "schema": "mekong.command_fabric.ide_extension.jetbrains.v1",
        "host": "jetbrains",
        "command_count": len(command_records),
        "artifacts": [artifact.__dict__ for artifact in artifacts],
    }


__all__ = [
    "JetBrainsExtensionArtifact",
    "action_kt",
    "build_gradle_kts",
    "materialize_jetbrains_extension",
    "plugin_xml",
]
