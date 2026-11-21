"""Build the adapter selected by the validated reservation."""
from .codex import CodexBackend
from .opencode import OpenCodeBackend


def build_backend(recipe, reservation, forbidden_paths):
    python, backend = reservation['python'], recipe.contract['backend']
    if backend == 'radix':
        from .radix_backend import RadixBackend
        return RadixBackend(python, forbidden_paths,
                            registration=reservation['radix_runtime'].get('registration'),
                            provider=recipe.contract.get('model_provider'))
    if backend == 'codex':
        return CodexBackend(reservation['learner_executable'], python, forbidden_paths,
                            foundation_config=reservation['foundation_config'])
    if backend == 'opencode':
        return OpenCodeBackend(reservation['learner_executable'], python, forbidden_paths, auth_file=reservation.get('auth_file'))
    raise ValueError('unsupported learner backend: ' + backend)
