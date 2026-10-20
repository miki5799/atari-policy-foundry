"""Current-paper held finish, preserved from source393103ab.

Policy selection/accounting functions are source-identical. Source-directory
closure admission belongs to the current recipe/runtime freeze, not old paths.
"""
import hashlib

import json

import os

from pathlib import Path

import re

import stat

REVISION = "a3.2-held-finish.1"

PROTOCOL = "held-finish-ready-v1"

SCAFFOLD_REVISION = "jaxatari-baseline-A3.2-foundation-telemetry-completion.1"

FIELDS = ("completion_revision", "completion_contract", "completion_contract_sha256", "completion_source_closure")

UNCERTAIN = ("uncertain_reserved_native_frames", "uncertain_settled_native_frames",
             "uncheckpointed_settled_native_frames", "uncertain_charged_native_frames")

COUNTERS = ("charged_native_frames", "execution_observed_native_frames", "completed_native_frames",
            "public_history_native_frames", *UNCERTAIN)

STABLE = (*COUNTERS, "native_frame_budget", "public_history_bytes", "development_folds",
          "durable_receipt_bytes", "durable_receipts")

PUBLIC_RUN = """

This run selects held-finish-ready-v1. When you decide to finish, first save your
current policy.py, complete and collect all your asynchronous evaluations, then
run `python lab.py finish` as your final tool command (or call
`environment.finish()` in that tool). Finishing below the frame ceiling is
allowed. The accepted command intentionally blocks until the service stops the
learner process tree; it does not return a success reply. Keep that tool call
waiting, and make no subsequent tool calls or final chat answer. A normal CLI
exit cannot qualify this revision's process closure. The original frame ceiling,
absolute safety deadline, validation prerequisites and current-policy selection
still apply; finish adds no frames, refunds, retries or earlier-policy fallback.
"""

PUBLIC_TOOLS = """

## Finish handshake (held-finish-ready-v1)

`python lab.py finish` or `environment.finish()` sends the SHA256 of your saved
current policy.py once and blocks in the actual tool process. Wait for and collect
your own asynchronous evaluation jobs first. Active jobs, pending/uncertain
effects, missing required validation folds or a changed policy are refused with
a public error, leaving learning available within its original budgets. After
acceptance the service admits no new learning requests or reservations. Do not
modify policy.py or send further requests. There is deliberately no successful
mailbox reply: the coordinator stops the still-live learner and known owned
tool tree, closes learning storage and capture, and checks stable accounting
and the same saved policy before freeze. A held request file alone never
authorizes final evaluation. The original safety stop can still interrupt
learning. Actual termination code, explicit finish, safety interruption and an
unqualified natural CLI exit are reported separately. Turn/provider usage may
remain unknown when the CLI is intentionally stopped; it is not assumed zero.
"""

def contract():
    return {"protocol": PROTOCOL, "request": "hold-tool-without-success-response",
            "voluntary_under_frame_ceiling": True, "policy": "current-single-file-policy.py-sha256",
            "admission": "reject-active-jobs-then-stop-new-learning-requests-and-reservations",
            "closure": "existing-known-live-owned-tree-stop-only",
            "freeze": "closed-stable-accounting-no-pending-or-uncertain-and-same-current-policy",
            "natural_native_exit": "unqualified-fail-closed", "automatic_retry_or_resume": False}

def identity(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def policy_identity(capsule):
    path = Path(capsule)/"policy.py"
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= 200_000:
            raise ValueError("Save a nonempty regular policy.py of at most200KB before finish")
        raw = stream.read(200_001)
        after = os.fstat(stream.fileno())
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) or len(raw) != before.st_size:
        raise ValueError("policy.py changed while accepting finish")
    return {"policy_sha256": hashlib.sha256(raw).hexdigest(), "policy_bytes": len(raw)}

def accounting(status):
    for key in COUNTERS:
        if type(status.get(key)) is not int or status[key] < 0:
            raise ValueError("Missing or invalid completion accounting: "+key)
    if any(status[key] for key in UNCERTAIN):
        raise ValueError("Finish requires no pending or uncertain learning effects")
    charged, observed, completed, public = (status[key] for key in COUNTERS[:4])
    if not 0 <= public <= completed <= observed <= charged <= status["native_frame_budget"]:
        raise ValueError("Inconsistent completion accounting dimensions")
    if status.get("durable_checkpoint_failed") or status.get("broker_close_errors") or status.get("telemetry_failure_type"):
        raise ValueError("Learning persistence/telemetry failure prevents completion")
    return {key: status[key] for key in STABLE}

def accept(broker, request, rid):
    """Called by the sole mailbox owner; no reply, frames or fold claim here."""
    with broker.budget_lock:
        if broker.completion_contract != contract():
            raise ValueError("Held finish was not selected for this run")
        if set(request) != {"op", "protocol", "policy_sha256"} or request.get("op") != "finish" or request.get("protocol") != PROTOCOL:
            raise ValueError("Invalid finish protocol")
        if not isinstance(request["policy_sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", request["policy_sha256"]):
            raise ValueError("Invalid finish policy identity")
        if any(not broker.evaluations._finished(job) for job in broker.evaluations.jobs.values()):
            raise ValueError("Wait for all your evaluation jobs before finish")
        policy = policy_identity(broker.capsule)
        if policy["policy_sha256"] != request["policy_sha256"]:
            raise ValueError("policy.py differs from the finish request; save it before finish")
        # Pump may just have acknowledged a finished asynchronous prefix. Make
        # its checkpoint available before checking the zero-pending gate.
        if broker.durable: broker.durable.checkpoint()
        budget = accounting(broker.status())
        folds = budget["development_folds"]
        if any(folds[name]["folds_consumed"] < 1 for name in ("validation-a", "validation-b")):
            raise ValueError("Finish requires one consumed validation-a and validation-b fold")
        broker.finish_request = {"protocol": PROTOCOL, "request_id": rid, **policy, "accounting": budget}
        return broker.finish_request

def verify_closed(broker, capsule):
    """After qualified native stop and capture close; never authorizes the stop."""
    if not broker._closed:
        raise ValueError("Completion requires a closed broker")
    broker.require_telemetry()
    first, second = accounting(broker.status()), accounting(broker.status())
    if first != second:
        raise ValueError("Learning accounting changed after broker close")
    held = broker.finish_request
    if held is not None:
        if first != held["accounting"] or policy_identity(capsule) != {key: held[key] for key in ("policy_sha256", "policy_bytes")}:
            raise ValueError("Held finish accounting or current policy changed before freeze")
    telemetry = broker.telemetry.resource.snapshot() if broker.telemetry is not None else None
    return {"protocol": PROTOCOL, "held_request": held, "closed_accounting": first,
            "closed_learning_telemetry": telemetry,
            "state": "ready-stopped-and-closed" if held else "safety-stopped-and-closed",
            "native_usage_completeness": "unobserved-aborted-turn-may-lack-usage"}
