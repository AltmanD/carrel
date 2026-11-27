from pathlib import Path

import pytest

from carrel.coverage import missing_capabilities, paper_coverage
from carrel.profile import PRESETS
from carrel.store.paths import atomic_write_json, paper_dir, read_json
from carrel.translation_repair import audit_library, repair_library


def test_repair_preserves_existing_blocks_and_never_reparses(config, db, pipeline_factory, sample_pdf):
    pipeline = pipeline_factory()
    pid = pipeline.process(str(sample_pdf), profile="full")
    base = paper_dir(config.data_dir, pid)
    saved = read_json(base / "translation/introduction.json")
    ids = list(saved["translations"])
    original = dict(saved["translations"])
    del saved["translations"][ids[-1]]
    atomic_write_json(base / "translation/introduction.json", saved)
    summary = (base / "summary.json").read_bytes()
    error = {"code": "translate_empty", "message": "previous translation failed"}
    atomic_write_json(base / "error.json", error)
    assert audit_library(config.data_dir)["affected"] == 1
    parser_calls = pipeline.parser.calls
    before = len(pipeline.backend.calls)
    result = repair_library(config, pipeline=pipeline, workers=1)
    assert result["counts"] == {"repaired": 1}
    assert pipeline.parser.calls == parser_calls
    assert {c["task"] for c in pipeline.backend.calls[before:]} <= {"translate", "repair", "term_review"}
    assert read_json(base / "translation/introduction.json")["translations"] == original
    assert (base / "summary.json").read_bytes() == summary
    backup = paper_dir(Path(result["backup"]), pid)
    assert read_json(backup / "translation/introduction.json") == saved
    assert read_json(backup / "error.json") == error
    assert not (base / "error.json").exists()
    assert audit_library(config.data_dir)["affected"] == 0
    assert not missing_capabilities(PRESETS["full"], paper_coverage(base))
    before = len(pipeline.backend.calls)
    repair_library(config, pipeline=pipeline, resume=result["backup"], workers=1)
    assert len(pipeline.backend.calls) == before


def test_translation_cli_reports_missing_database_without_traceback(tmp_path, capsys):
    from carrel.cli import main

    assert main(["--data-dir", str(tmp_path), "translations"]) == 2
    assert "unable to open database file" in capsys.readouterr().err
    assert not (tmp_path / "app.db").exists()


@pytest.mark.parametrize("counts,code", [
    ({"repaired": 2}, 0), ({}, 0),
    ({"failed": 1}, 2), ({"partial": 1}, 2),
    ({"conflict": 1}, 2), ({"review": 1}, 2),
])
def test_translation_cli_returns_failure_for_unresolved_repairs(tmp_path, monkeypatch, capsys, counts, code):
    from carrel.cli import main

    monkeypatch.setattr("carrel.translation_repair.repair_library", lambda *args, **kwargs: {"counts": counts})
    assert main(["--data-dir", str(tmp_path), "translations", "--repair"]) == code
    assert "counts" in capsys.readouterr().out


def test_legacy_artifacts_are_reported_without_overwriting(config, pipeline_factory, sample_pdf):
    pipeline = pipeline_factory()
    pid = pipeline.process(str(sample_pdf), profile="full")
    base = paper_dir(config.data_dir, pid)
    saved = read_json(base / "translation/abstract.json")
    del saved["doc_fingerprint"]
    atomic_write_json(base / "translation/abstract.json", saved)
    assert not audit_library(config.data_dir)["items"][0]["repairable"]
    before = len(pipeline.backend.calls)
    result = repair_library(config, pipeline=pipeline, workers=1)
    assert result["counts"] == {"review": 1}
    assert read_json(base / "translation/abstract.json") == saved
    assert len(pipeline.backend.calls) == before
