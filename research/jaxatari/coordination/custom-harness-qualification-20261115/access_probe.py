"""Qualify two SIWC exchanges after confirming account attribution."""

import http.client
import json
from pathlib import Path
import signal
import sys
import time


MODEL = "gpt-6.1-sol"
REASONING = "low"
REQUEST_BYTES = 16 * 1024
RESPONSE_BYTES = 64 * 1024
TRANSCRIPT_BYTES = 1024 * 1024
COMMAND = "printf '%s\\n' FOUNDRY_PROBE_MARKER"
ACK = "FOUNDRY_PROBE_OK"


def catalog_contains_model(home, registration):
    from jaxatari_harness.backends.custom.siwc import access_token

    def expired(*_):
        raise TimeoutError("Catalog deadline")

    previous = signal.signal(signal.SIGALRM, expired)
    signal.alarm(10)
    connection = http.client.HTTPSConnection("api.openai.com", timeout=10)
    try:
        token = access_token(home, registration, timeout=10)
        connection.request("GET", "/v1/models", headers={"Authorization": "Bearer " + token})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"Model catalog rejected (HTTP {response.status})")
        data = response.read(1024**2 + 1)
        if len(data) > 1024**2:
            raise ValueError("Model catalog exceeds probe limit")
        rows = json.loads(data)["models"]
        return any(row.get("slug") == MODEL and row.get("visibility") == "list" for row in rows)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
        connection.close()


def probe(transport, transcript, summary):
    from jaxatari_harness.backends.custom import context
    from jaxatari_harness.backends.custom.evidence import encoded_payload
    from jaxatari_harness.backends.custom.sse import completed_response, response_usage
    from jaxatari_harness.backends.custom.transport import Exchange

    history = [{"role": "user", "content": "Begin the transport probe."}]
    contract = {"model": MODEL, "reasoning_effort": REASONING}
    deadline = time.monotonic() + 60
    used = set()
    for attempt in (1, 2):
        request = context.request(contract, history)
        request["instructions"] = (
            f"First call capsule.capsule_shell with command exactly {COMMAND!r}. "
            f"After the tool result, reply exactly {ACK} without calling any tools."
        )
        body = context.wire(request)
        if len(body) > REQUEST_BYTES:
            return "request_bytes_limit"
        request_deadline = min(time.monotonic() + 30, deadline)
        transcript.append("request", attempt=attempt, body=encoded_payload(body))
        remaining = request_deadline - time.monotonic()
        if remaining <= 0:
            return "probe_deadline"
        summary["original_items_preserved"] = attempt == 2
        summary["attempts"].append({"attempt": attempt, "usage": response_usage(None, False)})
        row = summary["attempts"][-1]
        pending = transport.start(body, response_bytes=RESPONSE_BYTES, timeout=remaining)
        exchange = None
        try:
            while time.monotonic() < request_deadline:
                exchange = pending.poll()
                if exchange is not None:
                    break
                time.sleep(.005)
        finally:
            if exchange is None:
                pending.close()
                exchange = Exchange("probe_deadline")
        transcript.append("response", attempt=attempt, outcome=exchange.outcome,
                          sse=encoded_payload(exchange.payload))
        response, reason = completed_response(exchange, RESPONSE_BYTES)
        row.update(outcome=reason or "completed", http_status=exchange.http_status,
                   usage=response_usage(response, False))
        if reason:
            return reason
        items, action = context.next_action(response, used)
        if attempt == 2:
            delivered = [
                part["text"] for item in items if item["type"] == "message"
                for part in item["content"] if part["type"] == "output_text"
            ]
            return "passed" if action is None and "".join(delivered).strip() == ACK else "invalid_ack"
        if action is None or action[1] != COMMAND:
            return "unexpected_tool_call"
        call_id, _ = action
        used.add(call_id)
        history.extend(items)
        history.append({"type": "function_call_output", "call_id": call_id,
                        "output": "Synthetic probe tool result: FOUNDRY_PROBE_MARKER"})


def main():
    package, evidence = map(Path, sys.argv[1:])
    sys.path.insert(0, str(package / "src"))
    from jaxatari_harness.backends.custom.evidence import Transcript
    from jaxatari_harness.backends.custom.siwc import account_home, authorized_connection
    from jaxatari_harness.backends.custom.transport import ResponsesAPI
    from jaxatari_harness.runtime_package import verify

    commit = "74f23333288416a83f52bdc17afa62b35aecf33c"
    manifest = "cbfac7997178b06b10311ad0a4de6e1f75067e981dc8882569c3ffbd1961da0e"
    verify(package, commit=commit, manifest_sha256=manifest)
    evidence.mkdir(mode=0o700)
    summary = {"source_commit": commit, "package_manifest_sha256": manifest,
               "model": MODEL, "reasoning": REASONING, "attempts": [],
               "original_items_preserved": False, "outcome": "probe_error"}
    try:
        home = account_home()
        registration = authorized_connection(home)["registration"]
        if catalog_contains_model(home, registration):
            with Transcript(evidence, TRANSCRIPT_BYTES) as transcript:
                summary["outcome"] = probe(ResponsesAPI(registration), transcript, summary)
        else:
            summary["outcome"] = "model_unavailable"
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException) as error:
        summary["error_type"] = type(error).__name__
    finally:
        print(json.dumps(summary, indent=2))
    return 0 if summary["outcome"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
