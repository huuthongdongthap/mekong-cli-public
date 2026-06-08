"""Tests for the Binh Phap solo-company operating doctrine."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from src.binh_phap.operating_system import (
    BinhPhapOperatingSystem,
    validate_doctrine,
)
from src.cli.app_setup import build_app


runner = CliRunner()


def test_default_doctrine_has_all_13_chapters() -> None:
    doctrine = BinhPhapOperatingSystem.load()

    assert doctrine.schema == "mekong.binh_phap_os.v1"
    assert doctrine.chapter_ids() == set(range(1, 14))
    assert {"ceo", "ae", "pm", "eng", "ops"} == doctrine.agent_ids()


def test_default_doctrine_validates_against_registry_and_sops() -> None:
    result = validate_doctrine()

    assert result.valid is True
    assert result.errors == []


def test_validation_reports_missing_chapter(tmp_path: Path) -> None:
    source = BinhPhapOperatingSystem.load()
    data = {
        "schema": source.schema,
        "version": source.version,
        "mission": source.mission,
        "layers": source.layers,
        "chapters": source.chapters[:-1],
    }
    doctrine_path = tmp_path / "bad-doctrine.json"
    doctrine_path.write_text(json.dumps(data), encoding="utf-8")
    doctrine = BinhPhapOperatingSystem.load(doctrine_path)

    result = validate_doctrine(doctrine)

    assert result.valid is False
    assert "Missing chapters" in result.errors[0]


def test_binh_phap_doctrine_cli_json() -> None:
    result = runner.invoke(build_app(), ["binh-phap", "doctrine", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload["schema"] == "mekong.binh_phap_os.v1"
    assert payload["valid"] is True


def test_binh_phap_dna_cli_feature_gate_blocks_unknown_feature() -> None:
    result = runner.invoke(
        build_app(),
        ["binh-phap", "dna", "--feature", "private-local-updater"],
    )

    assert result.exit_code == 2
    assert "allowed=False" in result.output


def test_binh_phap_dna_cli_feature_gate_allows_declared_feature() -> None:
    result = runner.invoke(
        build_app(),
        ["binh-phap", "dna", "--feature", "cook-auto-parallel"],
    )

    assert result.exit_code == 0
    assert "allowed=True" in result.output
