"""Pinned OpenCode shell and native adapters; imports never start a model."""
from .backend import OpenCodeBackend
from .contracts import JOURNAL_HOOKS, bridge_contract, validate_broker_contract

__all__ = ['OpenCodeBackend', 'JOURNAL_HOOKS', 'bridge_contract', 'validate_broker_contract']
