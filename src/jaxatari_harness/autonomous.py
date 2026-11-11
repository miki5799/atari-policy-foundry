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
from .policies.policy_bundle import verify_frozen_policy


@dataclass(frozen=True)
class LearnerOutcome:
    exit_code: int
    deadline_reached: bool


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
        self.profile = recipe.as_dict()['profile']
        if self.profile['controller'] != 'autonomous':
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
        if self.profile.get('upstream_commit') is not None and self.runtime_identity.get('upstream_commit') != self.profile['upstream_commit']:
            raise ValueError('configured simulator commit differs from installed upstream')
        write_json(self.private/'runtime-before.json', self.runtime_identity)
        broker_options = {}
        if self.profile.get('storage_contract') is not None or self.profile.get('foundation_contract', {}).get('storage_contract') is not None:
            # The durable checkpoint is tied to the same frozen identity used
            # by lifecycle validation, rather than an independently inferred one.
            broker_options['runtime_identity'] = self.runtime_identity
        composition = self.profile.get('foundation_contract', self.profile)
        if composition.get('telemetry_contract') is not None:
            from .foundation_telemetry import BoundedEventWriter
            from .foundation_telemetry import telemetry_contract
            telemetry_contract.ensure_disk(self.private, composition['telemetry_contract'], composition['storage_contract'])
            self.telemetry = BoundedEventWriter(self.private.resolve(), composition['telemetry_contract'],
                composition['storage_contract'], identity=self.runtime_identity,
                budget=lambda: self.broker.status() if self.broker is not None else None,
                run_id=self.directory.name)
            broker_options['telemetry'] = self.telemetry
        self.broker = Broker(self.recipe, self.capsule, self.private,
                             time.time()+self.profile['learning_seconds'],
                             runtime=self.runtime, policy_factory=self.policy_factory,
                             **broker_options)
        write_json(self.private/'status.json', {'state':'learning'})
        self.outcome = self.backend.run(self.recipe, self.capsule, self.private, self.broker)
        if not isinstance(self.outcome, LearnerOutcome):
            raise TypeError('backend must return a terminal learner outcome')
        self.close_broker()
        journal = self.broker.journal
        if (self.outcome.exit_code != 0 and not self.outcome.deadline_reached
                and self.broker.finish_request is None and not (journal and journal.accepted_submission)):
            raise RuntimeError("learner exited unsuccessfully before policy submission")

    def freeze(self):
        if (self.budget.get('durable_checkpoint_failed') or
                self.budget.get('uncertain_charged_native_frames', 0)):
            raise RuntimeError('learning accounting could not be finalized')
        capture = getattr(self.backend, 'native_capture', None)
        if capture is not None:
            capture.check()
            if not capture.snapshot().get('drain_threads_stopped'):
                raise RuntimeError('native capture writers are not closed')
        if self.identity_provider() != self.runtime_identity:
            raise ValueError("trusted runtime changed during learning")
        journal = self.broker.journal
        submitted = self.broker.finish_request
        accepted = journal.accepted_policy if journal else None
        self.frozen = self.private / 'frozen'
        staged = self.private / 'submitted-policy'
        if submitted is not None:
            policy_error = submitted['policy_error']
            reason = 'accepted_submission'
        else:
            policy_error = stage_policy(self.capsule, staged, policy_contract=self.profile['policy_format'],
                                        source=accepted.source if accepted else None)
            reason = ('accepted_submission' if accepted else 'budget_stop' if self.outcome.deadline_reached
                      else 'learner_exit')
        self.completion_evidence = {'completion_reason': reason, 'status': 'accepted' if reason == 'accepted_submission' else 'saved'}
        if submitted is not None:
            self.completion_evidence['request_id'] = submitted['request_id']
        if journal is not None:
            self.completion_evidence['accepted_submission'] = journal.accepted_submission
        if policy_error is None:
            manifest = validate_staged_policy(staged, self.broker.policy_factory)
            if isinstance(manifest, str):
                policy_error = manifest
        if policy_error is not None:
            self.completion_evidence.update(status='no_evaluable_policy', policy_error=policy_error)
            return None
        if accepted and manifest['packed_sha256'] != journal.accepted_submission['policy_sha256']:
            raise ValueError('accepted private source differs from staged policy')
        self.policy_manifest = manifest
        self.research_hashes = {}
        for name in self.profile.get('frozen_research_artifacts', []):
            source = self.capsule/name
            if source.is_file():
                data = source.read_bytes()
                (staged/name).write_bytes(data)
                self.research_hashes[name] = hashlib.sha256(data).hexdigest()
        if journal is not None:
            for name in ('research-ledger.jsonl','accepted-submission.json'):
                source = self.private/name
                if source.is_file():
                    data = source.read_bytes()
                    (staged/name).write_bytes(data)
                    self.research_hashes[name] = hashlib.sha256(data).hexdigest()
            self.completion_evidence['ledger_sha256'] = self.research_hashes.get('research-ledger.jsonl')
        policy = self.frozen/'policy.py'
        self.frozen_policy = FrozenPolicy(str(policy), self.policy_manifest['packed_sha256'],
                                          self.profile['policy_format'])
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

    def evaluate_final(self, policy):
        """The shared launcher owns independent evaluation."""
        if policy is None:
            return {'status': 'completed_with_limitations', 'scope': 'learning-only',
                    'evaluation': 'unavailable', 'policy_status': 'no_evaluable_policy',
                    'completion': self.completion_evidence}
        reason = self.completion_evidence['completion_reason']
        learner_status = {'accepted_submission': 'submitted', 'budget_stop': 'deadline_interrupted',
                          'learner_exit': 'succeeded'}[reason]
        return {'status': 'completed', 'scope': 'learning-only', 'evaluation': 'separate',
                'learner_status': learner_status, 'policy_sha256': policy.sha256}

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
