"""Build one declared learner adapter from an already validated reservation.

Reservation/source/hash validation belongs to preparation.load_reserved. This
helper selects no models, reads no credentials, and starts no subprocesses.
Selected Python paths remain unresolved so venv startup semantics survive.
"""
from collections.abc import Mapping
from pathlib import Path

from .codex import CodexBackend
from .opencode import OpenCodeBackend


def _explicit_path(reservation, key):
    value = reservation.get(key)
    if not isinstance(value, (str, Path)) or not str(value).strip():
        raise ValueError('reservation requires explicit ' + key)
    path = Path(value)
    if not path.is_absolute():
        raise ValueError('reservation requires absolute ' + key)
    return path


def build_backend(recipe, reservation, forbidden_paths):
    """Construct only the recipe's backend; preparation/run remain explicit.

New reservations name learner_executable. Legacy codex_executable is accepted
for Codex only. Optional auth_file is read by OpenCode at launch only when the
caller deliberately includes it in the reservation; no environment fallback.
    """
    if not isinstance(reservation, Mapping):
        raise ValueError('explicit reservation mapping required')
    profile = recipe.as_dict()['profile']
    backend = profile.get('backend')
    if profile.get('controller') != 'autonomous' or backend not in ('codex', 'opencode', 'pi'):
        raise ValueError('unsupported declared learner backend/controller')
    if 'backend' in reservation and reservation['backend'] != backend:
        raise ValueError('reservation backend differs from declared recipe backend')
    executable_key = 'learner_executable'
    if executable_key not in reservation and backend == 'codex':
        executable_key = 'codex_executable'
    executable = _explicit_path(reservation, executable_key)
    python = _explicit_path(reservation, 'python')
    if backend == 'codex':
        foundation = profile.get('learner_context', {}).get('kind') in ('isolated-codex-foundation-telemetry-9e4', 'isolated-codex-current-paper')
        config = reservation.get('foundation_config')
        if foundation != isinstance(config, dict):
            raise ValueError('Foundation configuration must match the selected context')
        if foundation:
            return CodexBackend(executable, python, forbidden_paths, foundation_config=config)
        return CodexBackend(executable, python, forbidden_paths)
    if backend == 'pi':
        from .pi import PiBackend
        identity = reservation.get('pi_pre_reservation_identity')
        if not isinstance(identity, dict):
            raise ValueError('reservation requires Pi runtime/model identity')
        return PiBackend(executable, python, forbidden_paths,
            sandbox_executable=_explicit_path(reservation, 'pi_sandbox_executable'),
            sdk_root=_explicit_path(reservation, 'pi_sdk_root'),
            pi_auth_source=(_explicit_path(reservation, 'pi_auth_source') if 'pi_auth_source' in reservation else None),
            pre_reservation_identity=identity)
    auth_file = None
    if 'auth_file' in reservation:
        auth_file = _explicit_path(reservation, 'auth_file')
    return OpenCodeBackend(executable, python, forbidden_paths, auth_file=auth_file)
