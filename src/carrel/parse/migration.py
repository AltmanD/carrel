"""Upgrade cached source-page metadata without invalidating paid artifacts."""
from pathlib import Path

from carrel.models import DocModel
from carrel.parse.base import attach_cross_page_sources, page_count
from carrel.store.paths import atomic_write_json, read_json


def repair_saved_pages(base: Path) -> int:
    saved = read_json(base / "doc.json", {})
    if not isinstance(saved, dict) or not saved.get("blocks"):
        return 0
    doc = DocModel.from_dict(saved)
    before = {block.id: list(block.pages) for block in doc.blocks}
    for path in sorted((base / "parse_raw" / "extracted").rglob("layout.json")):
        layout = read_json(path, {})
        if isinstance(layout, dict):
            attach_cross_page_sources(doc.blocks, layout)
    changed = sum(block.pages != before[block.id] for block in doc.blocks)
    if changed:
        saved["blocks"] = [block.to_dict() for block in doc.blocks]
        saved["pages"] = max(doc.pages, page_count(doc.blocks))
        atomic_write_json(base / "doc.json", saved)
        sections = read_json(base / "sections.json", {})
        if isinstance(sections, dict):
            by_id = doc.blocks_by_id()
            for section in sections.get("sections", []):
                pages = [page for bid in section.get("block_ids", []) if bid in by_id
                         for page in [by_id[bid].page, *by_id[bid].pages]]
                if pages:
                    section["page_end"] = max(pages)
            atomic_write_json(base / "sections.json", sections)
    return changed


def repair_library_pages(data_dir: Path) -> dict[str, int]:
    """Only local metadata is repaired; no model or parser requests are made."""
    repaired = {}
    for path in sorted((data_dir / "papers").glob("*/doc.json")):
        changed = repair_saved_pages(path.parent)
        if changed:
            repaired[path.parent.name] = changed
    return repaired
