"""Actual frozen Broker/mailbox/Experiments, explicitly synthetic Runtime only."""
import argparse
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[3]
sys.path[:0] = [str(HERE), str(SOURCE / "research/jaxatari/scaffolds/context_maintenance_checks")]
from recovery_fixture_worker import FakeRuntime, broker_module
from qualify import observation
from runner import exclusive_json


class PublicToyRuntime(FakeRuntime):
    def observation(self): return observation(self.index, self.seed)


def run(capsule, private):
    module = broker_module(); module.Runtime = PublicToyRuntime
    broker = module.Broker(capsule, private, time.time()+60, 72, game="synthetic-fixture",
                          development_folds={"exploration":[0,1,2],"validation-a":[[3]],"validation-b":[[4]]},
                          durable=True, runtime_identity={"source":"explicit synthetic public Runtime, no Native imports"})
    try:
        exclusive_json(private / "ready.json", {"actual_native_game_frames":0,"runtime_class":"PublicToyRuntime"})
        while not (private / "stop").exists():
            if time.time() >= broker.deadline: raise TimeoutError("Synthetic transport safety limit")
            broker.poll_once(); time.sleep(.001)
        exclusive_json(private / "accounting.json", {"budget":broker.status(),"actual_native_game_frames":0,
                       "actual_native_resets":0,"synthetic_runtime_class":"PublicToyRuntime",
                       "native_runtime_imported":False,"jax_imported":"jax" in sys.modules})
    finally: broker.close()


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capsule",type=Path,required=True);parser.add_argument("--private",type=Path,required=True)
    args=parser.parse_args();args.private.mkdir(parents=True,exist_ok=False)
    run(args.capsule.resolve(),args.private.resolve())
