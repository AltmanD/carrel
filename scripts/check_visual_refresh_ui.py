"""Offline visual and interaction regression for the academic desk presentation.

Builds a temporary synthetic library, mocks model services and blocks external
browser requests. Screenshots are actual project pages, not a static prototype.
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import expect, sync_playwright
from pypdf import PdfWriter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from carrel.config import AppConfig
from carrel.graph.build import _paper_node
from carrel.graph.model import Edge, Graph
from carrel.pipeline import Pipeline
from carrel.store.db import Database
from carrel.store.paths import atomic_write_json, paper_dir
from carrel.titles import _new_record
from carrel.web.app import create_app
from tests.conftest import FakeBackend, FakeParser, FakeRelations


def fixture(root):
    config = AppConfig(data_dir=root)
    db = Database(root / "app.db")
    pdf = root / "sample.pdf"
    writer = PdfWriter()
    for _ in range(3):
        writer.add_blank_page(width=595, height=842)
    writer.write(pdf)
    pid = Pipeline(
        config,
        db,
        parser=FakeParser(),
        backend=FakeBackend(),
        relations=FakeRelations(),
    ).process(str(pdf), profile="full")
    db.execute(
        "UPDATE papers SET title_zh=?, title=?, year=?, authors=? WHERE id=?",
        (
            "自我改进的智能体编排：从手工设计走向自博弈",
            "Recursive Self-Improvement for Agent Orchestration",
            2026,
            json.dumps(["L. Chen", "Y. Wang", "M. Zhang"]),
            pid,
        ),
    )
    atomic_write_json(
        paper_dir(root, pid) / "title.json",
        _new_record(
            "Recursive Self-Improvement for Agent Orchestration",
            "自我改进的智能体编排：从手工设计走向自博弈",
            origin="human",
        ),
    )
    db.create_job("review-job", pid, "translate", "2026-11-30T10:15:00")
    db.finish_job("review-job", "succeeded", "2026-11-30T10:17:24")
    for i in range(8):
        db.upsert_paper(
            {
                "id": f"p{i:02}",
                "title": f"Signal Method {i:02}: Reliable Research with Long Context",
                "title_zh": [
                    "长上下文中的结构化记忆与推理",
                    "高效注意力：降低长序列训练的计算成本",
                    "语言模型的验证与推理路径",
                ][i % 3],
                "authors": ["S. Li", "A. Smith"],
                "year": 2024 + i % 3,
                "abstract": "通过结构化记忆与逐步验证，研究模型在长上下文中的可靠性、计算效率和泛化表现。",
                "status": "indexed",
                "discipline": "人工智能" if i < 6 else "机器人",
                "field": "智能体" if i < 3 else "推理" if i < 6 else "控制",
            }
        )
        db.replace_tags(f"p{i:02}", [{"tag": "长上下文" if i % 2 else "强化学习"}])
    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO collections(id,name,note,sort,created_at) VALUES(?,?,?,?,?)",
            ("reading", "本周阅读", "智能体、推理与长上下文", 0, "now"),
        )
        conn.executemany(
            "INSERT INTO paper_collections(paper_id,collection_id) VALUES(?,?)",
            [(f"p{i:02}", "reading") for i in range(6)] + [(pid, "reading")],
        )
    db.replace_relations("p00", "cites", [{"dst_id": "p01"}, {"dst_id": "p02"}])
    db.replace_relations(
        pid,
        "cites",
        [{"dst_id": "p01", "dst_title": "Reliable Research with Long Context"}],
    )
    db.record_run(
        {
            "id": "review-run",
            "paper_id": pid,
            "task": "summarize",
            "status": "ok",
            "provider": "fixture",
            "model": "local-fixture",
            "tokens_in": 4200,
            "tokens_out": 1800,
            "duration_ms": 15200,
            "qa_ok": 1,
            "trace_dir": str(paper_dir(root, pid) / "runs" / "review-run"),
        }
    )
    atomic_write_json(
        paper_dir(root, pid) / "runs" / "review-run" / "trace.json",
        {
            "request": {
                "system": "Summarize the paper.",
                "user": "Synthetic paper content.",
            },
            "response_text": "A deterministic local summary.",
            "response": {"summary": "fixture"},
        },
    )
    app = create_app(config, db)
    app.state.jobs.submit = lambda *args, **kwargs: (_ for _ in ()).throw(
        AssertionError("Real job forbidden")
    )
    nodes = [_paper_node(db.get_paper(f"p{i:02}"), "") for i in range(6)]
    tree = Graph(
        scope="motivation_tree",
        nodes=nodes,
        edges=[
            Edge(nodes[i].id, nodes[i + 1].id, "motivation", basis="semantic")
            for i in range(5)
        ],
    )
    app.state.graphs.motivation_tree = lambda: tree
    return app, db, pid


def audit(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (
        page.url
    )
    clipped = page.evaluate("""() => [...document.querySelectorAll('button, .btn')]
      .filter(el => el.getClientRects().length && el.scrollWidth > el.clientWidth + 2)
      .map(el => el.outerHTML)""")
    assert not clipped, (page.url, clipped)
    overlap = page.evaluate("""() => [...document.querySelectorAll('.katex-html')].some(el => {
      const tag = el.querySelector(':scope > .katex-tag');
      return tag && el.getBoundingClientRect().width &&
        [...el.querySelectorAll(':scope > .katex-base')].some(base =>
          base.getBoundingClientRect().right > tag.getBoundingClientRect().left - 8);
    })""")
    assert not overlap, "Equation number overlaps formula"
    broken = page.evaluate(r"""() => [...document.querySelectorAll('[aria-describedby]')]
      .flatMap(el => el.getAttribute('aria-describedby').split(/\s+/))
      .filter(id => id && !document.getElementById(id))""")
    assert not broken, (page.url, broken)


def check_import(page, base):
    candidate = {
        "input": "https://arxiv.org/abs/2501.99999",
        "paper_id": "arxiv:2501.99999",
        "title": "Local import fixture",
        "kind": "arxiv",
        "title_status": "found",
        "existing": False,
    }
    page.route(
        "**/api/import/preview",
        lambda route: route.fulfill(json={"papers": [candidate]}),
    )
    submissions = []

    def submit(route):
        submissions.append(route.request.post_data_json)
        route.fulfill(json={"jobs": [{"paper_id": candidate["paper_id"]}]})

    page.route("**/api/import/batch", submit)
    page.goto(base + "/import")
    page.locator("[data-depth=notes]").click()
    page.locator(".processing-advanced > summary").click()
    page.locator("[data-option=translate]").check()
    page.locator("#paper-input").fill(candidate["input"])
    expected_profile = page.evaluate(
        'document.getElementById("import-processing").selector.value'
    )
    page.locator("#import-form button[type=submit]").click()
    expect(page.locator("#import-confirm-form")).to_be_visible()
    expect(
        page.locator("[data-processing-slot=review] #import-processing")
    ).to_be_visible()
    page.locator("[data-import-back]").click()
    expect(
        page.locator("[data-processing-slot=source] #import-processing")
    ).to_be_visible()
    expect(page.locator("#paper-input")).to_have_value(candidate["input"])
    assert (
        page.evaluate('document.getElementById("import-processing").selector.value')
        == expected_profile
    )
    page.locator("#import-form button[type=submit]").click()
    page.locator("#import-confirm-form button[type=submit]").click()
    expect(page.locator("[data-import-result]")).to_be_visible()
    assert len(submissions) == 1 and submissions[0]["profile"] == expected_profile
    audit(page)
    page.unroute("**/api/import/preview")
    page.unroute("**/api/import/batch")


def check_library(page, base, pid):
    # Library facets retain filtering and sorting. Long labels can wrap naturally.
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.goto(base + "/?facet=category")
    page.locator(".filter-category > a").first.click()
    expect(page.locator(".filter-category-children")).to_be_visible()
    page.locator("#facet-tab-keyword").click()
    page.locator(".filter-tag").first.click()
    assert "tag=" in page.url
    page.locator("#facet-tab-collection").click()
    expect(page.locator("#facet-collection")).to_be_visible()
    page.goto(base + "/?sort=citations")
    audit(page)
    page.goto(base + "/categories")
    expect(page.locator(".branch[open]")).to_have_count(0)
    branch = page.locator(".branch").first
    branch.locator("summary h2").click()
    expect(branch.locator(".leaves")).to_be_visible()
    branch.locator("summary [data-edit-taxonomy]").click()
    expect(page.locator("#taxonomy-dialog")).to_be_visible()
    page.locator("#taxonomy-dialog [data-close-dialog]").first.click()
    branch.locator("summary").focus()
    page.keyboard.press("Enter")
    expect(branch.locator(".leaves")).to_be_hidden()
    # Title edits and tag undo preserve their existing contracts.
    page.goto(base + f"/papers/{pid}")
    page.locator(".title-editor > summary").click()
    page.locator("[data-title-editor] input").fill("人工确认的论文标题")
    with page.expect_navigation(wait_until="load"):
        page.locator("[data-title-editor] button[type=submit]").click()
    expect(page.locator(".detail-head h1")).to_have_text("人工确认的论文标题")
    page.locator("#new-tag").fill("视觉回归")
    page.locator("#tag-add-form button").click()
    expect(page.locator('[data-tag="视觉回归"]')).to_be_visible()
    page.locator('[data-tag="视觉回归"] [data-remove]').click()
    expect(page.locator('[data-tag="视觉回归"]')).to_have_count(0)
    page.locator(".toast-action").last.click()
    expect(page.locator('[data-tag="视觉回归"]')).to_be_visible()


def check_reader(page, base, output, pid):
    # PDF and translation arrangements stay selectable and persisted.
    page.goto(base + f"/papers/{pid}#pdf")
    page.wait_for_function("window.CarrelReader?.viewer")
    for mode in ("float", "split", "stack"):
        page.locator(f"[data-cmp-mode={mode}]").click()
        expect(page.locator("[data-reader]")).to_have_attribute(
            "data-reader-mode", mode
        )
        audit(page)
    page.locator("[data-cmp-source]").click()
    page.locator("#toc-toggle").click()
    expect(page.locator("#toc-links")).to_be_visible()
    page.locator("#toc-toggle").click()
    page.locator("[data-cmp-mode=split]").click()
    page.locator("#pdf-next").click()
    expect(page.locator("#pdf-page-input")).to_have_value("2")
    page.wait_for_function(
        'document.querySelector("[data-cmp-page]").textContent.includes("2")'
    )
    # A translated paragraph maps back to the same PDF page.
    page.locator(".cmp-row").first.click()
    page.wait_for_function('document.querySelector("#pdf-page-input").value === "1"')
    page.locator("[data-reader-fullscreen]").click()
    expect(page.locator("[data-reader]")).to_have_class("pane reader on is-fullscreen")
    audit(page)
    page.screenshot(animations="disabled", path=output / "reader-fullscreen.png")
    page.locator("[data-reader-fullscreen]").click()
    page.locator(".trans-section h2").first.evaluate(
        '(el)=>el.textContent="长标题与跨语言章节名称 ".repeat(8)'
    )
    page.evaluate("""() => {
      const node=document.createElement('p');node.className='formula-line';
      node.setAttribute('data-math-display','');node.textContent='x_1 + x_2 + x_3 + x_4 + x_5 + x_6 + x_7 + x_8 + x_9 + x_{10} = 0';
      document.querySelector('.translation-article').append(node);renderMath(document.querySelector('.translation-article'));
    }""")
    page.set_viewport_size({"width": 390, "height": 844})
    audit(page)
    page.screenshot(animations="disabled", path=output / "reader-long-mobile.png")
    page.set_viewport_size({"width": 1440, "height": 1000})


def check_graph(page, base, output):
    # Citation expansion and close behavior remain distinct.
    page.goto(base + "/relations")
    page.wait_for_function('CarrelGraph.last?.nodes?.has("paper:p00")')
    page.locator('[data-node-id="paper:p00"]').click()
    expect(page.locator("[data-detail]")).to_be_visible()
    page.wait_for_function(
        'document.querySelector("[data-graph-explorer]").dataset.citationState === "ready"'
    )
    page.wait_for_function('document.querySelector("[data-detail-body] h2")')
    audit(page)
    page.screenshot(animations="disabled", path=output / "graph-detail-desktop.png")
    page.locator("[data-detail-close]").click()
    expect(page.locator("[data-detail]")).to_be_hidden()
    assert page.evaluate("CarrelGraph.last.citationOverlay !== null")
    page.locator("[data-graph-canvas]").click(position={"x": 10, "y": 10})
    page.wait_for_function("!CarrelGraph.last.selected")
    page.locator(".explorer-view-switch [data-view=tree]").click()
    page.wait_for_function(
        'document.querySelector("[data-graph-explorer]").dataset.view === "tree" && document.querySelector("[data-graph-explorer]").getAttribute("aria-busy") === "false"'
    )
    audit(page)
    page.screenshot(animations="disabled", path=output / "graph-tree-desktop.png")
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base + "/relations?view=graph")
    page.wait_for_function('CarrelGraph.last?.nodes?.has("paper:p00")')
    page.locator('[data-node-id="paper:p00"]').click()
    expect(page.locator("[data-detail]")).to_be_visible()
    page.wait_for_function('document.querySelector("[data-detail-body] h2")')
    audit(page)
    page.screenshot(animations="disabled", path=output / "graph-detail-mobile.png")
    # At 200% browser zoom a 1440x1000 window has a 720x500 CSS viewport.
    # Use the equivalent layout viewport; CSS zoom leaves viewport units unchanged.
    page.set_viewport_size({"width": 720, "height": 500})
    page.emulate_media(reduced_motion="reduce")
    page.goto(base + "/settings")
    audit(page)
    page.locator("#provider-add").click()
    page.locator("#provider-form > details > summary").click()
    page.locator("#provider-form .field-help > summary").first.click()
    audit(page)
    assert (
        page.locator("dialog[open]").evaluate("el=>getComputedStyle(el).animationName")
        == "none"
    )
    page.screenshot(animations="disabled", path=output / "settings-zoom200.png")


def check(base, output, pid):
    errors, external, units = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.on("pageerror", lambda error: errors.append(str(error)))

        def local_only(route):
            if route.request.url.startswith(base + "/"):
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()

        page.route("**/*", local_only)
        pages = [
            ("library", "/"),
            ("paper", f"/papers/{pid}"),
            ("reader", f"/papers/{pid}#pdf"),
            ("paper-relations", f"/papers/{pid}#rel"),
            ("relations", "/relations"),
            ("collections", "/collections"),
            ("categories", "/categories"),
            ("import", "/import"),
            ("sync", "/sync"),
            ("jobs", "/jobs"),
            ("settings", "/settings"),
            ("run", "/runs/review-run"),
        ]
        for width, height in [(1440, 1000), (768, 1000), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            for theme in ("light", "dark"):
                page.goto(base + "/")
                page.evaluate(
                    '(theme)=>{localStorage.setItem("carrel-theme",theme);document.documentElement.dataset.theme=theme;}',
                    theme,
                )
                for name, path in pages:
                    page.goto(base + path)
                    page.wait_for_function(
                        'document.querySelector(".nav-link .icon")?.tagName.toLowerCase()==="svg"'
                    )
                    if name in ("settings", "import"):
                        expect(page.locator("[data-depth-label]")).not_to_have_text("")
                        expect(
                            page.locator(".processing-matrix tbody tr")
                        ).to_have_count(3)
                        assert (
                            abs(
                                page.locator(".matrix-axis").bounding_box()["width"]
                                - page.locator(
                                    ".processing-matrix tbody th"
                                ).first.bounding_box()["width"]
                            )
                            < 1
                        )
                        if name == "import":
                            assert (
                                page.locator("#paper-input").bounding_box()["y"]
                                < page.locator("#import-processing").bounding_box()["y"]
                            )
                            expect(page.locator(".import-sources")).to_be_visible()
                    if name == "categories":
                        expect(page.locator(".branch[open]")).to_have_count(0)
                    if name == "run":
                        expect(page.locator(".trace")).to_have_count(3)
                    if name == "collections":
                        expect(page.locator(".collection-row")).to_have_count(1)
                    if name == "reader":
                        expect(
                            page.locator(".pdf-page canvas:not(.ink-canvas)").first
                        ).to_be_visible()
                        page.wait_for_function("window.CarrelReader?.viewer")
                    if name in ("relations", "paper-relations"):
                        page.wait_for_function(
                            "window.CarrelGraph?.last?.nodes?.size > 0"
                        )
                    audit(page)
                    page.screenshot(
                        animations="disabled",
                        path=output / f"{name}-{width}-{theme}.png",
                    )
                    units.append(f"{name}:{width}:{theme}")
        check_import(page, base)
        check_library(page, base, pid)
        check_reader(page, base, output, pid)
        check_graph(page, base, output)
        assert not errors, errors
        assert not external, external
        browser.close()
    report = {
        "status": "passed",
        "pages": len(pages),
        "units": units,
        "screenshots": len(list(output.glob("*.png"))),
        "page_errors": errors,
        "external_requests": external,
    }
    (output / "review.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in report.items() if k != "units"}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("probe-out/visual-refresh/pages")
    )
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="visual-refresh-") as folder:
        app, db, pid = fixture(Path(folder))
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", loop="asyncio"))
        thread = threading.Thread(
            target=lambda: server.run(sockets=[sock]), daemon=True
        )
        thread.start()
        try:
            deadline = time.monotonic() + 20
            while not server.started:
                if not thread.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("Server unavailable")
                time.sleep(0.05)
            check(f"http://127.0.0.1:{sock.getsockname()[1]}", output, pid)
        finally:
            server.should_exit = True
            thread.join(timeout=15)
            db.close()
            sock.close()


if __name__ == "__main__":
    main()
