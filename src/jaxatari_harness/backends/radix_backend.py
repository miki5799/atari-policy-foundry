"""The experiment's side of the radix harness: contract to `Config`, broker to `Caller`.

`radix/` knows nothing of recipes, contracts or the broker; this module is the whole interface
between it and the experiment framework.
"""
from ..autonomous import LearnerOutcome
from .radix.backend import Agent
from .radix.compaction import default_method
from .radix.context import LEGACY_TOOLS, Config


def config(contract):
    """The harness configuration of a contract. A `codex-0.160` contract without
    `learner_tools` is the legacy direct surface, which this code no longer runs."""
    return Config(model=contract['model'], reasoning_effort=contract['reasoning_effort'],
                  profile=contract['learner_profile'], tools=contract.get('learner_tools', LEGACY_TOOLS),
                  model_route=contract['model_route'], model_retries=contract['model_retries'],
                  compaction=contract.get('compaction') or default_method(contract['model_route']),
                  provider=contract.get('model_provider'))


class BrokerCaller:
    """The broker as the harness sees it (`radix.backend.Caller`)."""

    def __init__(self, broker):
        self.broker = broker

    deadline = property(lambda self: self.broker.deadline)
    submission = property(lambda self: self.broker.finish_request)

    @property
    def tool_call(self):
        return self.broker.mailbox_tool_call

    @tool_call.setter
    def tool_call(self, call_id):
        self.broker.mailbox_tool_call = call_id

    def poll(self):
        return self.broker.poll_once()

    def hooks(self, before_submission, checkpoint):
        self.broker.before_submission = before_submission
        self.broker.learner_checkpoint = checkpoint

    def admit(self, count):
        return self.broker._admit_telemetry(count)

    def event(self, name, **fields):
        return self.broker._telemetry_event(name, **fields)

    def poison(self, error):
        self.broker.poison_telemetry(error)

    def extend(self, seconds):
        """Move the wall deadline by a model retry's wait (`Agent._model`)."""
        self.broker.deadline += seconds


class RadixBackend:
    """`autonomous.LearnerBackend` over the radix harness."""

    def __init__(self, python, forbidden_paths, *, registration=None, provider=None, transport=None):
        self.agent = Agent(python, forbidden_paths, registration=registration, provider=provider, transport=transport)
        self.prepared = None
        self.resume = False  # continue an interrupted run from its transcript (`AutonomousRun.resume`)

    def prepare(self, recipe, capsule, private):
        self.prepared = None
        settings = config(recipe.contract)
        if settings.tools == LEGACY_TOOLS:
            raise ValueError('this contract predates code mode; run it from its own source snapshot')
        self.agent.resume = self.resume
        self.agent.prepare(settings, capsule, private)
        self.prepared = recipe.sha256

    def run(self, recipe, capsule, private, broker):
        prepared, self.prepared = self.prepared, None
        if prepared != recipe.sha256:
            raise RuntimeError('matching RadixBackend.prepare is required before learning')
        settings = config(recipe.contract)
        caller = BrokerCaller(broker)
        self.agent.resume = self.resume
        if settings.uses_codex_context:
            reason = self.agent.run(settings, capsule, private, caller)
        else:
            from ..study_prompts import build_study_prompt_bundle
            from .apf_tools import APFHostSurface, APFPolicyToolSurface
            prompt_bundle = build_study_prompt_bundle(recipe)
            host = recipe.contract['transport'] == 'host'  # L0 and L1 have no learner tools
            surface = (APFHostSurface if host else APFPolicyToolSurface)(capsule, broker, recipe.contract)
            reason = self.agent.run(settings, capsule, private, caller,
                                    tool_surface=surface, prompt_bundle=prompt_bundle)
        # As a Codex process: a submission or the model ending its turn is a normal exit, the
        # deadline a budget stop, and every other reason an unsuccessful exit (autonomous.py).
        # L1 also ends normally when its fixed test no longer fits the frame budget, or after replies
        # that break its format: a learner outcome, not an infrastructure failure.
        return LearnerOutcome(0 if reason in ('accepted_submission', 'model_stopped', 'frame_budget',
                                              'invalid_replies') else 1,
                              reason == 'wall_deadline', stop_reason=reason)
