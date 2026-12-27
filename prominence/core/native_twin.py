# native_twin.py — Python wrapper around _aob_native (native engine extension)
from __future__ import annotations
import sys
from types import SimpleNamespace
from typing import Any

def has(profile_key: str) -> bool:
    """Return True if the native extension supports the given client profile."""
    try:
        import _aob_native
        return hasattr(_aob_native, 'supports') and bool(_aob_native.supports(profile_key))
    except (ImportError, Exception):
        return False

def use(profile_key: str) -> Any:
    """Return the native extension module (all profiles share the same module)."""
    import _aob_native
    return _aob_native

def use_methods(profile_key: str) -> SimpleNamespace:
    """Return a SimpleNamespace of the native extension's public methods."""
    import _aob_native
    return SimpleNamespace(**{
        name: getattr(_aob_native, name)
        for name in dir(_aob_native)
        if not name.startswith('_')
    })
