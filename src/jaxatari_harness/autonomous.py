"""Shared autonomous learning and policy-freeze lifecycle.

Internal assembly, not a production launch entry point. The caller must prepare
and reserve its run through the authoritative starter before using a real backend
or evaluator. No reservation is inferred or initialized here.
"""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import time
from typing import Protocol

from .broker import Broker, write_json
from .completion import stage_policy, validate_staged_policy
from .capsules import export
from .execution import FrozenPolicy
from .identity import snapshot
from .runtime_resources import bounded_resources
from .policies.policy_bundle import verify_frozen_policy


@dataclass(frozen=True)
class LearnerOutcome:
    exit_code: int
    deadline_reached: bool
    stop_reason: str | None = None


class LearnerBackend(Protocol):
    def prepare(self, recipe, capsule: Path, private: Path) -> None: ...
    def run(self, recipe, capsule: Path, private: Path, broker: Broker) -> LearnerOutcome:
        """Return only after the learner and its owned tool processes are stopped."""
        ...


class AutonomousRun:
    def __init__(self, directory, backend: LearnerBackend, *, runtime=None,
                 policy_factory=None, identity_provider=snapshot, reservation=None):
        self.directory = Path(directory)
        self.backend = backend
        self.runtime, self.policy_factory = runtime, policy_factory
        self.identity_provider = identity_provider
        self.broker = None
        self.broker_closed = False
        self.started = False
        self.reservation = reservation
        self.telemetry = None
        self._terminal_event = False
        self._failure = None

    def prepare(self, recipe):
        self.recipe = recipe
        self.contract = recipe.contract
        if self.contract['controller'] != 'autonomous':
            raise ValueError('autonomous controller required')
        if self.reservation is None:
            self.directory.mkdir(parents=True, exist_ok=False)
            write_json(self.directory/'recipe.json', recipe.as_dict())
        else:
            if not self.directory.is_dir() or (self.directory/'private').exists():
                raise ValueError('fresh registered run directory required')
        self.capsule = self.directory/'capsule'
        self.private = self.directory/'private'
        self.private.mkdir()
        self.started = True
        self.manifest = export(recipe, self.capsule)
        write_json(self.directory/'capsule-manifest.json', self.manifest)
        write_json(self.private/'status.json', {'state':'prepared','recipe_sha256':recipe.sha256})

    def learn(self):
        self.backend.prepare(self.recipe, self.capsule, self.private)
        self.runtime_identity = self.identity_provider()
        if self.contract.get('upstream_commit') is not None and self.runtime_identity.get('upstream_commit') != self.contract['upstream_commit']:
            raise ValueError('configured simulator commit differs from installed upstream')
        write_json(self.private/'runtime-before.json', self.runtime_identity)
        storage, telemetry = bounded_resources(self.contract)
        from .foundation_telemetry import BoundedEventWriter
        self.telemetry = BoundedEventWriter(self.private.resolve(), telemetry, storage,
            identity=self.runtime_identity,
            budget=lambda: self.broker.status() if self.broker is not None else None,
            run_id=self.directory.name)
        self.broker = Broker(self.recipe, self.capsule, self.private,
                             time.time()+self.contract['learning_seconds'],
                             runtime=self.runtime, policy_factory=self.policy_factory,
                             runtime_identity=self.runtime_identity, telemetry=self.telemetry)
        write_json(self.private/'status.json', {'state':'learning'})
        self.outcome = self.backend.run(self.recipe, self.capsule, self.private, self.broker)
        if not isinstance(self.outcome, LearnerOutcome):
            raise TypeError('backend must return a terminal learner outcome')
        self.close_broker()
        if (self.outcome.exit_code != 0 and not self.outcome.deadline_reached
                and self.broker.finish_request is None and self.outcome.stop_reason is None):
            raise RuntimeError("learner exited unsuccessfully before policy submission")

    def freeze(self):
        capture = getattr(self.backend, 'native_capture', None)
        if capture is not None:
            capture.check()
            if not capture.snapshot().get('drain_threads_stopped'):
                raise RuntimeError('native capture writers are not closed')
        if self.identity_provider() != self.runtime_identity:
            raise ValueError("trusted runtime changed during learning")
        journal = self.broker.journal
        submitted = self.broker.finish_request
        self.frozen = self.private / 'frozen'
        staged = self.private / 'submitted-policy'
        if submitted is not None:
            policy_error = submitted['policy_error']
            reason = 'accepted_submission'
        else:
            policy_error = stage_policy(self.capsule, staged, policy_contract=self.contract['policy_format'])
            if self.outcome.deadline_reached:
                reason = 'budget_stop'
            else:
                reason = 'learner_interrupted' if self.outcome.stop_reason is not None else 'learner_exit'
        self.completion_evidence = {'completion_reason': reason, 'status': 'accepted' if reason == 'accepted_submission' else 'saved'}
        if self.outcome.stop_reason is not None:
            self.completion_evidence['learner_stop_reason'] = self.outcome.stop_reason
        if submitted is not None:
            self.completion_evidence['request_id'] = submitted['request_id']
        if policy_error is None:
            manifest = validate_staged_policy(staged, self.broker.policy_factory)
            if isinstance(manifest, str):
                policy_error = manifest
        if policy_error is not None:
            self.completion_evidence.update(status='no_evaluable_policy', policy_error=policy_error)
            return None
        self.policy_manifest = manifest
        self.research_hashes = {}
        if journal is not None and journal.journal.is_file():
            data = journal.journal.read_bytes()
            (staged / journal.journal.name).write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
            self.research_hashes[journal.journal.name] = digest
            self.completion_evidence['ledger_sha256'] = digest
        policy = self.frozen/'policy.py'
        self.frozen_policy = FrozenPolicy(str(policy), self.policy_manifest['packed_sha256'],
                                          self.contract['policy_format'])
        write_json(staged/'freeze.json', {'recipe_sha256':self.recipe.sha256,
            'policy_sha256':self.frozen_policy.sha256,'policy_manifest':self.policy_manifest,
            'learning_budget':self.budget,'learner_exit_code':self.outcome.exit_code,
            'deadline_reached':self.outcome.deadline_reached,
            'completion':self.completion_evidence,
            'research_artifact_sha256':self.research_hashes})
        if not verify_frozen_policy(staged, self.policy_manifest):
            raise ValueError('staged policy changed before freeze')
        staged.rename(self.frozen)
        return self.frozen_policy

    def learning_result(self, policy):
        """The shared launcher owns independent evaluation."""
        if policy is None:
            return {'status': 'completed_with_limitations', 'scope': 'learning-only',
                    'evaluation': 'unavailable', 'policy_status': 'no_evaluable_policy',
                    'completion': self.completion_evidence}
        reason = self.completion_evidence['completion_reason']
        learner_status = {'accepted_submission': 'submitted', 'budget_stop': 'deadline_interrupted',
                          'learner_exit': 'succeeded', 'learner_interrupted': 'interrupted'}[reason]
        result = {'status': 'completed_with_limitations' if reason == 'learner_interrupted' else 'completed',
                'scope': 'learning-only', 'evaluation': 'separate',
                'learner_status': learner_status, 'policy_sha256': policy.sha256}
        if self.outcome.stop_reason is not None:
            result['completion'] = self.completion_evidence
        return result

    def complete(self, policy, result):
        write_json(self.private/'result.json', {**result, 'recipe_sha256':self.recipe.sha256,
            'learner_exit_code':self.outcome.exit_code, 'learning_budget':self.budget})
        write_json(self.private/'status.json', {'state':result['status'], 'learner_exit_code':self.outcome.exit_code,
                                               'budget':self.budget})

    def failed(self, phase, error):
        self._failure = (phase, type(error).__name__)
        if self.started:
            write_json(self.private/'failure.json', {'phase':phase,'error_type':type(error).__name__,
                                                    'message':str(error)})
            write_json(self.private/'status.json', {'state':'failed','phase':phase})

    def close_broker(self):
        if self.broker is not None and not self.broker_closed:
            self.broker.close()
            self.broker_closed = True
            self.budget = self.broker.status()

    def close(self):
        try:
            self.close_broker()
            if self.telemetry is not None and not self._terminal_event:
                self._terminal_event = True
                if self.broker is not None:
                    self.broker.require_telemetry()
                self.telemetry.emit('supervisor_finished', boundary='coordinator_run',
                    state='failed' if self._failure else 'completed',
                    primary_failure=self._failure is not None)
        except BaseException as error:
            if self.started and self._failure is None:
                self.failed('close', error)
            raise
