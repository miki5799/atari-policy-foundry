"""The experiment's side of the radix harness: contract to `Config`, broker to `Caller`.

`radix/` knows nothing of recipes, contracts or the broker; this module is the whole interface
between it and the experiment framework.
"""
from ..autonomous import LearnerOutcome
from .radix.backend import Agent
from .radix.context import LEARNER_TOOLS, LEGACY_TOOLS, Config


def config(contract):
    """The harness configuration of a contract. Contracts of earlier runs lack fields: no
    profile is `minimal`, and a Codex profile without `learner_tools` is the legacy direct
    surface, which this code no longer runs."""
    profile = contract.get('learner_profile', 'minimal')
    codex = profile in LEARNER_TOOLS
    return Config(model=contract['model'], reasoning_effort=contract['reasoning_effort'], profile=profile,
                  tools=contract.get('learner_tools', LEGACY_TOOLS) if codex else None,
                  limits=contract['learner_limits'], model_route=contract['model_route'],
                  model_retries=contract['model_retries'], provider=contract.get('model_provider'))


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


class RadixBackend:
    """`autonomous.LearnerBackend` over the radix harness."""

    def __init__(self, python, forbidden_paths, *, registration=None, provider=None, transport=None):
        self.agent = Agent(python, forbidden_paths, registration=registration, provider=provider, transport=transport)
        self.prepared = None

    def prepare(self, recipe, capsule, private):
        self.prepared = None
        settings = config(recipe.contract)
        if settings.tools in (None, LEGACY_TOOLS):
            raise ValueError('this contract predates current radix profiles; run it from its own source snapshot')
        self.agent.prepare(settings, capsule, private)
        self.prepared = recipe.sha256

    def run(self, recipe, capsule, private, broker):
        prepared, self.prepared = self.prepared, None
        if prepared != recipe.sha256:
            raise RuntimeError('matching RadixBackend.prepare is required before learning')
        reason = self.agent.run(config(recipe.contract), capsule, private, BrokerCaller(broker))
        # As a Codex process: a submission or the model ending its turn is a normal exit, the
        # deadline a budget stop, and every other reason an unsuccessful exit (autonomous.py).
        return LearnerOutcome(0 if reason in ('accepted_submission', 'model_stopped') else 1,
                              reason == 'wall_deadline', stop_reason=reason)
