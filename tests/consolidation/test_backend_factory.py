"""Backend selection from explicit reserved paths; no model/game/registry I/O."""
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from jaxatari_harness.backends import factory


def recipe(backend, controller='autonomous'):
    return SimpleNamespace(as_dict=lambda: {'profile': {'backend': backend, 'controller': controller}})


class BackendFactory(unittest.TestCase):
    def test_generic_selection_preserves_python_symlink_and_requires_selected_executable(self):
        reserved = {'learner_executable':'/selected/learner', 'codex_executable':'/legacy/codex',
                    'python':'/selected/venv/bin/python'}
        forbidden = [Path('/protected/source.py')]
        with patch.object(factory, 'CodexBackend') as codex, patch.object(factory, 'OpenCodeBackend') as opencode:
            self.assertIs(factory.build_backend(recipe('codex'), reserved, forbidden), codex.return_value)
            codex.assert_called_once_with(Path('/selected/learner'), Path('/selected/venv/bin/python'), forbidden, learner_auth_home=None)
            opencode.assert_not_called()
            legacy = {key:value for key,value in reserved.items() if key != 'learner_executable'}
            with self.assertRaises(ValueError):
                factory.build_backend(recipe('codex'), legacy, forbidden)

    def test_opencode_auth_requires_explicit_reservation_and_no_environment_lookup(self):
        reserved = {'learner_executable':'/selected/opencode', 'python':'/selected/python', 'backend':'opencode'}
        with patch.object(factory, 'CodexBackend') as codex, patch.object(factory, 'OpenCodeBackend') as opencode, \
             patch.dict('os.environ', {'OPENAI_API_KEY':'unread-environment-secret', 'OPENCODE_AUTH_FILE':'/outside/auth'}):
            self.assertIs(factory.build_backend(recipe('opencode'), reserved, ['/source']), opencode.return_value)
            opencode.assert_called_once_with(Path('/selected/opencode'), Path('/selected/python'), ['/source'], auth_file=None)
            codex.assert_not_called()
            factory.build_backend(recipe('opencode'), {**reserved, 'auth_file':'/selected/auth.json'}, ['/source'])
            self.assertEqual(opencode.call_args.kwargs, {'auth_file':Path('/selected/auth.json')})

    def test_unsupported_or_incomplete_reservations_never_construct_adapter(self):
        reserved = {'learner_executable':'/selected/learner', 'python':'/selected/python'}
        cases = [(recipe('pi'), reserved), (recipe('codex','controlled'), reserved),
                 (recipe('codex'), {'python':'/selected/python'}),
                 (recipe('opencode'), {'codex_executable':'/legacy/codex','python':'/selected/python'}),
                 (recipe('codex'), {**reserved,'learner_executable':None,'codex_executable':'/legacy/codex'}),
                 (recipe('codex'), {**reserved,'python':''}),
                 (recipe('codex'), {**reserved,'learner_executable':'relative/learner'}),
                 (recipe('opencode'), {**reserved,'auth_file':None}),
                 (recipe('opencode'), {**reserved,'backend':'codex'})]
        with patch.object(factory, 'CodexBackend') as codex, patch.object(factory, 'OpenCodeBackend') as opencode:
            for selected, record in cases:
                with self.subTest(record=record), self.assertRaises(ValueError):
                    factory.build_backend(selected, record, ['/source'])
            codex.assert_not_called()
            opencode.assert_not_called()


if __name__ == '__main__': unittest.main()
