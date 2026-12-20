import json
from unvibecode_graph.build import GraphBuilder
from unvibecode_graph.link import Linker
from unvibecode_graph.util import walk_ts


class _FakeNode:
    def __init__(self, children):
        self.children = children


def test_walk_ts_handles_a_deep_tree_without_recursion():
    node = _FakeNode([])
    for _ in range(2500):
        node = _FakeNode([node])

    assert sum(1 for _ in walk_ts(node)) == 2501


def test_deep_python_file_is_skipped_instead_of_failing_whole_graph(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    expression = " + ".join(["1"] * 700)
    (repo / "deep.py").write_text(f"value = {expression}\n", encoding="utf-8")
    (repo / "main.py").write_text(
        "from deep import value\nprint(value)\n", encoding="utf-8"
    )

    stage_one = GraphBuilder(str(repo)).build()
    output = tmp_path / "resolved.json"
    linker = Linker(graph_documents=[stage_one], enrich_python=True)
    linker.resolve_to(output)

    result = json.loads(output.read_text(encoding="utf-8"))
    files = {node["file"]: node for node in result["nodes"]}
    assert "deep.py" in files
    enrichment = files["deep.py"].get("python_semantic_enrichment", {})
    assert enrichment.get("status") == "skipped"
    assert enrichment.get("reason", "").startswith("RecursionError")
    assert result["linker_resolution"]["summary"]["files_indexed"] >= 2
