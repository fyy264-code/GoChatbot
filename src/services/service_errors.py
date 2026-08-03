"""Lightweight service exceptions safe to import during page rendering."""


class DeepSeekServiceError(RuntimeError):
    """A safe, user-facing error raised by the DeepSeek service."""
