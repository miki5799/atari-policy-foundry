"""Operational capacity derived from the chosen runtime and frame budget."""
from .foundation_storage import storage_contract
from .foundation_telemetry import telemetry_contract


def bounded_resources(contract):
    """Every run uses the same durable accounting and telemetry, whatever its backend."""
    frames = contract['learning_native_frames']
    transcript_bytes = None
    if contract['backend'] == 'custom':
        from .backends.custom.context import limit
        transcript_bytes = limit(contract, 'transcript_bytes')
    return storage_contract.profile(frames), telemetry_contract.profile(frames, custom_transcript_bytes=transcript_bytes)
