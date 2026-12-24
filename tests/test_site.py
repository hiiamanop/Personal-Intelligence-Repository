from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def test_interactive_site_is_self_contained() -> None:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    css = (SITE / "styles.css").read_text(encoding="utf-8")
    js = (SITE / "app.js").read_text(encoding="utf-8")

    assert 'src="app.js"' in html
    assert 'href="styles.css"' in html
    assert not re.search(r'<script[^>]+src="https?://', html)
    assert not re.search(r'<link[^>]+href="https?://', html)
    assert "<iframe" not in html
    assert "@import" not in css
    assert "url(http" not in css
    assert "fetch(" not in js
    assert "XMLHttpRequest" not in js
    assert "WebSocket(" not in js
    assert re.findall(r"https?://[^\s\"']+", js) == ["http://www.w3.org/2000/svg"]


def test_readme_has_how_it_works_diagrams_and_map_links() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "## How it works" in readme
    assert readme.count("```mermaid") >= 2
    assert "flowchart LR" in readme
    assert "sequenceDiagram" in readme
    assert "https://hiiamanop.github.io/Personal-Intelligence-Repository/" in readme
    assert "site/index.html" in readme
    assert "## Benchmarks and test evidence" in readme
    assert "Precision@5" in readme
    assert "137 passed" in readme
    assert "quarantines unverified external evidence" in readme.lower()


def test_interactive_site_data_has_consistent_ids() -> None:
    js = (SITE / "app.js").read_text(encoding="utf-8")

    node_ids = set(re.findall(r'^\s{4}id: "([^"]+)",\n\s{4}group:', js, re.MULTILINE))
    assert len(node_ids) >= 15

    edge_blocks = re.findall(
        r'id: "([^"]+)",\s+from: "([^"]+)",\s+to: "([^"]+)"',
        js,
    )
    assert len(edge_blocks) >= 15
    edge_ids = set()
    for edge_id, from_id, to_id in edge_blocks:
        edge_ids.add(edge_id)
        assert from_id in node_ids, f"{edge_id} has unknown from {from_id}"
        assert to_id in node_ids, f"{edge_id} has unknown to {to_id}"

    flow_nodes = re.findall(r'\bnode: "([^"]+)"', js)
    assert flow_nodes
    for node_id in flow_nodes:
        assert node_id in node_ids, f"flow references unknown node {node_id}"

    for group in re.findall(r"\bnodes: \[([^\]]*)\]", js):
        for node_id in re.findall(r'"([^"]+)"', group):
            assert node_id in node_ids, f"flow group references unknown node {node_id}"
    for group in re.findall(r"\bedges: \[([^\]]*)\]", js):
        for edge_id in re.findall(r'"([^"]+)"', group):
            assert edge_id in edge_ids, f"flow references unknown edge {edge_id}"
