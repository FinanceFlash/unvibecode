"""JavaScript functions declared with var are part of the map (#844)."""

import json
from importlib.util import find_spec
from pathlib import Path

import pytest

from graph_test_helpers import Network

SOURCE = """
export var validateUser = function (req) { return true; };
export const checkPermission = (role) => role === "admin";
var useAuth = () => {}, Panel = () => null;
var limit = 3;
"""


@pytest.mark.parametrize("language", ["javascript", "typescript"])
def test_var_functions_are_extracted(language):
    pytest.importorskip(f"tree_sitter_{language}")
    from unvibecode_graph.parse_ts import TreeSitterAstAdapter

    extracted = TreeSitterAstAdapter().parse(language, "auth", Path("auth"), SOURCE)
    found = {
        entity["name"]: (entity["kind"], entity["exported"])
        for entity in extracted["entities"]
    }
    assert found == {
        "validateUser": ("function", True),
        "checkPermission": ("function", True),
        "useAuth": ("hook", False),
        "Panel": ("component", False),
    }


def test_import_of_a_var_function_is_linked(tmp_path, monkeypatch):
    pytest.importorskip("tree_sitter_javascript")
    from unvibecode_graph.__main__ import main

    if find_spec("pyvis") is None:
        monkeypatch.setattr("unvibecode_graph.render._import_pyvis", lambda: Network)
    repo = tmp_path / "example"
    repo.mkdir()
    (repo / "auth.js").write_text(SOURCE)
    (repo / "app.js").write_text(
        'import { validateUser } from "./auth.js";\nvalidateUser();\n'
    )
    output = tmp_path / "results"
    assert main([str(repo), "--out", str(output)]) == 0
    graph = json.loads((output / "run" / "shipreadyv2_resolved_graph.json").read_text())
    assert any(
        edge["source"] == "app.js" and edge.get("symbol") == "validateUser"
        for edge in graph["symbol_edges"]
    )
