"""Private bounded telemetry kernels, without lifecycle admission.

Only bounded metadata/native output resources are covered. The caller owns
composition validation, pre-effect admission, poison gates and writer lifecycle
events; importing this package does not admit a profile or monitor processes.
"""
from .telemetry import EventWriter, TelemetryFailure, reconstruct, usage
from .telemetry_contract import BoundedEventWriter, FileBudget, Lease, TelemetryQuotaError
from .telemetry_capture import NativeCapture
from .transport_observer import TransportObserver
from . import telemetry, telemetry_contract

__all__ = ["BoundedEventWriter", "EventWriter", "FileBudget", "Lease", "NativeCapture",
           "TelemetryFailure", "TelemetryQuotaError", "TransportObserver", "reconstruct",
           "telemetry", "telemetry_contract", "usage"]
