"""Audit and resume missing translations without re-parsing or rebuilding notes."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import fields
from datetime import datetime
from pathlib import Path
import shutil
import sqlite3

from carrel.coverage import paper_coverage, missing_capabilities
from carrel.models import DocModel, PaperMeta
from carrel.profile import stored_profile
from carrel.runtime.context import RunContext
from carrel.store.paths import acquire_lock, release_lock, atomic_write_json, paper_dir, read_json
from carrel.translate.selection import translation_jobs, reusable_translation
from carrel.translate.translator import SKIP_TYPES


def audit_library(data_dir: Path, paper_ids=()) -> dict:
    data_dir = Path(data_dir).resolve()
    with sqlite3.connect((data_dir / "app.db").as_uri() + "?mode=ro", uri=True) as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(row) for row in conn.execute("SELECT * FROM papers ORDER BY id")]
    selected = set(paper_ids)
    if selected - {row["id"] for row in rows}:
        raise ValueError("论文不存在：" + ", ".join(sorted(selected - {row["id"] for row in rows})))
    items = []
    for row in rows:
        if selected and row["id"] not in selected:
            continue
        profile = stored_profile(row)
        if not profile.translate:
            continue
        base = paper_dir(data_dir, row["id"])
        saved = read_json(base / "doc.json", {})
        if not isinstance(saved, dict) or not saved.get("blocks"):
            continue
        doc = DocModel.from_dict(saved)
        fingerprint = doc.fingerprint()
        sections = read_json(base / "sections.json", {}).get("sections", [])
        missing = []
        for key, kind, title, blocks in translation_jobs(sections, doc.blocks_by_id(), profile.extract):
            part = read_json(base / "translation" / f"{key}.json", {})
            if reusable_translation(part, title, blocks, fingerprint):
                continue
            cached = part.get("translations", {}) if isinstance(part, dict) else {}
            valid = isinstance(part, dict) and part.get("doc_fingerprint") == fingerprint and part.get("title", "").strip() == title.strip()
            missing.append({"key": key, "kind": kind, "title": title,
                            "missing_blocks": sum(b["type"] not in SKIP_TYPES and not (valid and cached.get(b["id"])) for b in blocks),
                            "legacy": bool(cached) and not part.get("doc_fingerprint")})
        if missing:
            items.append({"paper_id": row["id"], "title": row["title"], "old_status": row["status"],
                          "doc_fingerprint": fingerprint, "missing_sections": missing,
                          "repairable": not any(s["legacy"] for s in missing)})
    return {"papers": len(rows), "affected": len(items),
            "sections": sum(len(i["missing_sections"]) for i in items), "items": items}


def repair_library(config, *, paper_ids=(), resume=None, workers=3, pipeline=None, progress=None):
    from carrel.pipeline import Pipeline
    from carrel.parse.migration import repair_library_pages
    from carrel.store.db import Database

    if not 1 <= workers <= 8:
        raise ValueError("workers must be 1..8")
    data_dir = Path(config.data_dir).resolve()
    lock = acquire_lock(data_dir)
    if lock is None:
        raise ValueError("论文库正在使用，请先停止 Carrel 服务；只读审计可在服务运行时执行。")
    db = None
    worker = None
    try:
        if resume:
            backup = Path(resume).resolve()
            report = read_json(backup / "report.json", None, strict=True)
            if not isinstance(report, dict) or report.get("data_dir") != str(data_dir) or not (backup / "app.db").is_file():
                raise ValueError("恢复报告不属于当前论文库，或缺少备份")
            if paper_ids:
                raise ValueError("恢复时不能同时指定论文范围")
            for item in report["items"]:
                if item["outcome"] in ("failed", "partial", "running"):
                    item["outcome"] = "pending"
        else:
            audit = audit_library(data_dir, paper_ids)
            backup = data_dir / "_backup" / ("translations-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
            backup.mkdir(parents=True)
            with sqlite3.connect((data_dir / "app.db").as_uri() + "?mode=ro", uri=True) as source:
                with sqlite3.connect(backup / "app.db") as destination:
                    source.backup(destination)
            report = {"data_dir": str(data_dir), "backup": str(backup),
                      "items": [dict(item, outcome="pending" if item["repairable"] else "review") for item in audit["items"]]}
            for item in report["items"]:
                base = paper_dir(data_dir, item["paper_id"])
                for name in ("translation", "glossary.json", "translate_warnings.json", "progress_meta.json", "error.json"):
                    path = base / name
                    target = backup / path.relative_to(data_dir)
                    if path.is_dir():
                        shutil.copytree(path, target)
                    elif path.is_file():
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(path, target)
        atomic_write_json(backup / "report.json", report)
        if progress:
            progress(report)
        repair_library_pages(data_dir)
        db = pipeline.db if pipeline is not None else Database(data_dir / "app.db")
        worker = pipeline or Pipeline(config, db)

        def repair(item):
            pid = item["paper_id"]
            base = paper_dir(data_dir, pid)
            doc = DocModel.from_dict(read_json(base / "doc.json"))
            if doc.fingerprint() != item["doc_fingerprint"]:
                return {"outcome": "conflict", "error": "原文已改变，请重新审计"}
            row = db.get_paper(pid)
            previous = row["status"]
            if previous in ("queued", "running", "parsing", "structuring", "translating", "classifying", "relating"):
                return {"outcome": "conflict", "error": "论文有未完成任务"}
            meta = PaperMeta(**{f.name: row[f.name] for f in fields(PaperMeta) if f.name in row})
            ctx = RunContext(profile=stored_profile(row), doc_fingerprint=doc.fingerprint())
            try:
                worker._stage_translate(pid, meta, doc, None, ctx)
                missing = missing_capabilities(ctx.profile, paper_coverage(base))
                final = "partial" if missing - {"relations"} else ("ready_with_warning" if missing or previous == "ready_with_warning" else "ready")
                # An unrelated previous failure must keep its diagnostic.
                error = read_json(base / "error.json", {})
                if previous == "failed" and not str(error.get("code", "")).startswith("translate"):
                    final = previous
                elif "translated" not in missing and str(error.get("code", "")).startswith("translate"):
                    (base / "error.json").unlink(missing_ok=True)
                db.set_status(pid, final)
                return {"outcome": "partial" if "translated" in missing else "repaired",
                        "remaining": sorted(missing), "status": final}
            except Exception as exc:
                db.set_status(pid, previous)
                return {"outcome": "failed", "error_code": getattr(exc, "code", type(exc).__name__), "error": str(exc)[:500]}

        pending = [item for item in report["items"] if item["outcome"] == "pending"]
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(repair, item): item for item in pending}
            for future in as_completed(futures):
                item = futures[future]
                try:
                    item.update(future.result())
                except Exception as exc:
                    item.update(outcome="failed", error_code=type(exc).__name__, error=str(exc)[:500])
                atomic_write_json(backup / "report.json", report)
                if progress:
                    progress(report)
        report["counts"] = {status: sum(i["outcome"] == status for i in report["items"])
                            for status in sorted({i["outcome"] for i in report["items"]})}
        atomic_write_json(backup / "report.json", report)
        return report
    finally:
        if pipeline is None and worker is not None:
            worker.runtime.stop_event.set()
        if db and pipeline is None:
            db.close()
        release_lock(lock)
