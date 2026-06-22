"""BIMRepair — case-based + SLM + symbolic IFC repair.

This package exposes the implementation stored under ``Track2BIM/bimrepair``
by extending the package search path. The repo contains a legacy partial copy
at the repository root and the complete implementation in the Track2BIM tree;
adding that directory to ``__path__`` keeps existing imports working while
reusing the fuller modules.
"""

from __future__ import annotations

from pathlib import Path

__version__ = "0.1.0"

_root = Path(__file__).resolve().parents[1]
_legacy_impl = _root / "Track2BIM" / "bimrepair"

if _legacy_impl.is_dir():
    legacy_path = str(_legacy_impl)
    if legacy_path not in __path__:
        __path__.insert(0, legacy_path)

__all__ = ["__version__"]
