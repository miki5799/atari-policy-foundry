"""Build the adapter selected by the validated reservation."""
from .codex import CodexBackend
from .opencode import OpenCodeBackend


def build_backend(recipe, reservation, forbidden_paths):
    executable, python = reservation['learner_executable'], reservation['python']
    if recipe.contract['backend'] == 'codex':
        return CodexBackend(executable, python, forbidden_paths,
                            foundation_config=reservation['foundation_config'])
    return OpenCodeBackend(executable, python, forbidden_paths, auth_file=reservation.get('auth_file'))
