"""Backend selection from a reservation already checked by preparation.load_reserved.

load_reserved verifies the recipe hash, the reserved backend and the learner and
Python bytes before the factory runs, so the factory only selects and constructs.
"""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness.backends import factory


def recipe(backend):
    return SimpleNamespace(contract={'backend': backend, 'controller': 'autonomous'})


class BackendFactory(unittest.TestCase):
    def test_codex_receives_reserved_paths_and_foundation_config(self):
        reserved = {'learner_executable': '/selected/codex', 'python': '/selected/venv/bin/python',
                    'foundation_config': {'kind': 'foundation'}}
        with patch.object(factory, 'CodexBackend') as codex, patch.object(factory, 'OpenCodeBackend') as opencode:
            self.assertIs(factory.build_backend(recipe('codex'), reserved, ['/source']), codex.return_value)
            codex.assert_called_once_with('/selected/codex', '/selected/venv/bin/python', ['/source'],
                                          foundation_config={'kind': 'foundation'})
            opencode.assert_not_called()

    def test_opencode_uses_only_the_reserved_auth_file(self):
        reserved = {'learner_executable': '/selected/opencode', 'python': '/selected/python'}
        with patch.object(factory, 'CodexBackend') as codex, patch.object(factory, 'OpenCodeBackend') as opencode, \
             patch.dict('os.environ', {'OPENAI_API_KEY': 'unread-environment-secret',
                                       'OPENCODE_AUTH_FILE': '/outside/auth'}):
            self.assertIs(factory.build_backend(recipe('opencode'), reserved, ['/source']), opencode.return_value)
            opencode.assert_called_once_with('/selected/opencode', '/selected/python', ['/source'], auth_file=None)
            factory.build_backend(recipe('opencode'), {**reserved, 'auth_file': '/selected/auth.json'}, ['/source'])
            self.assertEqual(opencode.call_args.kwargs, {'auth_file': '/selected/auth.json'})
            codex.assert_not_called()


if __name__ == '__main__': unittest.main()
