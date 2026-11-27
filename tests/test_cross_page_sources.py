"""MinerU merged paragraphs retain their physical PDF page membership."""
from carrel.models import Block, DocModel
from carrel.parse.base import attach_cross_page_sources, page_count


def test_cross_page_layout_keeps_text_identity_and_cached_translations_valid():
    first = 'Comprehensive experiments show improved model performance on all tasks.'
    second = 'The second page continues the same paragraph with additional results.'
    block = Block('p2-b6', 2, 'text', first + ' ' + second)
    doc = DocModel('mineru', 3, [block])
    fingerprint = doc.fingerprint()
    layout = {'pdf_info': [{'page_idx': 1, 'para_blocks': [{'lines': [
        {'spans': [{'content': first}]},
        {'spans': [{'content': second, 'cross_page': True}]},
    ]}]}]}
    assert attach_cross_page_sources(doc.blocks, layout) == 1
    assert block.pages == [2, 3]
    assert doc.fingerprint() == fingerprint
    assert page_count(doc.blocks) == 3
    assert DocModel.from_dict(doc.to_dict()).blocks[0].pages == [2, 3]


def test_ambiguous_or_missing_layout_does_not_guess_another_page():
    text = 'A sufficiently long first paragraph contains evidence on the source page.'
    tail = 'The continuation also contains enough words to uniquely identify it.'
    blocks = [Block('a', 2, 'text', text + tail), Block('b', 2, 'text', text + tail)]
    layout = {'pdf_info': [{'page_idx': 1, 'para_blocks': [{'lines': [
        {'spans': [{'content': text}, {'content': tail, 'cross_page': True}]},
    ]}]}]}
    assert attach_cross_page_sources(blocks, layout) == 0
    assert attach_cross_page_sources(blocks, {}) == 0
    assert all(not block.pages for block in blocks)


def test_library_page_migration_is_idempotent_and_preserves_artifacts(tmp_path):
    from carrel.parse.migration import repair_library_pages
    from carrel.store.paths import atomic_write_json, read_json

    base = tmp_path / "papers" / "old-paper"
    first = "The original paragraph starts on the first physical page of this paper."
    tail = "Its remaining sentences continue on the following physical page."
    doc = DocModel("mineru", 2, [Block("b", 1, "text", first + " " + tail)])
    saved = {**doc.to_dict(), "pdf_sha256": "preserved-sha"}
    atomic_write_json(base / "doc.json", saved)
    atomic_write_json(base / "sections.json", {"sections": [{"block_ids": ["b"], "page_end": 1}]})
    atomic_write_json(base / "translation" / "body.json", {"translations": {"b": "已有译文"}})
    translation = (base / "translation" / "body.json").read_bytes()
    atomic_write_json(base / "parse_raw" / "extracted" / "layout.json", {
        "pdf_info": [{"page_idx": 0, "para_blocks": [{"lines": [{"spans": [
            {"content": first}, {"content": tail, "cross_page": True},
        ]}]}]}],
    })
    assert repair_library_pages(tmp_path) == {"old-paper": 1}
    repaired = read_json(base / "doc.json")
    assert repaired["pdf_sha256"] == "preserved-sha"
    assert repaired["blocks"][0]["pages"] == [1, 2]
    assert DocModel.from_dict(repaired).fingerprint() == doc.fingerprint()
    assert read_json(base / "sections.json")["sections"][0]["page_end"] == 2
    assert (base / "translation" / "body.json").read_bytes() == translation
    assert repair_library_pages(tmp_path) == {}
