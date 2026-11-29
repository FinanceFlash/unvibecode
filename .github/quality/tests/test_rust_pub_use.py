from pathlib import Path

import pytest

from unvibecode_graph.resolve import ImportResolver

FILES = ["src/lib.rs", "src/glob.rs", "src/pathutil.rs"]


def test_pub_use_links_to_the_reexported_module(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    from unvibecode_graph.parse_ts import TreeSitterAstAdapter

    source = (
        "mod glob;\nmod pathutil;\n\n"
        "pub use crate::glob::{Glob, GlobBuilder};\n"
        "pub(crate) use crate::pathutil::normalize;\n"
    )
    parsed = TreeSitterAstAdapter().parse("rust", "src/lib.rs", Path("lib.rs"), source)
    uses = [i for i in parsed["imports"] if i["import_style"] == "use"]
    resolver = ImportResolver(tmp_path, FILES)
    resolved = [
        resolver.resolve("src/lib.rs", "rust", i)["resolved_file"] for i in uses
    ]
    assert [i["raw"] for i in uses] == [
        "crate::glob::Glob",
        "crate::glob::GlobBuilder",
        "crate::pathutil::normalize",
    ]
    assert resolved == ["src/glob.rs", "src/glob.rs", "src/pathutil.rs"]


def test_nested_grouped_reexports_resolve_relative_to_the_module(tmp_path):
    pytest.importorskip("tree_sitter_language_pack")
    from unvibecode_graph.parse_ts import TreeSitterAstAdapter

    file = "src/net/mod.rs"
    source = """
pub use self::{client::Client};
pub(crate) use super::{shared::Shared};
mod embedded { pub use super::{client::Client}; }
"""
    files = [file, "src/net/client.rs", "src/client.rs", "src/shared.rs"]
    imports = TreeSitterAstAdapter().parse("rust", file, Path(file), source)["imports"]
    resolver = ImportResolver(tmp_path, files)
    assert [resolver.resolve(file, "rust", i)["resolved_file"] for i in imports] == [
        "src/net/client.rs",
        "src/shared.rs",
        "src/net/client.rs",
    ]
