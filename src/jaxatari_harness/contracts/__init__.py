"""Declared panel protocols and Broker/Supervisor research completion gates."""

from .panels import DevelopmentPanels, PanelError, PanelSelection
from .completion import (
    CompletionError,
    normalize_completion_contract,
    stop_certificate_required,
    validate_completion,
    validate_stop_certificate,
)

__all__ = [
    "DevelopmentPanels", "PanelError", "PanelSelection", "CompletionError",
    "normalize_completion_contract", "stop_certificate_required",
    "validate_completion", "validate_stop_certificate",
]
