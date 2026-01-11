#!/usr/bin/env python3
"""Beta v2 entrypoint."""
from pathlib import Path
import importlib
import importlib.util
import sys


def main() -> None:
    root = Path(__file__).resolve()
    while root != root.parent and not (root / "src").exists():
        root = root.parent
    src_root = root / "src"
    if str(src_root) not in sys.path:
        sys.path.insert(0, str(src_root))
    pkg_path = src_root / "beta_v2"
    init_file = pkg_path / "__init__.py"
    if init_file.exists():
        spec = importlib.util.spec_from_file_location(
            "beta_v2",
            init_file,
            submodule_search_locations=[str(pkg_path)],
        )
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            sys.modules["beta_v2"] = module
            spec.loader.exec_module(module)
    run = importlib.import_module("beta_v2.app").main

    run()


if __name__ == "__main__":
    main()
