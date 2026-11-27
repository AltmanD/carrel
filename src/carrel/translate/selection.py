"""Shared chapter selection and cache validity for translation and library repair."""
from carrel.profile import selected_section
from carrel.translate.translator import SKIP_TYPES


def translation_jobs(sections, by_id, scope):
    jobs = []
    used = set()
    for section in sections:
        if not selected_section(section, "all", translation=True):
            continue
        blocks = [{"id": b.id, "text": b.text, "type": b.type}
                  for bid in section["block_ids"] if (b := by_id.get(bid)) is not None]
        if not blocks:
            continue
        kind = section["kind"]
        key = kind
        suffix = 2
        while key in used:
            key = f"{kind}-{suffix}"
            suffix += 1
        used.add(key)
        if selected_section(section, scope, translation=True, sections=sections):
            jobs.append((key, kind, section.get("title") or "", blocks))
    return jobs


def reusable_translation(saved, title, blocks, fingerprint):
    return (isinstance(saved, dict) and saved.get("doc_fingerprint") == fingerprint
            and str(saved.get("title") or "").strip() == title.strip()
            and isinstance(saved.get("translations"), dict)
            and all(isinstance(saved["translations"].get(b["id"]), str)
                    and saved["translations"][b["id"]].strip()
                    for b in blocks if b["type"] not in SKIP_TYPES))
