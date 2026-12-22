"""An imported module-level variable links to the module named by the import."""

from pathlib import Path

import pytest

from unvibecode_graph.build import GraphBuilder
from unvibecode_graph.link import Linker

FIXTURE = "def app_ctx():\n    pass\n"


def imports_of_main(tmp_path: Path, files: dict) -> set:
    for rel, text in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    graph = GraphBuilder(str(tmp_path)).build()
    linker = Linker(graph_documents=[graph])
    linker.resolve_to(tmp_path / "linked.json")
    return {
        (edge["symbol"], edge["target"])
        for edge in linker.resolved_document["symbol_edges"]
        if edge["type"] == "imports_symbol" and edge["source"] == "pkg/__init__.py"
    }


@pytest.mark.parametrize(
    "definition",
    [
        "app_ctx = object()\n",
        "app_ctx: object = object()\n",
        "try:\n    app_ctx = object()\nexcept Exception:\n    app_ctx = None\n",
    ],
)
def test_imported_variable_resolves_to_its_module(tmp_path, definition):
    files = {
        "pkg/__init__.py": "from .globals import app_ctx\n",
        "pkg/globals.py": definition,
        "tests/conftest.py": FIXTURE,
    }
    assert imports_of_main(tmp_path, files) == {("app_ctx", "pkg/globals.py")}


def test_variable_is_not_matched_outside_the_imported_module(tmp_path):
    files = {
        "pkg/__init__.py": "from .globals import app_ctx\n",
        "pkg/globals.py": "",
        "other.py": "app_ctx = object()\n",
    }
    assert imports_of_main(tmp_path, files) == set()


def test_local_variable_is_not_a_module_variable(tmp_path):
    files = {
        "pkg/__init__.py": "from .globals import app_ctx\n",
        "pkg/globals.py": "def build():\n    app_ctx = object()\n",
    }
    assert imports_of_main(tmp_path, files) == set()
