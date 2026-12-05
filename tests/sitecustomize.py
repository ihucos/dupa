"""Auto-imported by the server process: patches dupa.taxonomy before it is used."""
import builtins
import sys

import fake_openrouter

_import = builtins.__import__


def _patch_if_ready():
    target = sys.modules.get("dupa.taxonomy")
    if target is not None and hasattr(target, "OpenRouter") and not getattr(
        target, "_mcp_test_patched", False
    ):
        fake_openrouter.patch(target)
        target._mcp_test_patched = True


def _hooked_import(name, *args, **kwargs):
    # `from dupa import taxonomy` calls __import__("dupa", fromlist=("taxonomy",)),
    # so match the package as well as the module.
    module = _import(name, *args, **kwargs)
    if name == "dupa.taxonomy" or name.startswith("dupa"):
        _patch_if_ready()
    return module


builtins.__import__ = _hooked_import

# A module imported by another means (e.g. already in sys.modules) still needs
# patching before the server uses it.
_patch_if_ready()
