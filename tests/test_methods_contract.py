from __future__ import annotations

import re

from sota_real_llm_local_best.paths import METHOD_NAME_PATTERN
from sota_real_llm_local_best.registry import list_methods, load_adapter


def test_method_directories_follow_contract():
    methods = list_methods()
    assert methods
    pattern = re.compile(METHOD_NAME_PATTERN)
    names: set[str] = set()
    for info in methods:
        assert pattern.match(info.name)
        assert info.name not in names
        names.add(info.name)
        assert (info.path / "method.json").is_file()
        assert (info.path / info.adapter).is_file()
        assert (info.path / "README.md").is_file()
        assert info.status in ("leaderboard", "candidate", "appendix")


def test_adapters_expose_name_and_spec():
    for info in list_methods():
        module = load_adapter(info.name)
        assert module.NAME == info.name
        assert module.SPEC.name == info.display_name
