"""Domain errors shared by the taxonomy core and its front ends."""

from __future__ import annotations


class TaxonomyError(Exception):
    """Base class for errors a taxonomy client can understand."""


class InvalidPath(TaxonomyError):
    """A path is malformed or points outside the taxonomy root."""


class NodeNotFound(TaxonomyError):
    """A path is valid but does not name an existing node directory."""


class GenerationError(TaxonomyError):
    """The model failed to produce usable taxonomy content."""


class LLMError(GenerationError):
    """A model request failed or returned an unusable response."""
