"""Shared autonomous lifecycle for the first two profiles.

Internal assembly, not a production launch entry point. The caller must prepare
and reserve its run through the authoritative starter before using a real backend
or evaluator. No reservation is inferred or initialized here.
"""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import time
from typing import Protocol

from .broker import Broker, write_json
from .contracts import DevelopmentPanels, validate_completion
from .capsules import export
from .execution import FrozenPolicy
from .identity import snapshot
from .policies.policy_bundle import freeze_policy, freeze_single_source, verify_frozen_policy


@dataclass(frozen=True)
class LearnerOutcome:
    exit_code: int
    deadline_reached: bool


class LearnerBackend(Protocol):
    def prepare(self, recipe, capsule: Path, private: Path) -> None: ...
    def run(self, recipe, capsule: Path, private: Path, broker: Broker) -> LearnerOutcome:
        """Return only after the learner and its owned tool processes are stopped."""
        ...


class FinalEvaluator(Protocol):
    def evaluate(self, recipe, frozen: FrozenPolicy, seeds: tuple[int, ...], output: Path) -> dict: ...


class AutonomousRun:
    def __init__(self, directory, backend: LearnerBackend, evaluator: FinalEvaluator,
                 final_seeds, *, runtime=None, policy_factory=None, identity_provider=snapshot, reservation=None):
        self.directory = Path(directory)
        self.backend, self.evaluator = backend, evaluator
        self.final_seeds = tuple(final_seeds)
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
        panels = DevelopmentPanels(self.profile['panels'], **self.profile['panel_contract'])
        development = panels.all_seeds()
        if (len(self.final_seeds) != self.profile['final_panel_size'] or
            any(type(seed) is not int or not 0 <= seed < 2**32 for seed in self.final_seeds) or
            len(set(self.final_seeds)) != len(self.final_seeds) or development.intersection(self.final_seeds)):
            raise ValueError('distinct final panel outside development required')
        if self.reservation is None:
            self.directory.mkdir(parents=True, exist_ok=False)
            if recipe.as_dict().get('schema_version') == 2:
                from .configuration import split_recipe
                write_json(self.directory/'runtime.json', split_recipe(recipe)['runtime'])
        else:
            from .preparation import load_reserved
            checked_recipe, checked_reservation = load_reserved(self.directory)
            if checked_recipe != recipe or checked_reservation != self.reservation:
                raise ValueError('reserved run changed before startup')
        self.capsule = self.directory/'capsule'
        self.private = self.directory/'private'
        self.private.mkdir()
        self.started = True
        self.manifest = export(recipe, self.capsule)
        write_json(self.directory/'capsule-manifest.json', self.manifest)
        write_json(self.private/'recipe.json', recipe.as_dict())
        write_json(self.private/'status.json', {'state':'prepared','recipe_sha256':recipe.sha256})

    def learn(self):
        self.backend.prepare(self.recipe, self.capsule, self.private)
        self.runtime_identity = self.identity_provider()
        if self.profile.get('upstream_commit') is not None and self.runtime_identity.get('upstream_commit') != self.profile['upstream_commit']:
            raise ValueError('configured simulator commit differs from installed upstream')
        write_json(self.private/'runtime-before.json', self.runtime_identity)
        if self.recipe.as_dict().get('schema_version') == 2:
            runtime = json.loads((self.directory/'runtime.json').read_text())
            runtime['identity'] = self.runtime_identity
            write_json(self.directory/'runtime.json', runtime)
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
        self.broker.close()
        self.broker_closed = True
        self.budget = self.broker.status()

    def freeze(self):
        capture = getattr(self.backend, 'native_capture', None)
        if capture is not None:
            capture.check()
            if not capture.snapshot().get('drain_threads_stopped'):
                raise RuntimeError('native capture writers are not closed')
        if self.identity_provider() != self.runtime_identity:
            raise ValueError("trusted runtime changed during learning")
        self.held_finish_evidence = None
        if getattr(self.broker, 'completion_contract', None) is not None:
            from .completion import verify_closed
            self.held_finish_evidence = verify_closed(self.broker, self.capsule)
        journal = self.broker.journal
        self.frozen = self.private/'frozen'
        if journal is None:
            self.completion_evidence = validate_completion(
                self.capsule, initial_artifact_hashes=self.manifest,
                budget=self.budget, learner_exit_code=self.outcome.exit_code,
                panels=self.broker.development_folds, contract=self.profile['completion'])
            self.policy_manifest = freeze_policy(self.capsule, self.frozen,
                                                policy_contract=self.profile['policy_format'])
        else:
            accepted = journal.accepted_policy
            certificate = journal.accepted_submission
            self.completion_evidence = {
                'version':'opencode-reimagined-v1',
                'status':'accepted' if accepted else 'not_accepted',
                'completion_reason':('accepted_submission' if accepted else
                    'budget_stop' if self.outcome.deadline_reached else 'learner_exit_without_accepted_submission'),
                'accepted_submission':certificate,
                'evaluation_role':'confirmatory_for_accepted_artifact' if accepted else 'descriptive_contract_failure'}
            if accepted is not None:
                self.policy_manifest = freeze_single_source(accepted.source, self.frozen)
                if self.policy_manifest['packed_sha256'] != certificate['policy_sha256']:
                    raise ValueError('accepted private source differs from frozen policy')
            else:
                self.policy_manifest = freeze_policy(self.capsule, self.frozen, policy_contract='single-file')
        self.research_hashes = {}
        for name in self.profile.get('frozen_research_artifacts', []):
            source = self.capsule/name
            if source.is_file():
                data = source.read_bytes()
                (self.frozen/name).write_bytes(data)
                self.research_hashes[name] = hashlib.sha256(data).hexdigest()
        if journal is not None:
            for name in ('research-ledger.jsonl','accepted-submission.json'):
                source = self.private/name
                if source.is_file():
                    data = source.read_bytes()
                    (self.frozen/name).write_bytes(data)
                    self.research_hashes[name] = hashlib.sha256(data).hexdigest()
            self.completion_evidence['ledger_sha256'] = self.research_hashes.get('research-ledger.jsonl')
        policy = self.frozen/'policy.py'
        self.frozen_policy = FrozenPolicy(str(policy), hashlib.sha256(policy.read_bytes()).hexdigest(),
                                          self.profile['policy_format'])
        write_json(self.frozen/'freeze.json', {'recipe_sha256':self.recipe.sha256,
            'policy_sha256':self.frozen_policy.sha256,'policy_manifest':self.policy_manifest,
            'learning_budget':self.budget,'learner_exit_code':self.outcome.exit_code,
            'deadline_reached':self.outcome.deadline_reached,
            'completion':self.completion_evidence, 'held_finish':self.held_finish_evidence,
            'research_artifact_sha256':self.research_hashes})
        return self.frozen_policy

    def evaluate_final(self, policy):
        if not verify_frozen_policy(self.frozen, self.policy_manifest):
            raise ValueError('frozen policy changed before evaluation')
        if self.recipe.as_dict().get('schema_version') == 2:
            limited = self.outcome.exit_code != 0 and not self.outcome.deadline_reached
            return {'status': 'completed_with_limitations' if limited else 'completed', 'scope': 'learning-only',
                    'learner_status': 'deadline_interrupted' if self.outcome.deadline_reached else 'failed' if limited else 'succeeded',
                    'evaluation': 'separate', 'policy_sha256': policy.sha256}
        write_json(self.private/'status.json', {'state':'evaluating'})
        result = self.evaluator.evaluate(self.recipe, policy, self.final_seeds, self.private/'evaluation')
        development_diagnostic = result.get('development_seed_diagnostic')
        unchanged = (verify_frozen_policy(self.frozen, self.policy_manifest)
                     and self.identity_provider() == self.runtime_identity)
        if self.profile.get('post_final_identity_drift') == 'report-limitations':
            result['runtime_and_policy_unchanged'] = unchanged
            if not unchanged:
                result['status'] = 'completed_with_limitations'
        elif not unchanged:
            raise ValueError('trusted runtime or frozen policy changed during evaluation')
        if self.profile.get('foundation_contract') is not None or self.profile.get('return_aggregation') == 'bounded-complete-panel-primary':
            from .evaluation_foundation import summarize as foundation_summary
            result = foundation_summary(result['episodes'], profile=self.profile,
                expected_seeds=list(self.final_seeds), frozen_policy_unchanged=unchanged,
                learner_status='ready_stopped' if getattr(self, 'held_finish_evidence', None) is not None else 'deadline_interrupted' if self.outcome.deadline_reached else 'succeeded' if self.outcome.exit_code == 0 else 'failed',
                reporting_errors=result.get('reporting_errors',()))
        if development_diagnostic is not None:
            result['development_seed_diagnostic'] = development_diagnostic
        if self.broker.journal is not None:
            result['research_contract'] = self.completion_evidence
            if self.completion_evidence['status'] != 'accepted':
                result['status'] = 'completed_with_limitations'
        return result

    def complete(self, policy, result):
        write_json(self.private/'result.json', {**result,'recipe_sha256':self.recipe.sha256,
            'policy_sha256':policy.sha256,'learner_exit_code':self.outcome.exit_code})
        write_json(self.private/'status.json', {'state':result.get('status','completed'),'learner_exit_code':self.outcome.exit_code})
        if self.recipe.as_dict().get('schema_version') == 2:
            runtime = json.loads((self.directory/'runtime.json').read_text())
            runtime.update(budget=self.budget, policy_sha256=policy.sha256,
                learner_exit_code=self.outcome.exit_code, state=result.get('status', 'completed'))
            write_json(self.directory/'runtime.json', runtime)

    def failed(self, phase, error):
        self._failure = (phase, type(error).__name__)
        if self.started:
            write_json(self.private/'failure.json', {'phase':phase,'error_type':type(error).__name__,
                                                    'message':str(error)})
            write_json(self.private/'status.json', {'state':'failed','phase':phase})
            if self.recipe.as_dict().get('schema_version') == 2:
                runtime = json.loads((self.directory/'runtime.json').read_text())
                runtime.update(state='failed', failure={'phase': phase, 'error': type(error).__name__})
                write_json(self.directory/'runtime.json', runtime)

    def close(self):
        try:
            if self.broker is not None and not self.broker_closed:
                self.broker.close()
                self.broker_closed = True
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
