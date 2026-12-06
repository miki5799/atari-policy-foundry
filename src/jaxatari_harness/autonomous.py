"""Shared autonomous learning and policy-freeze lifecycle.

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
from .completion import stage_policy, stage_policy_source, validate_staged_policy
from .capsules import export
from .execution import FrozenPolicy
from .identity import snapshot
from .runtime_resources import bounded_resources
from .policies.policy_bundle import verify_frozen_policy


@dataclass(frozen=True)
class LearnerOutcome:
    """How the learner ended. `exit_code` 0 is a normal end (a Codex or OpenCode process that
    exited 0, the radix harness's `model_stopped` or accepted submission). `stop_reason` is the
    radix harness's recorded reason; it is evidence only and does not change the outcome."""
    exit_code: int
    deadline_reached: bool
    stop_reason: str | None = None


# The outcome classes of a learning run, the same for every backend:
#   submitted     the broker accepted a policy submission
#   learner_exit  the learner ended normally without submitting (its saved policy is frozen)
#   budget_stop   the learning wall deadline ended the learner (its saved policy is frozen)
#   failed        anything else: account, provider, transport and infrastructure failures, invalid
#                 responses and limits of the learner implementation. The saved policy is still
#                 frozen (completion reason `learner_failed`); whether it counts is decided at
#                 analysis (`assessments.official_score`).
def outcome_class(exit_code, deadline_reached, submitted):
    if submitted:
        return 'submitted'
    if deadline_reached:
        return 'budget_stop'
    return 'learner_exit' if exit_code == 0 else 'failed'


COMPLETION_REASONS = {'submitted': 'accepted_submission', 'learner_exit': 'learner_exit',
                      'budget_stop': 'budget_stop', 'failed': 'learner_failed'}


def frozen_outcome_class(freeze):
    """The outcome class of the learner run that froze a policy, from its `freeze.json` alone;
    None for freezes that predate completion records. Radix runs before 18 November 2026 recorded
    unsuccessful stops as `learner_interrupted`: a normal model stop among those is a learner exit,
    the deadline a budget stop, every other reason a failure."""
    completion = freeze.get('completion') or {}
    reason = completion.get('completion_reason')
    for outcome, recorded in COMPLETION_REASONS.items():
        if reason == recorded:
            return outcome
    if reason == 'learner_interrupted':
        return {'model_stopped': 'learner_exit', 'wall_deadline': 'budget_stop'}.get(
            completion.get('learner_stop_reason'), 'failed')
    return None


class LearnerBackend(Protocol):
    def prepare(self, recipe, capsule: Path, private: Path) -> None: ...
    def run(self, recipe, capsule: Path, private: Path, broker: Broker) -> LearnerOutcome:
        """Return only after the learner and its owned tool processes are stopped."""
        ...


class AutonomousRun:
    def __init__(self, directory, backend: LearnerBackend, *, runtime=None,
                 policy_factory=None, identity_provider=snapshot, reservation=None, resume=False):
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
        self.resume = resume  # False, or what to record about the resuming source (true values resume)

    def prepare(self, recipe):
        self.recipe = recipe
        self.contract = recipe.contract
        if self.contract['controller'] != 'autonomous':
            raise ValueError('autonomous controller required')
        if self.resume:
            return self._reopen()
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

    # What an interrupted run's end left behind; a resume moves it to private/interruptions/N/.
    END_STATE = ('frozen', 'submitted-policy', 'result.json', 'status.json', 'failure.json',
                 'learner-status.json')

    def _reopen(self):
        """Continue an interrupted run in place with a fresh wall-clock limit: the capsule, the
        frame ledger, the public history and the learner's conversation carry on (only the radix
        backend can continue one). The run lease of `launcher.execute_directory` keeps a live run out."""
        from .archival import restore_compressed
        self.capsule = self.directory/'capsule'
        self.private = self.directory/'private'
        if not self.private.is_dir():
            raise ValueError('the run never started learning; execute it instead')
        restored = restore_compressed(self.directory)
        previous = {}
        for name in ('result.json', 'status.json', 'learner-status.json', 'failure.json'):
            if (self.private/name).is_file():
                previous[name] = json.loads((self.private/name).read_text())
        history = self.private/'resumes.json'
        resumes = json.loads(history.read_text()) if history.is_file() else []
        target = self.private/'interruptions'/str(len(resumes) + 1)
        target.mkdir(parents=True, exist_ok=True)
        for name in self.END_STATE:
            if (self.private/name).exists():
                (self.private/name).rename(target/name)
        if (self.directory/'terminal-report.json').is_file():
            (self.directory/'terminal-report.json').rename(target/'terminal-report.json')
        resumes.append({'resumed_at': time.time(), 'previous': previous, 'restored_files': restored,
                        **(self.resume if isinstance(self.resume, dict) else {})})
        write_json(history, resumes)
        self.started = True
        self.manifest = json.loads((self.directory/'capsule-manifest.json').read_text())
        write_json(self.private/'status.json', {'state': 'prepared', 'recipe_sha256': self.recipe.sha256,
                                                'resume': len(resumes)})

    def learn(self):
        self.backend.prepare(self.recipe, self.capsule, self.private)
        self.runtime_identity = self.identity_provider()
        if self.resume:
            # A resume may run from a later source: its runtime (simulator lock, packages) is recorded.
            history = self.private/'resumes.json'
            resumes = json.loads(history.read_text())
            resumes[-1]['runtime'] = self.runtime_identity
            write_json(history, resumes)
        else:
            write_json(self.private/'runtime-before.json', self.runtime_identity)
        storage, telemetry = bounded_resources(self.contract)
        from .foundation_telemetry import BoundedEventWriter
        self.telemetry = BoundedEventWriter(self.private.resolve(), telemetry, storage, resume=bool(self.resume),
            identity=self.runtime_identity,
            budget=lambda: self.broker.status() if self.broker is not None else None,
            run_id=self.directory.name)
        self.broker = Broker(self.recipe, self.capsule, self.private,
                             time.time()+self.contract['learning_seconds'],
                             runtime=self.runtime, policy_factory=self.policy_factory,
                             runtime_identity=self.runtime_identity, telemetry=self.telemetry,
                             resume=bool(self.resume))
        write_json(self.private/'status.json', {'state':'learning'})
        self.outcome = self.backend.run(self.recipe, self.capsule, self.private, self.broker)
        if not isinstance(self.outcome, LearnerOutcome):
            raise TypeError('backend must return a terminal learner outcome')
        self.close_broker()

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
        reason = COMPLETION_REASONS[outcome_class(self.outcome.exit_code, self.outcome.deadline_reached,
                                                  submitted is not None)]
        selection_mode = self.contract.get('selection', 'learner-submitted')
        selection_source = None
        if submitted is not None:
            policy_error = submitted['policy_error']
            selection_source = 'explicit_submission'
        elif selection_mode == 'submitted-or-last-tested':
            # Do not silently promote an untested work-in-progress file; fall back only
            # to the last structurally admissible candidate archived during testing.
            last_sha = getattr(self.broker, 'last_tested_candidate', None)
            if last_sha is None:
                policy_error = 'no admissible tested candidate available for fallback'
                selection_source = 'none'
            else:
                candidate_path = self.private / 'candidates' / f'{last_sha}.py'
                if not candidate_path.is_file():
                    policy_error = 'archived tested candidate source is missing'
                    selection_source = 'none'
                else:
                    policy_error = stage_policy_source(
                        candidate_path.read_bytes(), staged, policy_contract=self.contract['policy_format'])
                    selection_source = 'last_tested_candidate'
        else:
            policy_error = stage_policy(self.capsule, staged, policy_contract=self.contract['policy_format'])
        self.completion_evidence = {'completion_reason': reason, 'status': 'accepted' if reason == 'accepted_submission' else 'saved'}
        if selection_mode == 'submitted-or-last-tested':
            self.completion_evidence['selection_source'] = selection_source
            self.completion_evidence['tested_candidate_count'] = getattr(self.broker, 'eligible_tested_count', 0)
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
        learner_status = {'accepted_submission': 'submitted', 'budget_stop': 'timed_out',
                          'learner_exit': 'succeeded', 'learner_failed': 'failed'}[reason]
        # A failed or timed-out learner still yields its frozen policy; the label keeps it out of
        # official comparisons unless the analysis decides otherwise.
        result = {'status': 'completed_with_limitations' if reason in ('learner_failed', 'budget_stop') else 'completed',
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
