#!/usr/bin/env python3
"""CLI entry point for safe_write. Mirrors `tools/safe_write.py` so users can
invoke `python tools/safe-write.py <path> < newcontent.txt` with the hyphen-
named filename used in conventions.

Importable users should: `from tools.safe_write import safe_write`.
"""
from __future__ import annotations
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safe_write import _cli  # noqa: E402

if __name__ == "__main__":
    sys.exit(_cli())
