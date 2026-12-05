"""Auto-imported by the server process: patches taxonomy before it is used."""
import builtins

import fake_openrouter

_import = builtins.__import__


def _hooked_import(name, *args, **kwargs):
    module = _import(name, *args, **kwargs)
    if name == "taxonomy" and not getattr(module, "_mcp_test_patched", False):
        fake_openrouter.patch(module)
        module._mcp_test_patched = True
    return module


builtins.__import__ = _hooked_import
