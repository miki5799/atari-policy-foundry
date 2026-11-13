"""Open a broker the way AutonomousRun does, for tests that drive it directly."""
from pathlib import Path

from jaxatari_harness.broker import Broker
from jaxatari_harness.foundation_telemetry import BoundedEventWriter
from jaxatari_harness.runtime_resources import bounded_resources

IDENTITY = {'synthetic-runtime': True}


def open_broker(recipe, capsule, private, deadline, **dependencies):
    private = Path(private).resolve()
    private.mkdir(parents=True, exist_ok=True)
    storage, telemetry = bounded_resources(recipe.contract)
    opened = {}
    writer = BoundedEventWriter(private, telemetry, storage, identity=IDENTITY,
                                budget=lambda: opened['broker'].status() if 'broker' in opened else None,
                                run_id=private.parent.name)
    opened['broker'] = Broker(recipe, capsule, private, deadline,
                              runtime_identity=IDENTITY, telemetry=writer, **dependencies)
    return opened['broker']
