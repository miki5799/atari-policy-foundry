"""Learner launch adapters; importing them never starts a model."""

__all__ = ["CodexBackend"]


def __getattr__(name):
    if name == "CodexBackend":
        from .codex import CodexBackend
        return CodexBackend
    raise AttributeError(name)
